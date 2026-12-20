"""Placeholder pages: a read-only table so navigation works from day one.

The owner of a page DELETES the stub call in their routes/<page>.py and writes a real Blueprint
(see routes/concerts.py as the pattern). Keep the blueprint name and an `index` endpoint
(e.g. `members.index`) because the navbar links to it.
"""
from flask import Blueprint, flash, render_template
from pymysql import MySQLError

import db


def make_stub_blueprint(name, url_prefix, title, owner, select_sql):
    bp = Blueprint(name, __name__, url_prefix=url_prefix)

    @bp.route("/")
    def index():
        rows = []
        try:
            rows = db.query(select_sql)
        except MySQLError:
            flash("Could not read from MySQL. Is the database running and initialised?", "danger")
        return render_template("stub.html", title=title, owner=owner, rows=rows)

    return bp
