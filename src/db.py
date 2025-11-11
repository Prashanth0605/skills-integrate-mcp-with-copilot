import os
from sqlmodel import create_engine, SQLModel, Session


DATABASE_URL = os.environ.get("DATABASE_URL", "sqlite:///./data.db")


def get_engine():
    # echo can be set via env var for debugging
    echo = os.environ.get("SQL_ECHO", "False").lower() in ("1", "true", "yes")
    return create_engine(DATABASE_URL, echo=echo)


engine = get_engine()


def create_db_and_tables():
    SQLModel.metadata.create_all(engine)


def get_session():
    return Session(engine)
