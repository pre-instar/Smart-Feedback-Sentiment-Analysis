from flask import Flask, jsonify, request, render_template
from db import get_conn, init_db
from sentiment import score


app = Flask(__name__)

# Initialize DB at startup
with app.app_context():
    init_db()

# ---- Health check ----
@app.get("/health")
def health():
    return jsonify({"status": "ok"})

@app.get("/reviews")
def list_reviews():
    page = max(int(request.args.get("page", 1)), 1)
    page_size = min(max(int(request.args.get("page_size", 20)), 1), 100)

    base_sql = "SELECT review_id, product_id, platform, rating, review_text, review_date, label, compound FROM reviews"
    
    # <-- this reads directly from request.args
    sql, args = _apply_filters(base_sql)

    sql += " ORDER BY date(review_date) DESC, review_id DESC LIMIT ? OFFSET ?"
    args.extend([page_size, (page - 1) * page_size])

    with get_conn() as conn:
        rows = conn.execute(sql, args).fetchall()
        data = [dict(r) for r in rows]
        return jsonify({"page": page, "page_size": page_size, "data": data})

# ---- Metrics helper ----
def _apply_filters(base_sql):
    filters = []
    args = []

    product_id = request.args.get("product_id")
    platform = request.args.get("platform")
    date_from = request.args.get("from")
    date_to = request.args.get("to")

    if product_id:
        filters.append("product_id = ?")
        args.append(product_id)
    if platform:
        filters.append("platform = ?")
        args.append(platform)
    if date_from:
        filters.append("date(review_date) >= date(?)")
        args.append(date_from)
    if date_to:
        filters.append("date(review_date) <= date(?)")
        args.append(date_to)

    if filters:
        base_sql += " WHERE " + " AND ".join(filters)

    return base_sql, args


# ---- Metrics summary ----
@app.get("/metrics/summary")
def metrics_summary():
    with get_conn() as conn:
        # total reviews
        sql, args = _apply_filters("SELECT COUNT(*) AS total FROM reviews")
        total = conn.execute(sql, args).fetchone()["total"]

        # label breakdown
        sql = "SELECT label, COUNT(*) AS c FROM reviews"
        sql, args = _apply_filters(sql)  # _apply_filters adds WHERE before GROUP BY
        sql += " GROUP BY label"
        rows = conn.execute(sql, args).fetchall()
        label_counts = {r["label"]: r["c"] for r in rows}
        pos = label_counts.get("positive", 0)
        neu = label_counts.get("neutral", 0)
        neg = label_counts.get("negative", 0)

        label_counts = {r["label"]: r["c"] for r in rows}
        pos = label_counts.get("positive", 0)
        neu = label_counts.get("neutral", 0)
        neg = label_counts.get("negative", 0)

        # average rating & compound
        sql, args = _apply_filters(
            "SELECT AVG(rating) AS avg_rating, AVG(compound) AS avg_compound FROM reviews"
        )
        row = conn.execute(sql, args).fetchone()
        avg_rating = row["avg_rating"]
        avg_compound = row["avg_compound"]

        return jsonify({
            "total": total,
            "labels": {"positive": pos, "neutral": neu, "negative": neg},
            "avg_rating": round(avg_rating, 3) if avg_rating else None,
            "avg_compound": round(avg_compound, 3) if avg_compound else None
        })


# ---- Trend data ----
@app.get("/metrics/trend")
def metrics_trend():
    bucket = request.args.get("bucket", "week")
    if bucket not in ("day", "week", "month"):
        bucket = "week"

    if bucket == "day":
        bucket_sql = "strftime('%Y-%m-%d', review_date)"
    elif bucket == "week":
        bucket_sql = "strftime('%Y-W%W', review_date)"
    else:
        bucket_sql = "strftime('%Y-%m', review_date)"

    base_sql = f"""
        SELECT {bucket_sql} AS bucket,
               SUM(CASE WHEN label='positive' THEN 1 ELSE 0 END) AS positive,
               SUM(CASE WHEN label='neutral' THEN 1 ELSE 0 END) AS neutral,
               SUM(CASE WHEN label='negative' THEN 1 ELSE 0 END) AS negative,
               COUNT(*) AS total
        FROM reviews
    """
    sql, args = _apply_filters(base_sql)
    sql += " GROUP BY bucket ORDER BY bucket ASC"

    with get_conn() as conn:
        rows = conn.execute(sql, args).fetchall()
        return jsonify({"bucket": bucket, "points": [dict(r) for r in rows]})


# ---- Dashboard ----
@app.get("/")
def index():
    base_sql = "SELECT * FROM reviews"
    sql, args = _apply_filters(base_sql)
    with get_conn() as conn:
        rows = conn.execute(sql, args).fetchall()
        reviews = [dict(r) for r in rows]
    return render_template("index.html", reviews=reviews)


if __name__ == "__main__":
    app.run(debug=True)
