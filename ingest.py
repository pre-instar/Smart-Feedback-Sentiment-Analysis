import hashlib
import sys
from pathlib import Path
import pandas as pd
from db import get_conn, init_db
from sentiment import score

def row_hash(product_id, review_text, review_date):
    key = f"{product_id}|{(review_text or '').strip()}|{review_date}"
    return hashlib.sha1(key.encode("utf-8")).hexdigest()

def upsert_product(conn, product_id, name):
    conn.execute(
        "INSERT OR IGNORE INTO products(product_id, name) VALUES (?, ?)",
        (product_id, name)
    )

def insert_review(conn, row):
    conn.execute("""
        INSERT OR IGNORE INTO reviews(
            review_id, product_id, platform, rating, review_text, review_date,
            hash, pos, neu, neg, compound, label
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        row['review_id'], row['product_id'], row.get('platform'),
        row.get('rating'), row['review_text'], row['review_date'],
        row['hash'], row['pos'], row['neu'], row['neg'], row['compound'], row['label']
    ))

def normalize_frame(df):
    # Required columns check
    required = {"review_id","product_id","product_name","platform","rating","review_text","review_date"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Missing columns: {missing}")
    # Normalize text/whitespace
    df['review_text'] = df['review_text'].fillna("").astype(str).str.replace(r"\s+", " ", regex=True).str.strip()
    # Ensure strings
    for c in ['review_id','product_id','product_name','platform','review_date']:
        df[c] = df[c].astype(str).str.strip()
    # Rating to float if possible
    df['rating'] = pd.to_numeric(df['rating'], errors='coerce')
    return df

def main():
    if len(sys.argv) < 2:
        print("Usage: python ingest.py <path/to/reviews.csv>")
        sys.exit(1)
    csv_path = Path(sys.argv[1])
    if not csv_path.exists():
        print(f"File not found: {csv_path}")
        sys.exit(1)

    init_db()
    df = pd.read_csv(csv_path)
    df = normalize_frame(df)

    inserted, skipped = 0, 0
    with get_conn() as conn:
        for _, r in df.iterrows():
            # de-dupe hash
            h = row_hash(r['product_id'], r['review_text'], r['review_date'])
            pos, neu, neg, comp, label = score(r['review_text'])
            # upsert product
            upsert_product(conn, r['product_id'], r['product_name'])
            # insert review if not exists
            row = {
                'review_id': r['review_id'],
                'product_id': r['product_id'],
                'platform': r['platform'],
                'rating': r['rating'],
                'review_text': r['review_text'],
                'review_date': r['review_date'],
                'hash': h, 'pos': pos, 'neu': neu, 'neg': neg, 'compound': comp, 'label': label
            }
            try:
                insert_review(conn, row)
                if conn.total_changes > inserted:  # crude way to detect insertion this loop
                    inserted += 1
                else:
                    skipped += 1
            except Exception as e:
                # Most likely UNIQUE constraint on review_id/hash
                skipped += 1

    print({"inserted": inserted, "skipped": skipped})

if __name__ == "__main__":
    main()
