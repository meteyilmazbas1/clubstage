"""Venues page – full CRUD on MySQL table Venues (owner: Mete)."""
from flask import Blueprint, flash, redirect, render_template, request, url_for
from pymysql import MySQLError

import db

bp = Blueprint("venues", __name__, url_prefix="/venues")


def validate(form):
    """Return (clean_data, errors) for the add/edit form."""
    errors = []
    name = form.get("name", "").strip()
    if not 2 <= len(name) <= 40:
        errors.append("Venue name must be between 2 and 40 characters.")

    location = form.get("location", "").strip()
    if not 2 <= len(location) <= 60:
        errors.append("Location must be between 2 and 60 characters.")

    capacity = form.get("capacity", "").strip()
    if not (capacity.isdigit() and 1 <= int(capacity) <= 10000):
        errors.append("Capacity must be a whole number between 1 and 10000.")

    return {"name": name, "location": location, "capacity": capacity}, errors


@bp.route("/")
def index():
    q = request.args.get("q", "").strip()
    min_capacity = request.args.get("min_capacity", "").strip()

    sql = """SELECT v.venue_id, v.name, v.location, v.capacity,
                    (SELECT COUNT(*) FROM Concerts c WHERE c.venue_id = v.venue_id) AS concert_count,
                    (SELECT COUNT(*) FROM Rehearsal_Holds r WHERE r.venue_id = v.venue_id) AS rehearsal_count
               FROM Venues v WHERE 1=1"""
    args = []
    if q:
        sql += " AND (v.name LIKE %s OR v.location LIKE %s)"
        args += [f"%{q}%", f"%{q}%"]
    if min_capacity.isdigit():
        sql += " AND v.capacity >= %s"
        args.append(min_capacity)
    sql += " ORDER BY v.name"

    try:
        venues = db.query(sql, args)
    except MySQLError:
        flash("Could not read from MySQL. Is the database running and initialised?", "danger")
        venues = []

    return render_template("venues.html", venues=venues,
                           filters={"q": q, "min_capacity": min_capacity})


@bp.route("/add", methods=["POST"])
def add():
    data, errors = validate(request.form)
    if errors:
        for e in errors:
            flash(e, "danger")
        return redirect(url_for("venues.index"))
    try:
        db.execute("INSERT INTO Venues (name, location, capacity) VALUES (%s, %s, %s)",
                   (data["name"], data["location"], data["capacity"]))
        flash(f"Venue “{data['name']}” was added.", "success")
    except MySQLError as e:
        flash(db.friendly_db_error(e), "danger")
    return redirect(url_for("venues.index"))


@bp.route("/<int:venue_id>/edit", methods=["POST"])
def edit(venue_id):
    data, errors = validate(request.form)
    if errors:
        for e in errors:
            flash(e, "danger")
        return redirect(url_for("venues.index"))
    try:
        db.execute("UPDATE Venues SET name=%s, location=%s, capacity=%s WHERE venue_id=%s",
                   (data["name"], data["location"], data["capacity"], venue_id))
        flash(f"Venue “{data['name']}” was updated.", "success")
    except MySQLError as e:
        flash(db.friendly_db_error(e), "danger")
    return redirect(url_for("venues.index"))


@bp.route("/<int:venue_id>/delete", methods=["POST"])
def delete(venue_id):
    try:
        db.execute("DELETE FROM Venues WHERE venue_id = %s", (venue_id,))
        flash("Venue was deleted.", "success")
    except MySQLError as e:
        flash(db.friendly_db_error(e), "danger")
    return redirect(url_for("venues.index"))
