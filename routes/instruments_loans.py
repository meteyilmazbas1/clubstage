"""Instruments & Loans page – full CRUD on MySQL tables Instruments and Loans (owner: Metin Caner).

One page with two tabs:
  * Instruments – add / list / filter / edit / delete. Each row shows whether it is on loan now.
  * Loans       – add / list / filter / edit / delete, plus "Mark returned".

Business rules that the schema cannot express are checked here:
  * due_date >= borrow_date, and return_date (if given) >= borrow_date and not in the future.
  * An instrument can be lent to only one member at a time: a loan's period
    [borrow_date, return_date or "still open"] must not overlap another loan of the same
    instrument. This also covers "no new loan while there is an open loan".
    The check and the INSERT/UPDATE run in one transaction with the instrument row locked
    (SELECT ... FOR UPDATE), so two requests at the same time cannot both lend it.
"""
from datetime import date, datetime

from flask import Blueprint, flash, redirect, render_template, request, url_for
from pymysql import MySQLError

import db

bp = Blueprint("instruments_loans", __name__, url_prefix="/instruments-loans")

MIN_YEAR = 1950
CHECK_VIOLATION = (3819, 4025)  # MySQL / MariaDB "check constraint violated"


# ------------------------------------------------------------------ helpers

def back(tab, **args):
    return redirect(url_for("instruments_loans.index", tab=tab, **args))


def flash_all(errors):
    for e in errors:
        flash(e, "danger")


def db_error(exc):
    if exc.args and exc.args[0] in CHECK_VIOLATION:
        return "The dates are not valid: due and return dates cannot be before the borrow date."
    return db.friendly_db_error(exc)


def parse_date(value):
    try:
        return datetime.strptime((value or "").strip(), "%Y-%m-%d").date()
    except ValueError:
        return None


def validate_instrument(form):
    errors = []
    itype = form.get("type", "").strip()
    brand = form.get("brand", "").strip()
    year = form.get("purchase_year", "").strip()
    if not 2 <= len(itype) <= 20:
        errors.append("Instrument type must be between 2 and 20 characters.")
    if not 2 <= len(brand) <= 20:
        errors.append("Brand must be between 2 and 20 characters.")
    this_year = date.today().year
    if not (year.isdigit() and MIN_YEAR <= int(year) <= this_year):
        errors.append(f"Purchase year must be a year between {MIN_YEAR} and {this_year}.")
    return {"type": itype, "brand": brand, "purchase_year": year}, errors


def validate_loan(form):
    """Field-level checks (the overlap rule is checked later, inside the transaction)."""
    errors = []
    student_id = form.get("student_id", "").strip()
    instrument_id = form.get("instrument_id", "").strip()

    if not student_id:
        errors.append("Please select a member.")
    elif not db.query("SELECT 1 FROM Members WHERE student_id = %s", (student_id,), one=True):
        errors.append("The selected member does not exist.")

    if not instrument_id.isdigit():
        errors.append("Please select an instrument.")
    elif not db.query("SELECT 1 FROM Instruments WHERE instrument_id = %s", (instrument_id,), one=True):
        errors.append("The selected instrument does not exist.")

    borrow = parse_date(form.get("borrow_date"))
    due = parse_date(form.get("due_date"))
    ret_raw = form.get("return_date", "").strip()
    ret = parse_date(ret_raw) if ret_raw else None

    if borrow is None:
        errors.append("Please enter a valid borrow date.")
    if due is None:
        errors.append("Please enter a valid due date.")
    if ret_raw and ret is None:
        errors.append("Return date is not a valid date (leave it empty if not returned yet).")
    if borrow and due and due < borrow:
        errors.append("Due date cannot be before the borrow date.")
    if borrow and ret and ret < borrow:
        errors.append("Return date cannot be before the borrow date.")
    if ret and ret > date.today():
        errors.append("Return date cannot be in the future.")

    return {"student_id": student_id, "instrument_id": instrument_id,
            "borrow_date": borrow, "due_date": due, "return_date": ret}, errors


def find_conflict(data, exclude_loan_id=None):
    """Return another loan of the same instrument whose period overlaps this one, or None.

    Periods are [borrow_date, return_date); an open loan runs forever. Returning and
    borrowing again on the same day is allowed.
    """
    sql = """SELECT l.loan_id, l.borrow_date, l.return_date, m.name AS member
               FROM Loans l JOIN Members m ON m.student_id = l.student_id
              WHERE l.instrument_id = %s
                AND %s < COALESCE(l.return_date, '9999-12-31')
                AND l.borrow_date < COALESCE(%s, '9999-12-31')"""
    args = [data["instrument_id"], data["borrow_date"], data["return_date"]]
    if exclude_loan_id is not None:
        sql += " AND l.loan_id <> %s"
        args.append(exclude_loan_id)
    return db.query(sql + " LIMIT 1", args, one=True)


def conflict_message(c):
    until = c["return_date"].strftime("%d %b %Y") if c["return_date"] else "now (not returned yet)"
    return (f"This instrument is already lent to {c['member']} (loan #{c['loan_id']}, "
            f"{c['borrow_date'].strftime('%d %b %Y')} – {until}). "
            "An instrument can be lent to only one member at a time.")


def save_loan(sql, args, data, exclude_loan_id=None):
    """Lock the instrument, check for overlapping loans, then write. Returns an error or None."""
    conn = db.get_mysql()
    try:
        conn.rollback()  # start a fresh transaction so the check below sees the latest data
        db.query("SELECT instrument_id FROM Instruments WHERE instrument_id = %s FOR UPDATE",
                 (data["instrument_id"],))
        conflict = find_conflict(data, exclude_loan_id)
        if conflict:
            conn.rollback()
            return conflict_message(conflict)
        db.execute(sql, args)  # commits and releases the lock
        return None
    except MySQLError as e:
        conn.rollback()
        return db_error(e)


# ------------------------------------------------------------------ page (read + filters)

@bp.route("/")
def index():
    tab = request.args.get("tab", "instruments")
    if tab not in ("instruments", "loans"):
        tab = "instruments"
    today = date.today()

    f = {  # filters of both tabs (kept separately so switching tabs keeps them)
        "iq": request.args.get("iq", "").strip(),
        "istatus": request.args.get("istatus", ""),
        "lstatus": request.args.get("lstatus", ""),
        "lmember": request.args.get("lmember", ""),
        "linstrument": request.args.get("linstrument", ""),
    }

    isql = """SELECT i.instrument_id, i.type, i.brand, i.purchase_year,
                     (SELECT COUNT(*) FROM Loans x WHERE x.instrument_id = i.instrument_id) AS loan_count,
                     ol.loan_id AS open_loan_id, ol.due_date AS open_due, m.name AS holder
                FROM Instruments i
                LEFT JOIN Loans ol ON ol.instrument_id = i.instrument_id AND ol.return_date IS NULL
                LEFT JOIN Members m ON m.student_id = ol.student_id
               WHERE 1=1"""
    iargs = []
    if f["iq"]:
        isql += " AND (i.type LIKE %s OR i.brand LIKE %s)"
        iargs += [f"%{f['iq']}%", f"%{f['iq']}%"]
    if f["istatus"] == "available":
        isql += " AND ol.loan_id IS NULL"
    elif f["istatus"] == "on_loan":
        isql += " AND ol.loan_id IS NOT NULL"
    isql += " ORDER BY i.type, i.brand"

    lsql = """SELECT l.loan_id, l.borrow_date, l.due_date, l.return_date,
                     l.student_id, m.name AS member,
                     l.instrument_id, i.type, i.brand
                FROM Loans l
                JOIN Members m ON m.student_id = l.student_id
                JOIN Instruments i ON i.instrument_id = l.instrument_id
               WHERE 1=1"""
    largs = []
    if f["lstatus"] == "active":
        lsql += " AND l.return_date IS NULL"
    elif f["lstatus"] == "overdue":
        lsql += " AND l.return_date IS NULL AND l.due_date < %s"
        largs.append(today)
    elif f["lstatus"] == "returned":
        lsql += " AND l.return_date IS NOT NULL"
    if f["lmember"]:
        lsql += " AND l.student_id = %s"
        largs.append(f["lmember"])
    if f["linstrument"].isdigit():
        lsql += " AND l.instrument_id = %s"
        largs.append(f["linstrument"])
    lsql += " ORDER BY (l.return_date IS NULL) DESC, l.borrow_date DESC"

    try:
        instruments = db.query(isql, iargs)
        loans = db.query(lsql, largs)
        members = db.query("SELECT student_id, name FROM Members ORDER BY name")
        all_instruments = db.query(
            "SELECT instrument_id, type, brand FROM Instruments ORDER BY type, brand")
        stats = db.query(
            """SELECT (SELECT COUNT(*) FROM Instruments) AS instruments,
                      (SELECT COUNT(*) FROM Loans WHERE return_date IS NULL) AS active,
                      (SELECT COUNT(*) FROM Loans WHERE return_date IS NULL AND due_date < %s) AS overdue""",
            (today,), one=True)
    except MySQLError:
        flash("Could not read from MySQL. Is the database running and initialised?", "danger")
        instruments, loans, members, all_instruments, stats = [], [], [], [], None

    return render_template("instruments_loans.html", tab=tab, filters=f, today=today,
                           instruments=instruments, loans=loans, members=members,
                           all_instruments=all_instruments, stats=stats, min_year=MIN_YEAR)


# ------------------------------------------------------------------ Instruments CRUD

@bp.route("/instruments/add", methods=["POST"])
def add_instrument():
    data, errors = validate_instrument(request.form)
    if errors:
        flash_all(errors)
        return back("instruments")
    try:
        db.execute("INSERT INTO Instruments (type, brand, purchase_year) VALUES (%s, %s, %s)",
                   (data["type"], data["brand"], data["purchase_year"]))
        flash(f"Instrument “{data['brand']} {data['type']}” was added.", "success")
    except MySQLError as e:
        flash(db_error(e), "danger")
    return back("instruments")


@bp.route("/instruments/<int:instrument_id>/edit", methods=["POST"])
def edit_instrument(instrument_id):
    data, errors = validate_instrument(request.form)
    if errors:
        flash_all(errors)
        return back("instruments")
    try:
        db.execute("UPDATE Instruments SET type=%s, brand=%s, purchase_year=%s WHERE instrument_id=%s",
                   (data["type"], data["brand"], data["purchase_year"], instrument_id))
        flash(f"Instrument “{data['brand']} {data['type']}” was updated.", "success")
    except MySQLError as e:
        flash(db_error(e), "danger")
    return back("instruments")


@bp.route("/instruments/<int:instrument_id>/delete", methods=["POST"])
def delete_instrument(instrument_id):
    try:
        n = db.query("SELECT COUNT(*) AS n FROM Loans WHERE instrument_id = %s",
                     (instrument_id,), one=True)["n"]
        if n:
            flash(f"This instrument cannot be deleted because it has {n} loan record"
                  f"{'' if n == 1 else 's'}. Delete those loans first.", "danger")
            return back("instruments")
        db.execute("DELETE FROM Instruments WHERE instrument_id = %s", (instrument_id,))
        flash("Instrument was deleted.", "success")
    except MySQLError as e:
        flash(db_error(e), "danger")
    return back("instruments")


# ------------------------------------------------------------------ Loans CRUD

@bp.route("/loans/add", methods=["POST"])
def add_loan():
    data, errors = validate_loan(request.form)
    if errors:
        flash_all(errors)
        return back("loans")
    err = save_loan(
        """INSERT INTO Loans (borrow_date, due_date, return_date, student_id, instrument_id)
           VALUES (%s, %s, %s, %s, %s)""",
        (data["borrow_date"], data["due_date"], data["return_date"],
         data["student_id"], data["instrument_id"]), data)
    flash(err, "danger") if err else flash("Loan was added.", "success")
    return back("loans")


@bp.route("/loans/<int:loan_id>/edit", methods=["POST"])
def edit_loan(loan_id):
    data, errors = validate_loan(request.form)
    if errors:
        flash_all(errors)
        return back("loans")
    err = save_loan(
        """UPDATE Loans SET borrow_date=%s, due_date=%s, return_date=%s, student_id=%s, instrument_id=%s
            WHERE loan_id=%s""",
        (data["borrow_date"], data["due_date"], data["return_date"],
         data["student_id"], data["instrument_id"], loan_id), data, exclude_loan_id=loan_id)
    flash(err, "danger") if err else flash(f"Loan #{loan_id} was updated.", "success")
    return back("loans")


@bp.route("/loans/<int:loan_id>/return", methods=["POST"])
def return_loan(loan_id):
    try:
        loan = db.query("SELECT borrow_date, return_date FROM Loans WHERE loan_id = %s",
                        (loan_id,), one=True)
        if loan is None:
            flash("This loan does not exist.", "danger")
        elif loan["return_date"] is not None:
            flash(f"Loan #{loan_id} was already returned.", "warning")
        elif loan["borrow_date"] > date.today():
            flash("This loan starts in the future, so it cannot be returned yet.", "danger")
        else:
            db.execute("UPDATE Loans SET return_date = %s WHERE loan_id = %s", (date.today(), loan_id))
            flash(f"Loan #{loan_id} was marked as returned today.", "success")
    except MySQLError as e:
        flash(db_error(e), "danger")
    return back("loans")


@bp.route("/loans/<int:loan_id>/delete", methods=["POST"])
def delete_loan(loan_id):
    try:
        db.execute("DELETE FROM Loans WHERE loan_id = %s", (loan_id,))
        flash(f"Loan #{loan_id} was deleted.", "success")
    except MySQLError as e:
        flash(db_error(e), "danger")
    return back("loans")
