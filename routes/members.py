"""Members page – full CRUD on MySQL table Members (owner: Ekin)."""
import re
from datetime import date, datetime

from flask import Blueprint, flash, redirect, render_template, request, url_for
from pymongo.errors import PyMongoError
from pymysql import MySQLError

import db

bp = Blueprint("members", __name__, url_prefix="/members")

EMAIL_RE = re.compile(r"[^@\s]+@[^@\s]+\.[A-Za-z]{2,}")


def validate(form, creating):
    """Return (clean_data, errors). student_id is only read when a member is created."""
    errors = []
    data = {}

    if creating:
        student_id = form.get("student_id", "").strip()
        if not re.fullmatch(r"\d{5}", student_id):
            errors.append("Student ID must be exactly 5 digits (e.g. 34349).")
        data["student_id"] = student_id

    name = form.get("name", "").strip()
    if not 2 <= len(name) <= 40:
        errors.append("Name must be between 2 and 40 characters.")
    elif any(ch.isdigit() for ch in name):
        errors.append("Name must not contain digits.")
    data["name"] = name

    email = form.get("email", "").strip()
    if len(email) > 60 or not EMAIL_RE.fullmatch(email):
        errors.append("Please enter a valid e-mail address (max. 60 characters).")
    data["email"] = email

    department = form.get("department", "").strip()
    if not 2 <= len(department) <= 40:
        errors.append("Department must be between 2 and 40 characters.")
    data["department"] = department

    raw_date = form.get("join_date", "").strip()
    try:
        join_date = datetime.strptime(raw_date, "%Y-%m-%d").date()
        if join_date > date.today():
            errors.append("Join date cannot be in the future.")
        elif join_date.year < 2000:
            errors.append("Join date must be in the year 2000 or later.")
    except ValueError:
        errors.append("Join date must be a valid date.")
    data["join_date"] = raw_date

    return data, errors


def flash_all(errors):
    for e in errors:
        flash(e, "danger")


@bp.route("/")
def index():
    q = request.args.get("q", "").strip()
    department = request.args.get("department", "").strip()
    joined_from = request.args.get("joined_from", "").strip()
    joined_to = request.args.get("joined_to", "").strip()

    sql = """SELECT m.student_id, m.name, m.email, m.department, m.join_date,
                    (SELECT COUNT(*) FROM Loans l WHERE l.student_id = m.student_id) AS loan_count,
                    (SELECT GROUP_CONCAT(b.name ORDER BY b.name SEPARATOR ', ')
                       FROM Plays_In p JOIN Bands b ON b.band_id = p.band_id
                      WHERE p.student_id = m.student_id) AS bands
               FROM Members m WHERE 1=1"""
    args = []
    if q:
        sql += " AND (m.name LIKE %s OR m.email LIKE %s OR m.student_id LIKE %s)"
        args += [f"%{q}%"] * 3
    if department:
        sql += " AND m.department = %s"
        args.append(department)
    if joined_from:
        sql += " AND m.join_date >= %s"
        args.append(joined_from)
    if joined_to:
        sql += " AND m.join_date <= %s"
        args.append(joined_to)
    sql += " ORDER BY m.name"

    try:
        members = db.query(sql, args)
        departments = [r["department"] for r in
                       db.query("SELECT DISTINCT department FROM Members ORDER BY department")]
    except MySQLError:
        flash("Could not read from MySQL. Is the database running and initialised? "
              "(Check the dates in the filter, too.)", "danger")
        members, departments = [], []

    return render_template("members.html", members=members, departments=departments,
                           filters={"q": q, "department": department,
                                    "joined_from": joined_from, "joined_to": joined_to})


@bp.route("/add", methods=["POST"])
def add():
    data, errors = validate(request.form, creating=True)
    if errors:
        flash_all(errors)
        return redirect(url_for("members.index"))
    try:
        if db.query("SELECT 1 FROM Members WHERE student_id = %s", (data["student_id"],), one=True):
            flash(f"A member with student ID {data['student_id']} already exists.", "danger")
        elif db.query("SELECT 1 FROM Members WHERE email = %s", (data["email"],), one=True):
            flash("This e-mail address is already used by another member.", "danger")
        else:
            db.execute("""INSERT INTO Members (student_id, name, email, department, join_date)
                          VALUES (%s, %s, %s, %s, %s)""",
                       (data["student_id"], data["name"], data["email"],
                        data["department"], data["join_date"]))
            flash(f"Member “{data['name']}” was added.", "success")
    except MySQLError as e:
        flash(db.friendly_db_error(e), "danger")
    return redirect(url_for("members.index"))


@bp.route("/<student_id>/edit", methods=["POST"])
def edit(student_id):
    # The student ID is the primary key (also used by loans, bands and MongoDB reviews),
    # so it can be viewed but not changed here.
    data, errors = validate(request.form, creating=False)
    if errors:
        flash_all(errors)
        return redirect(url_for("members.index"))
    try:
        if not db.query("SELECT 1 FROM Members WHERE student_id = %s", (student_id,), one=True):
            flash("This member no longer exists.", "danger")
        elif db.query("SELECT 1 FROM Members WHERE email = %s AND student_id <> %s",
                      (data["email"], student_id), one=True):
            flash("This e-mail address is already used by another member.", "danger")
        else:
            db.execute("""UPDATE Members SET name=%s, email=%s, department=%s, join_date=%s
                          WHERE student_id=%s""",
                       (data["name"], data["email"], data["department"],
                        data["join_date"], student_id))
            flash(f"Member “{data['name']}” was updated.", "success")
    except MySQLError as e:
        flash(db.friendly_db_error(e), "danger")
    return redirect(url_for("members.index"))


@bp.route("/<student_id>/delete", methods=["POST"])
def delete(student_id):
    try:
        member = db.query("SELECT name FROM Members WHERE student_id = %s", (student_id,), one=True)
        if not member:
            flash("This member no longer exists.", "danger")
            return redirect(url_for("members.index"))

        # Explain exactly what still refers to this member (MySQL foreign keys + MongoDB reviews).
        used_by = []
        for label, sql in [("loan(s)", "SELECT COUNT(*) AS n FROM Loans WHERE student_id = %s"),
                           ("band role(s)", "SELECT COUNT(*) AS n FROM Plays_In WHERE student_id = %s"),
                           ("organizer task(s)", "SELECT COUNT(*) AS n FROM Organizes WHERE student_id = %s")]:
            n = db.query(sql, (student_id,), one=True)["n"]
            if n:
                used_by.append(f"{n} {label}")
        try:
            n = db.get_mongo()["concert_reviews"].count_documents({"student_id": student_id})
            if n:
                used_by.append(f"{n} concert review(s) in MongoDB")
        except PyMongoError:
            flash("MongoDB is not reachable, so it could not be checked whether this member "
                  "has concert reviews. Nothing was deleted.", "danger")
            return redirect(url_for("members.index"))

        if used_by:
            flash(f"“{member['name']}” cannot be deleted because the member still has "
                  + ", ".join(used_by) + ". Remove or reassign those first.", "danger")
        else:
            db.execute("DELETE FROM Members WHERE student_id = %s", (student_id,))
            flash(f"Member “{member['name']}” was deleted.", "success")
    except MySQLError as e:
        flash(db.friendly_db_error(e), "danger")
    return redirect(url_for("members.index"))
