"""Bands page – full CRUD on MySQL table Bands plus the band line-up (Plays_In) (owner: Ekin).

/bands/            list + search/filter + add / edit / delete a band
/bands/<id>        band detail: members with their roles (add / change role / remove)
"""
from flask import Blueprint, flash, redirect, render_template, request, url_for
from pymysql import MySQLError

import db

bp = Blueprint("bands", __name__, url_prefix="/bands")


def validate_band(form):
    errors = []
    name = form.get("name", "").strip()
    if not 2 <= len(name) <= 40:
        errors.append("Band name must be between 2 and 40 characters.")
    genre = form.get("genre", "").strip()
    if not 2 <= len(genre) <= 20:
        errors.append("Genre must be between 2 and 20 characters.")
    return {"name": name, "genre": genre}, errors


def validate_role(form):
    role = form.get("role", "").strip()
    errors = [] if 2 <= len(role) <= 20 else ["Role must be between 2 and 20 characters."]
    return role, errors


def flash_all(errors):
    for e in errors:
        flash(e, "danger")


# ------------------------------------------------------------------ bands

@bp.route("/")
def index():
    q = request.args.get("q", "").strip()
    genre = request.args.get("genre", "").strip()

    sql = """SELECT b.band_id, b.name, b.genre,
                    (SELECT COUNT(*) FROM Plays_In p WHERE p.band_id = b.band_id) AS member_count,
                    (SELECT COUNT(*) FROM Performs f WHERE f.band_id = b.band_id) AS concert_count,
                    (SELECT COUNT(*) FROM Rehearsal_Holds r WHERE r.band_id = b.band_id) AS rehearsal_count
               FROM Bands b WHERE 1=1"""
    args = []
    if q:
        sql += " AND b.name LIKE %s"
        args.append(f"%{q}%")
    if genre:
        sql += " AND b.genre = %s"
        args.append(genre)
    sql += " ORDER BY b.name"

    try:
        bands = db.query(sql, args)
        genres = [r["genre"] for r in db.query("SELECT DISTINCT genre FROM Bands ORDER BY genre")]
    except MySQLError:
        flash("Could not read from MySQL. Is the database running and initialised?", "danger")
        bands, genres = [], []

    return render_template("bands.html", bands=bands, genres=genres,
                           filters={"q": q, "genre": genre})


@bp.route("/add", methods=["POST"])
def add():
    data, errors = validate_band(request.form)
    if errors:
        flash_all(errors)
        return redirect(url_for("bands.index"))
    try:
        if db.query("SELECT 1 FROM Bands WHERE name = %s", (data["name"],), one=True):
            flash(f"A band called “{data['name']}” already exists.", "danger")
        else:
            band_id = db.execute("INSERT INTO Bands (name, genre) VALUES (%s, %s)",
                                 (data["name"], data["genre"]))
            flash(f"Band “{data['name']}” was added. Now add its members below.", "success")
            return redirect(url_for("bands.detail", band_id=band_id))
    except MySQLError as e:
        flash(db.friendly_db_error(e), "danger")
    return redirect(url_for("bands.index"))


@bp.route("/<int:band_id>/edit", methods=["POST"])
def edit(band_id):
    data, errors = validate_band(request.form)
    back = request.form.get("next") == "detail"
    target = url_for("bands.detail", band_id=band_id) if back else url_for("bands.index")
    if errors:
        flash_all(errors)
        return redirect(target)
    try:
        if db.query("SELECT 1 FROM Bands WHERE name = %s AND band_id <> %s",
                    (data["name"], band_id), one=True):
            flash(f"Another band is already called “{data['name']}”.", "danger")
        elif not db.query("SELECT 1 FROM Bands WHERE band_id = %s", (band_id,), one=True):
            flash("This band no longer exists.", "danger")
            return redirect(url_for("bands.index"))
        else:
            db.execute("UPDATE Bands SET name=%s, genre=%s WHERE band_id=%s",
                       (data["name"], data["genre"], band_id))
            flash(f"Band “{data['name']}” was updated.", "success")
    except MySQLError as e:
        flash(db.friendly_db_error(e), "danger")
    return redirect(target)


@bp.route("/<int:band_id>/delete", methods=["POST"])
def delete(band_id):
    conn = db.get_mysql()
    try:
        band = db.query("SELECT name FROM Bands WHERE band_id = %s", (band_id,), one=True)
        if not band:
            flash("This band no longer exists.", "danger")
            return redirect(url_for("bands.index"))
        concerts = db.query("SELECT COUNT(*) AS n FROM Performs WHERE band_id = %s",
                            (band_id,), one=True)["n"]
        if concerts:
            flash(f"“{band['name']}” cannot be deleted because it is on the programme of "
                  f"{concerts} concert(s). Remove it from those concerts first.", "danger")
            return redirect(url_for("bands.index"))
        # The line-up (Plays_In) goes with the band; rehearsals are removed by ON DELETE CASCADE.
        with conn.cursor() as cur:
            cur.execute("DELETE FROM Plays_In WHERE band_id = %s", (band_id,))
            cur.execute("DELETE FROM Bands WHERE band_id = %s", (band_id,))
        conn.commit()
        flash(f"Band “{band['name']}” was deleted (with its line-up and rehearsals).", "success")
    except MySQLError as e:
        conn.rollback()
        flash(db.friendly_db_error(e), "danger")
    return redirect(url_for("bands.index"))


# ------------------------------------------------------------------ band detail / line-up

@bp.route("/<int:band_id>")
def detail(band_id):
    try:
        band = db.query("SELECT band_id, name, genre FROM Bands WHERE band_id = %s", (band_id,), one=True)
        if not band:
            flash("This band does not exist.", "danger")
            return redirect(url_for("bands.index"))
        lineup = db.query("""SELECT m.student_id, m.name, m.department, p.role
                               FROM Plays_In p JOIN Members m ON m.student_id = p.student_id
                              WHERE p.band_id = %s ORDER BY m.name""", (band_id,))
        available = db.query("""SELECT student_id, name FROM Members
                                 WHERE student_id NOT IN (SELECT student_id FROM Plays_In WHERE band_id = %s)
                                 ORDER BY name""", (band_id,))
        concerts = db.query("""SELECT c.name, c.concert_date, f.program_order
                                 FROM Performs f JOIN Concerts c ON c.concert_id = f.concert_id
                                WHERE f.band_id = %s ORDER BY c.concert_date DESC""", (band_id,))
        roles = [r["role"] for r in db.query("SELECT DISTINCT role FROM Plays_In ORDER BY role")]
    except MySQLError:
        flash("Could not read from MySQL. Is the database running and initialised?", "danger")
        return redirect(url_for("bands.index"))
    return render_template("band_detail.html", band=band, lineup=lineup, available=available,
                           concerts=concerts, roles=roles)


@bp.route("/<int:band_id>/members/add", methods=["POST"])
def add_member(band_id):
    student_id = request.form.get("student_id", "").strip()
    role, errors = validate_role(request.form)
    if not student_id:
        errors.append("Please choose a member.")
    if errors:
        flash_all(errors)
        return redirect(url_for("bands.detail", band_id=band_id))
    try:
        if not db.query("SELECT 1 FROM Members WHERE student_id = %s", (student_id,), one=True):
            flash("The selected member does not exist.", "danger")
        elif db.query("SELECT 1 FROM Plays_In WHERE student_id = %s AND band_id = %s",
                      (student_id, band_id), one=True):
            flash("This member is already in the band.", "danger")
        else:
            db.execute("INSERT INTO Plays_In (student_id, band_id, role) VALUES (%s, %s, %s)",
                       (student_id, band_id, role))
            flash("Member added to the band.", "success")
    except MySQLError as e:
        flash(db.friendly_db_error(e), "danger")
    return redirect(url_for("bands.detail", band_id=band_id))


@bp.route("/<int:band_id>/members/<student_id>/edit", methods=["POST"])
def edit_member(band_id, student_id):
    role, errors = validate_role(request.form)
    if errors:
        flash_all(errors)
        return redirect(url_for("bands.detail", band_id=band_id))
    try:
        db.execute("UPDATE Plays_In SET role = %s WHERE band_id = %s AND student_id = %s",
                   (role, band_id, student_id))
        flash("Role updated.", "success")
    except MySQLError as e:
        flash(db.friendly_db_error(e), "danger")
    return redirect(url_for("bands.detail", band_id=band_id))


@bp.route("/<int:band_id>/members/<student_id>/delete", methods=["POST"])
def delete_member(band_id, student_id):
    try:
        db.execute("DELETE FROM Plays_In WHERE band_id = %s AND student_id = %s", (band_id, student_id))
        flash("Member removed from the band.", "success")
    except MySQLError as e:
        flash(db.friendly_db_error(e), "danger")
    return redirect(url_for("bands.detail", band_id=band_id))
