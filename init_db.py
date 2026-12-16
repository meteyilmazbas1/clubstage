"""Create and fill both databases: MySQL (sql/schema.sql + sql/seed.sql) and MongoDB.

Usage:  python init_db.py
WARNING: drops and recreates the `clubstage` MySQL database and the `concert_reviews` collection.
"""
from pathlib import Path

import pymysql
from pymysql.constants import CLIENT

import config
from nosql.seed_mongo import seed as seed_mongo

SQL_DIR = Path(__file__).parent / "sql"


def run_script(conn, path):
    script = path.read_text(encoding="utf-8")
    with conn.cursor() as cur:
        cur.execute(script)
        while cur.nextset():  # drain the result of every statement in the script
            pass
    conn.commit()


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
    print("Done. Start the app with: python app.py")


if __name__ == "__main__":
    main()
