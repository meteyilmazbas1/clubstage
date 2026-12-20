# ClubStage – Part 1 (MongoDB Web Application)

Campus Music Club Instrument and Concert Management (CS 306). Web interface over the relational
database (MySQL) from Phase 2 plus a small NoSQL component (MongoDB).

Group 77: Mete Yılmazbaş (34349), Metin Caner Aydın (34541), Ekin Yücesan (34433)

## 1. Database design

### Relational (MySQL, database `clubstage`)
The Phase 2 schema (`sql/schema.sql`): Members, Instruments, Loans, Bands, Venues, Concerts, Songs,
Rehearsal_Holds, Plays_In, Performs, Played, Organizes. Changes: `AUTO_INCREMENT` on the
integer ids, so the web app can insert rows without picking ids by hand, and two `CHECK` constraints on
`Loans` (`due_date >= borrow_date`, `return_date >= borrow_date`). The rule "an instrument is lent to one
member at a time" cannot be a CHECK, so the Instruments & Loans page enforces it (overlapping loan periods
of the same instrument are refused, inside a transaction that locks the instrument row).

### NoSQL (MongoDB, database `clubstage`, collection `concert_reviews`)
Audience reviews of concerts. They are optional, free-form and vary per concert (different tags),
so a document store fits better than another relational table.

```json
{
  "_id": "ObjectId",
  "concert_id": 1,              // int  -> MySQL Concerts.concert_id
  "student_id": "34102",        // str  -> MySQL Members.student_id
  "rating": 5,                  // int 1..5
  "comment": "…",               // str 5..500 chars
  "tags": ["sound", "energy"],  // array of str (max 5)
  "created_at": "ISODate",
  "updated_at": "ISODate"       // only after an edit
}
```
Indexes: `concert_id`, `tags`, `created_at`. The ids are validated against MySQL before every
insert/update, and concert/member names are looked up in MySQL when reviews are displayed.

## 2. Implementation
- Python 3, Flask (backend + Jinja templates), Bootstrap 5 (UI, loaded from CDN).
- MySQL through PyMySQL (`db.py`: `query`, `execute`, friendly foreign-key/duplicate errors).
- MongoDB through PyMongo (`db.get_mongo()`).
- One Blueprint per page in `routes/`, one shared `templates/base.html` (navbar, theme,
  flash messages, delete-confirmation dialog).
- All CRUD operations hit the real databases; nothing is hard-coded in the UI.

## 3. Setup
Requirements: Python 3.10+, MySQL 8 (or MariaDB), MongoDB (local or Atlas).

```bash
pip install -r requirements.txt
cp .env.example .env        # fill in your own MySQL / MongoDB settings
python init_db.py           # creates + fills BOTH databases (drops existing clubstage data!)
python app.py               # open http://127.0.0.1:5000
```
`init_db.py` runs `sql/schema.sql`, `sql/seed.sql` and `nosql/seed_mongo.py` (data in
`nosql/concert_reviews.json`). To load manually instead:
`mysql -u root -p < sql/schema.sql && mysql -u root -p < sql/seed.sql` and `python -m nosql.seed_mongo`.

Student ids are defined once at the top of `sql/seed.sql` (`SET @id_... = '...'`); the loans, band roles
and organizer rows use those variables. MongoDB has no foreign keys, so if an id is changed there it must
also be changed in `nosql/concert_reviews.json` (`init_db.py` prints a warning for reviews that point to a
missing member or concert).

## 4. Individual contributions

| Member | Pages / functionality |
|---|---|
| Mete Yılmazbaş | Application skeleton ; Concerts page ; Venues page ; Concert Reviews page (MongoDB CRUD, filters by concert / rating / tag / text) |
| Metin Caner Aydın | MySQL init scripts (`sql/schema.sql` CHECK constraints, `sql/seed.sql` instruments & loans); Instruments & Loans page (MySQL CRUD on both tables: availability / overdue status, filters by type-brand / status / member / instrument, "mark returned", date validation, one-loan-at-a-time rule, safe instrument delete) |
| Ekin Yücesan | MongoDB seed script; Members page (MySQL CRUD: search by name / e-mail / ID, filters by department and join date, e-mail / date validation, ID locked after creation, delete refused with an explanation while the member still has loans, band roles, organizer tasks or MongoDB reviews); Bands page (MySQL CRUD on Bands with search / genre filter, plus a line-up page that adds, re-roles and removes members in `Plays_In`; delete refused while the band is on a concert programme) |

## 5. Validation and error handling
Server-side checks on every form (required fields, lengths, dates, ranges, existing ids) plus HTML5
checks in the browser. Success/error messages are shown as flash alerts, every delete asks for
confirmation, and database errors (e.g. deleting a venue that still has concerts) become readable
messages instead of crashes.
