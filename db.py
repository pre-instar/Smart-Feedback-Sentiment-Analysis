import sqlite3
import csv
from contextlib import contextmanager
from pathlib import Path

DB_PATH = Path("reviews.db")
CSV_PATH = Path("reviews.csv")  # change this to your CSV filename


@contextmanager
def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db():
    with get_conn() as conn:
        cur = conn.cursor()
        # products table
        cur.execute("""
        CREATE TABLE IF NOT EXISTS products (
            product_id TEXT PRIMARY KEY,
            name TEXT NOT NULL
        );""")
        # reviews table
        cur.execute("""
        CREATE TABLE IF NOT EXISTS reviews (
            review_id TEXT PRIMARY KEY,
            product_id TEXT NOT NULL,
            platform TEXT,
            rating REAL,
            review_text TEXT NOT NULL,
            review_date TEXT NOT NULL,
            hash TEXT UNIQUE,
            pos REAL,
            neu REAL,
            neg REAL,
            compound REAL,
            label TEXT,
            created_at TEXT DEFAULT (datetime('now')),
            FOREIGN KEY(product_id) REFERENCES products(product_id)
        );""")
        # indices for speed
        cur.execute("CREATE INDEX IF NOT EXISTS idx_reviews_product ON reviews(product_id);")
        cur.execute("CREATE INDEX IF NOT EXISTS idx_reviews_date ON reviews(review_date);")
        cur.execute("CREATE INDEX IF NOT EXISTS idx_reviews_label ON reviews(label);")


def import_csv():
    if not CSV_PATH.exists():
        print(f"CSV file not found: {CSV_PATH}")
        return

    with get_conn() as conn, open(CSV_PATH, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        cur = conn.cursor()

        for row in reader:
            try:
                cur.execute("""
                    INSERT OR IGNORE INTO products (product_id, name)
                    VALUES (?, ?)
                """, (row["product_id"], row.get("product_name", row["product_id"])))

                cur.execute("""
                    INSERT OR IGNORE INTO reviews 
                    (review_id, product_id, platform, rating, review_text, review_date, hash,
                     pos, neu, neg, compound, label)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    row["review_id"],
                    row["product_id"],
                    row.get("platform"),
                    row.get("rating"),
                    row["review_text"],
                    row["review_date"],
                    row.get("hash"),
                    row.get("pos"),
                    row.get("neu"),
                    row.get("neg"),
                    row.get("compound"),
                    row.get("label"),
                ))
            except Exception as e:
                print(f"Skipping row due to error: {e}")


if __name__ == "__main__":
    init_db()
    import_csv()
    print("Database initialized and CSV imported successfully.")
