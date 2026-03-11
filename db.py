"""Database setup and session utilities for the backend API."""

from contextlib import contextmanager

from sqlalchemy import create_engine, text
from sqlalchemy.orm import declarative_base, scoped_session, sessionmaker

import config


engine = create_engine(
    config.DATABASE_URL,
    pool_pre_ping=True,
)

SessionLocal = scoped_session(
    sessionmaker(
        bind=engine,
        autoflush=False,
        autocommit=False,
    )
)

Base = declarative_base()


@contextmanager
def get_db_session():
    """Yield a DB session and ensure rollback/close on exit."""
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def init_db():
    """Create database tables if they do not exist yet."""
    from models import Task  # noqa: F401

    # Gunicorn can start multiple workers concurrently; serialize DDL on PostgreSQL
    # to avoid duplicate object creation races (e.g. pg_type unique violations).
    if engine.dialect.name == 'postgresql':
        lock_id = 84736291
        with engine.connect() as connection:
            connection.execute(text('SELECT pg_advisory_lock(:lock_id)'), {'lock_id': lock_id})
            try:
                Base.metadata.create_all(bind=connection)
            finally:
                connection.execute(text('SELECT pg_advisory_unlock(:lock_id)'), {'lock_id': lock_id})
    else:
        Base.metadata.create_all(bind=engine)
