# TODO (Metin Caner): replace this stub with the full Instruments & Loans CRUD page (MySQL).
# Ideas: member + instrument dropdowns, due_date >= borrow_date validation, refuse a new loan
# for an instrument that already has an open loan (return_date IS NULL), "active loans" filter,
# mark-as-returned (update return_date).
from ._stub import make_stub_blueprint

bp = make_stub_blueprint(
    "instruments_loans", "/instruments-loans", "Instruments & Loans", "Metin Caner",
    """SELECT l.loan_id, i.type AS instrument, i.brand, m.name AS member,
              l.borrow_date, l.due_date, l.return_date
         FROM Loans l
         JOIN Instruments i ON i.instrument_id = l.instrument_id
         JOIN Members m ON m.student_id = l.student_id
        ORDER BY l.loan_id""")
