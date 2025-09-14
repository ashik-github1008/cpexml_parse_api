from flask import Flask, request, jsonify
import sqlite3
import json
from flask_cors import CORS

app = Flask(__name__)
CORS(app, resources={r"/api/*": {"origins": "*"}})

DB_FILE = "cpe_database.db"  # your SQLite DB

def get_db_connection():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row  # to get dict-like rows
    return conn

@app.route("/api/cpes", methods=["GET"])
def get_cpes():
    # Pagination parameters
    page = int(request.args.get("page", 1))
    limit = int(request.args.get("limit", 10))
    offset = (page - 1) * limit

    conn = get_db_connection()
    cursor = conn.cursor()

    # Get total count
    cursor.execute("SELECT COUNT(*) as total FROM cpe_entries")
    total = cursor.fetchone()["total"]

    # Fetch paginated data
    cursor.execute("""
        SELECT * FROM cpe_entries
        ORDER BY id
        LIMIT ? OFFSET ?
    """, (limit, offset))
    rows = cursor.fetchall()
    conn.close()

    # Convert rows to dict
    data = []
    for row in rows:
        data.append({
            "id": row["id"],
            "cpe_title": row["cpe_title"],
            "cpe_22_uri": row["cpe_22_uri"],
            "cpe_23_uri": row["cpe_23_uri"],
            "reference_links": json.loads(row["reference_links"]) if row["reference_links"] else [],
            "cpe_22_deprecation_date": row["cpe_22_deprecation_date"],
            "cpe_23_deprecation_date": row["cpe_23_deprecation_date"]
        })

    return jsonify({
        "page": page,
        "limit": limit,
        "total": total,
        "data": data
    })

@app.route("/api/cpes/search", methods=["GET"])
def search_cpes():
    cpe_title = request.args.get("cpe_title")
    cpe_22_uri = request.args.get("cpe_22_uri")
    cpe_23_uri = request.args.get("cpe_23_uri")
    deprecation_date = request.args.get("deprecation_date")  # format: YYYY-MM-DD

    # Pagination
    page = int(request.args.get("page", 1))
    limit = int(request.args.get("limit", 10))
    offset = (page - 1) * limit

    query = "SELECT * FROM cpe_entries WHERE 1=1"
    params = []

    if cpe_title:
        query += " AND cpe_title LIKE ?"
        params.append(f"%{cpe_title}%")
    if cpe_22_uri:
        query += " AND cpe_22_uri LIKE ?"
        params.append(f"%{cpe_22_uri}%")
    if cpe_23_uri:
        query += " AND cpe_23_uri LIKE ?"
        params.append(f"%{cpe_23_uri}%")
    if deprecation_date:
        query += " AND (cpe_22_deprecation_date <= ? OR cpe_23_deprecation_date <= ?)"
        params.extend([deprecation_date, deprecation_date])

    # Count total first
    count_query = f"SELECT COUNT(*) as total FROM ({query})"
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(count_query, params)
    total = cursor.fetchone()["total"]

    # Fetch paginated data
    query += " ORDER BY id LIMIT ? OFFSET ?"
    params.extend([limit, offset])
    cursor.execute(query, params)
    rows = cursor.fetchall()
    conn.close()

    data = []
    for row in rows:
        data.append({
            "id": row["id"],
            "cpe_title": row["cpe_title"],
            "cpe_22_uri": row["cpe_22_uri"],
            "cpe_23_uri": row["cpe_23_uri"],
            "reference_links": json.loads(row["reference_links"]) if row["reference_links"] else [],
            "cpe_22_deprecation_date": row["cpe_22_deprecation_date"],
            "cpe_23_deprecation_date": row["cpe_23_deprecation_date"]
        })

    return jsonify({
        "page": page,
        "limit": limit,
        "total": total,
        "data": data
    })


if __name__ == "__main__":
    app.run(debug=True)
