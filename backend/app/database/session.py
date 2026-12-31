import os

from argon2 import PasswordHasher
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from backend.app.core.config import DB
from backend.app.models.tables import Base, Settings, User, Version
from ml.explainability.engine import engine

db = create_engine(
    DB,
    pool_pre_ping=True,
    **(
        {"connect_args": {"check_same_thread": False}}
        if DB.startswith("sqlite")
        else {}
    ),
)
if DB.startswith("sqlite"):

    @event.listens_for(db, "connect")
    def foreign_keys(conn, _):
        conn.execute("PRAGMA foreign_keys=ON")


Session = sessionmaker(db, expire_on_commit=False)
hasher = PasswordHasher()


def session():
    with Session() as s:
        yield s


def initialize():
    model = engine()
    Base.metadata.create_all(db)
    with Session.begin() as s:
        if not s.get(User, "admin"):
            pw = os.environ["ADMIN_PASSWORD"]
            if len(pw) < 14:
                raise ValueError("Use a strong ADMIN_PASSWORD")
            s.add(User(username="admin", password_hash=hasher.hash(pw), role="admin"))
        if not s.get(Settings, 1):
            s.add(Settings(id=1, low=30, medium=70))
        if not s.get(Version, model.version):
            s.add(Version(version=model.version, name=model.name, metrics=model.report))
