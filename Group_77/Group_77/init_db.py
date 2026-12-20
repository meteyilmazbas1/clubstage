"""Create and fill both databases: MySQL (sql/schema.sql + sql/seed.sql) and MongoDB.

Usage:  python init_db.py
WARNING: drops and recreates the `clubstage` MySQL database and the `concert_reviews` collection.
"""
from pathlib import Path

import pymysql
from pymysql.constants import CLIENT

import config
from nosql.seed_mongo import load_reviews, seed as seed_mongo

SQL_DIR = Path(__file__).parent / "sql"


def run_script(conn, path):
    script = path.read_text(encoding="utf-8")
    with conn.cursor() as cur:
        cur.execute(script)
        while cur.nextset():  # drain the result of every statement in the script
            pass
    conn.commit()


def check_review_references():
    """MongoDB has no foreign keys: warn if a seeded review points to a member/concert MySQL lacks."""
    conn = pymysql.connect(
        host=config.MYSQL_HOST, port=config.MYSQL_PORT, user=config.MYSQL_USER,
        password=config.MYSQL_PASSWORD, database=config.MYSQL_DB, charset="utf8mb4")
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT student_id FROM Members")
            members = {row[0] for row in cur.fetchall()}
            cur.execute("SELECT concert_id FROM Concerts")
            concerts = {row[0] for row in cur.fetchall()}
    finally:
        conn.close()
    problems = 0
    for r in load_reviews():
        if r["student_id"] not in members or r["concert_id"] not in concerts:
            problems += 1
            print(f"WARNING: review of concert {r['concert_id']} by student {r['student_id']} "
                  "refers to a member/concert that is not in MySQL "
                  "(fix nosql/concert_reviews.json or sql/seed.sql)")
    if problems:
        print(f"{problems} review(s) point to missing MySQL records.")


def main():
    conn = pymysql.connect(
        host=config.MYSQL_HOST, port=config.MYSQL_PORT,
        user=config.MYSQL_USER, password=config.MYSQL_PASSWORD,
        charset="utf8mb4", client_flag=CLIENT.MULTI_STATEMENTS,
    )
    try:
        for name in ("schema.sql", "seed.sql"):
            run_script(conn, SQL_DIR / name)
            print(f"MySQL: ran {name}")
    finally:
        conn.close()
    print(f"MongoDB: inserted {seed_mongo()} documents into concert_reviews")
    check_review_references()
    print("Done. Start the app with: python app.py")


if __name__ == "__main__":
    main()
