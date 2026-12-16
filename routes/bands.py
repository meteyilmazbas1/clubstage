# TODO (Ekin): replace this stub with the full Bands CRUD page (MySQL: Bands + Plays_In roles).
# Ideas: genre filter, show band members and their roles, add/remove members of a band.
from ._stub import make_stub_blueprint

bp = make_stub_blueprint(
    "bands", "/bands", "Bands", "Ekin",
    "SELECT band_id, name, genre FROM Bands ORDER BY band_id")
