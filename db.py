"""Database helpers shared by all pages (MySQL via PyMySQL, MongoDB via PyMongo)."""
import pymysql
from flask import g
from pymongo import MongoClient
from pymysql.cursors import DictCursor

import config

# ---------------------------------------------------------------- MySQL

def get_mysql():
    """One MySQL connection per request, closed automatically in app.teardown."""
    if "mysql" not in g:
        g.mysql = pymysql.connect(
            host=config.MYSQL_HOST, port=config.MYSQL_PORT,
            user=config.MYSQL_USER, password=config.MYSQL_PASSWORD,
            database=config.MYSQL_DB, charset="utf8mb4",
            cursorclass=DictCursor, autocommit=False,
        )
    return g.mysql


def close_mysql(_exc=None):
    conn = g.pop("mysql", None)
    if conn is not None:
        conn.close()


def query(sql, args=None, one=False):
    """SELECT helper: returns a list of dict rows (or a single row / None if one=True)."""
    with get_mysql().cursor() as cur:
        cur.execute(sql, args or ())
        return cur.fetchone() if one else cur.fetchall()


def execute(sql, args=None):
    """INSERT / UPDATE / DELETE helper: commits on success, rolls back on error."""
    conn = get_mysql()
    try:
        with conn.cursor() as cur:
            cur.execute(sql, args or ())
            last_id = cur.lastrowid
        conn.commit()
        return last_id
    except Exception:
        conn.rollback()
        raise


def friendly_db_error(exc):
    """Turn a MySQL error into a message that is fine to show to the user."""
    code = exc.args[0] if exc.args else None
    if code == 1451:   # cannot delete/update a parent row (foreign key)
        return "This record is still used by other records (e.g. loans, performances, organizers), so it cannot be deleted."
    if code == 1452:   # cannot add/update a child row (foreign key)
        return "The selected related record (member, venue, instrument ...) does not exist."
    if code == 1062:   # duplicate entry
        return "A record with the same unique value (id, name or email) already exists."
    return "Database error. Please check your input and try again."


# ---------------------------------------------------------------- MongoDB

_mongo_client = None


def get_mongo():
    """Return the MongoDB database object (the client is created once and reused)."""
    global _mongo_client
    if _mongo_client is None:
        _mongo_client = MongoClient(config.MONGO_URI, serverSelectionTimeoutMS=3000)
    return _mongo_client[config.MONGO_DB]
