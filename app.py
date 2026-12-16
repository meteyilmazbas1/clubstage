"""ClubStage web application (Flask).

Every page lives in its own file under routes/ as a Blueprint named `bp`, so group members
can work on different pages without merge conflicts. To add a page: create routes/<page>.py,
define `bp`, add the module name to PAGE_MODULES below and a link in templates/base.html.
"""
from datetime import date
from importlib import import_module

from flask import Flask, render_template
from pymongo.errors import PyMongoError
from pymysql import MySQLError

import config
import db

PAGE_MODULES = [
    "concerts",          # Mete        – MySQL CRUD
    "reviews",           # Mete        – MongoDB CRUD
    "instruments_loans", # Metin Caner – MySQL CRUD
    "venues",            # Mete        – MySQL CRUD
    "members",           # Ekin        – MySQL CRUD
    "bands",             # Ekin        – MySQL CRUD
]


def create_app():
    app = Flask(__name__)
    app.config["SECRET_KEY"] = config.SECRET_KEY
    app.teardown_appcontext(db.close_mysql)

    for name in PAGE_MODULES:
        app.register_blueprint(import_module(f"routes.{name}").bp)

    @app.route("/")
    def home():
        stats = {}
        try:
            stats["members"] = db.query("SELECT COUNT(*) AS n FROM Members", one=True)["n"]
            stats["instruments"] = db.query("SELECT COUNT(*) AS n FROM Instruments", one=True)["n"]
            stats["active_loans"] = db.query(
                "SELECT COUNT(*) AS n FROM Loans WHERE return_date IS NULL", one=True)["n"]
            stats["bands"] = db.query("SELECT COUNT(*) AS n FROM Bands", one=True)["n"]
            stats["upcoming"] = db.query(
                "SELECT COUNT(*) AS n FROM Concerts WHERE concert_date >= %s",
                (date.today(),), one=True)["n"]
        except MySQLError:
            stats = None
        try:
            col = db.get_mongo()["concert_reviews"]
            agg = list(col.aggregate([{"$group": {"_id": None, "n": {"$sum": 1},
                                                  "avg": {"$avg": "$rating"}}}]))
            reviews = {"n": agg[0]["n"], "avg": round(agg[0]["avg"], 2)} if agg else {"n": 0, "avg": None}
        except PyMongoError:
            reviews = None
        return render_template("home.html", stats=stats, reviews=reviews)

    @app.errorhandler(404)
    def not_found(_e):
        return render_template("message.html", title="Page not found",
                               text="The page you are looking for does not exist."), 404

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True)
