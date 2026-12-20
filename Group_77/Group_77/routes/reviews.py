"""Concert Reviews page – full CRUD on the MongoDB collection `concert_reviews` (owner: Mete).

Document shape:
    { _id, concert_id:int (-> MySQL Concerts), student_id:str (-> MySQL Members),
      rating:int 1..5, comment:str, tags:[str], created_at:datetime, updated_at:datetime? }

Reviews are free-form, optional, and different per concert (tags vary), which is why they fit a
document store better than another relational table. The ids are checked against MySQL on write.
"""
import re
from datetime import datetime, timezone

from bson import ObjectId
from bson.errors import InvalidId
from flask import Blueprint, flash, redirect, render_template, request, url_for
from pymongo import DESCENDING
from pymongo.errors import PyMongoError
from pymysql import MySQLError

import db

bp = Blueprint("reviews", __name__, url_prefix="/reviews")


def collection():
    return db.get_mongo()["concert_reviews"]


def validate(form):
    """Return (document_fields, errors) for the add/edit form."""
    errors = []

    concert_id = form.get("concert_id", "")
    if not concert_id.isdigit():
        errors.append("Please select a concert.")
    elif not db.query("SELECT 1 FROM Concerts WHERE concert_id = %s", (concert_id,), one=True):
        errors.append("The selected concert does not exist.")

    student_id = form.get("student_id", "").strip()
    if not re.fullmatch(r"\d{5}", student_id):
        errors.append("Student ID must be exactly 5 digits.")
    elif not db.query("SELECT 1 FROM Members WHERE student_id = %s", (student_id,), one=True):
        errors.append(f"No club member with student ID {student_id}.")

    rating = form.get("rating", "")
    if not (rating.isdigit() and 1 <= int(rating) <= 5):
        errors.append("Rating must be a whole number between 1 and 5.")

    comment = form.get("comment", "").strip()
    if not 5 <= len(comment) <= 500:
        errors.append("Comment must be between 5 and 500 characters.")

    tags = []
    for t in form.get("tags", "").split(","):
        t = t.strip().lower()
        if t and t not in tags:
            tags.append(t)
    if len(tags) > 5 or any(len(t) > 20 for t in tags):
        errors.append("Use at most 5 tags, each up to 20 characters.")

    doc = {
        "concert_id": int(concert_id) if concert_id.isdigit() else None,
        "student_id": student_id,
        "rating": int(rating) if rating.isdigit() else None,
        "comment": comment,
        "tags": tags,
    }
    return doc, errors


def object_id(value):
    try:
        return ObjectId(value)
    except (InvalidId, TypeError):
        return None


@bp.route("/")
def index():
    concert_id = request.args.get("concert_id", "")
    min_rating = request.args.get("min_rating", "")
    tag = request.args.get("tag", "").strip().lower()
    q = request.args.get("q", "").strip()

    mongo_filter = {}
    if concert_id.isdigit():
        mongo_filter["concert_id"] = int(concert_id)
    if min_rating.isdigit():
        mongo_filter["rating"] = {"$gte": int(min_rating)}
    if tag:
        mongo_filter["tags"] = tag
    if q:
        mongo_filter["comment"] = {"$regex": re.escape(q), "$options": "i"}

    reviews, all_tags, summary = [], [], None
    try:
        reviews = list(collection().find(mongo_filter).sort("created_at", DESCENDING))
        all_tags = sorted(collection().distinct("tags"))
        agg = list(collection().aggregate([
            {"$match": mongo_filter},
            {"$group": {"_id": None, "n": {"$sum": 1}, "avg": {"$avg": "$rating"}}}]))
        if agg:
            summary = {"n": agg[0]["n"], "avg": round(agg[0]["avg"], 2)}
    except PyMongoError:
        flash("Could not read from MongoDB. Is it running and initialised?", "danger")

    concerts, members = [], []
    try:
        concerts = db.query("SELECT concert_id, name, concert_date FROM Concerts ORDER BY concert_date DESC")
        members = db.query("SELECT student_id, name FROM Members ORDER BY name")
    except MySQLError:
        flash("Could not read concerts/members from MySQL.", "danger")

    # MongoDB stores only ids, so look the readable names up in MySQL.
    concert_names = {c["concert_id"]: c["name"] for c in concerts}
    member_names = {m["student_id"]: m["name"] for m in members}
    for r in reviews:
        r["concert_name"] = concert_names.get(r["concert_id"], f"Concert #{r['concert_id']}")
        r["member_name"] = member_names.get(r["student_id"], r["student_id"])

    return render_template("reviews.html", reviews=reviews, concerts=concerts, members=members,
                           all_tags=all_tags, summary=summary,
                           filters={"concert_id": concert_id, "min_rating": min_rating,
                                    "tag": tag, "q": q})


@bp.route("/add", methods=["POST"])
def add():
    doc, errors = validate(request.form)
    if errors:
        for e in errors:
            flash(e, "danger")
        return redirect(url_for("reviews.index"))
    try:
        doc["created_at"] = datetime.now(timezone.utc)
        collection().insert_one(doc)
        flash("Review was added.", "success")
    except PyMongoError:
        flash("MongoDB error: the review could not be saved.", "danger")
    return redirect(url_for("reviews.index"))


@bp.route("/<review_id>/edit", methods=["POST"])
def edit(review_id):
    oid = object_id(review_id)
    doc, errors = validate(request.form)
    if oid is None:
        errors.append("Invalid review id.")
    if errors:
        for e in errors:
            flash(e, "danger")
        return redirect(url_for("reviews.index"))
    try:
        doc["updated_at"] = datetime.now(timezone.utc)
        result = collection().update_one({"_id": oid}, {"$set": doc})
        flash("Review was updated." if result.matched_count else "Review no longer exists.",
              "success" if result.matched_count else "danger")
    except PyMongoError:
        flash("MongoDB error: the review could not be updated.", "danger")
    return redirect(url_for("reviews.index"))


@bp.route("/<review_id>/delete", methods=["POST"])
def delete(review_id):
    oid = object_id(review_id)
    if oid is None:
        flash("Invalid review id.", "danger")
        return redirect(url_for("reviews.index"))
    try:
        result = collection().delete_one({"_id": oid})
        flash("Review was deleted." if result.deleted_count else "Review no longer exists.",
              "success" if result.deleted_count else "danger")
    except PyMongoError:
        flash("MongoDB error: the review could not be deleted.", "danger")
    return redirect(url_for("reviews.index"))
