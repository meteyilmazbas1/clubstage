# TODO (Ekin): replace this stub with the full Members CRUD page (MySQL: Members).
# Ideas: search by name/department/email, join-date filter, email-format validation,
# friendly message when deleting a member that still has loans / band memberships.
from ._stub import make_stub_blueprint

bp = make_stub_blueprint(
    "members", "/members", "Members", "Ekin",
    "SELECT student_id, name, email, department, join_date FROM Members ORDER BY student_id")
