"""Concerts page – full CRUD on MySQL table Concerts (owner: Mete).

This file is the reference pattern for the other MySQL pages:
list + filter (GET), add / edit / delete (POST), server-side validation, flash messages,
friendly foreign-key errors.
"""
from datetime import datetime

from flask import Blueprint, flash, redirect, render_template, request, url_for
from pymysql import MySQLError

import db

bp = Blueprint("concerts", __name__, url_prefix="/concerts")


def validate(form):
    """Return (clean_data, errors) for the add/edit form."""
    errors = []
    name = form.get("name", "").strip()
    if not 2 <= len(name) <= 60:
        errors.append("Concert name must be between 2 and 60 characters.")

    concert_date = None
    try:
        concert_date = datetime.strptime(form.get("concert_date", ""), "%Y-%m-%d").date()
    except ValueError:
        errors.append("Please enter a valid concert date.")

    venue_id = form.get("venue_id", "")
    if not venue_id.isdigit():
        errors.append("Please select a venue.")
    elif not db.query("SELECT 1 FROM Venues WHERE venue_id = %s", (venue_id,), one=True):
        errors.append("The selected venue does not exist.")

    return {"name": name, "concert_date": concert_date, "venue_id": venue_id}, errors


@bp.route("/")
def index():
    q = request.args.get("q", "").strip()
    venue_id = request.args.get("venue_id", "")
    date_from = request.args.get("date_from", "")
    date_to = request.args.get("date_to", "")

    sql = """SELECT c.concert_id, c.name, c.concert_date, c.venue_id, v.name AS venue_name,
                    (SELECT COUNT(*) FROM Performs p WHERE p.concert_id = c.concert_id) AS band_count
               FROM Concerts c JOIN Venues v ON v.venue_id = c.venue_id
              WHERE 1=1"""
    args = []
    if q:
        sql += " AND c.name LIKE %s"
        args.append(f"%{q}%")
    if venue_id.isdigit():
        sql += " AND c.venue_id = %s"
        args.append(venue_id)
    if date_from:
        sql += " AND c.concert_date >= %s"
        args.append(date_from)
    if date_to:
        sql += " AND c.concert_date <= %s"
        args.append(date_to)
    sql += " ORDER BY c.concert_date DESC"

    try:
        concerts = db.query(sql, args)
        venues = db.query("SELECT venue_id, name FROM Venues ORDER BY name")
    except MySQLError:
        flash("Could not read from MySQL. Is the database running and initialised?", "danger")
        concerts, venues = [], []

    return render_template("concerts.html", concerts=concerts, venues=venues,
                           filters={"q": q, "venue_id": venue_id,
                                    "date_from": date_from, "date_to": date_to})


@bp.route("/add", methods=["POST"])
def add():
    data, errors = validate(request.form)
    if errors:
        for e in errors:
            flash(e, "danger")
        return redirect(url_for("concerts.index"))
    try:
        db.execute("INSERT INTO Concerts (name, concert_date, venue_id) VALUES (%s, %s, %s)",
                   (data["name"], data["concert_date"], data["venue_id"]))
        flash(f"Concert “{data['name']}” was added.", "success")
    except MySQLError as e:
        flash(db.friendly_db_error(e), "danger")
    return redirect(url_for("concerts.index"))


@bp.route("/<int:concert_id>/edit", methods=["POST"])
def edit(concert_id):
    data, errors = validate(request.form)
    if errors:
        for e in errors:
            flash(e, "danger")
        return redirect(url_for("concerts.index"))
    try:
        db.execute("UPDATE Concerts SET name=%s, concert_date=%s, venue_id=%s WHERE concert_id=%s",
                   (data["name"], data["concert_date"], data["venue_id"], concert_id))
        flash(f"Concert “{data['name']}” was updated.", "success")
    except MySQLError as e:
        flash(db.friendly_db_error(e), "danger")
    return redirect(url_for("concerts.index"))


@bp.route("/<int:concert_id>/delete", methods=["POST"])
def delete(concert_id):
    try:
        db.execute("DELETE FROM Concerts WHERE concert_id = %s", (concert_id,))
        flash("Concert was deleted.", "success")
    except MySQLError as e:
        flash(db.friendly_db_error(e), "danger")
    return redirect(url_for("concerts.index"))
