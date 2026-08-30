"""Database configuration and session management for local SQLite (Step 35)."""

import os
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

DB_FILE = os.path.abspath(os.path.join(os.path.dirname(os.path.dirname(__file__)), "food_redistribution.db"))
SQLALCHEMY_DATABASE_URL = f"sqlite:///{DB_FILE}"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
)

from sqlalchemy import inspect, text

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def init_db_tables(bind_engine=engine):
    """Creates tables and adds missing columns to existing SQLite tables."""
    Base.metadata.create_all(bind=bind_engine)
    try:
        inspector = inspect(bind_engine)
        if "ngos" in inspector.get_table_names():
            columns = [c["name"] for c in inspector.get_columns("ngos")]
            with bind_engine.begin() as conn:
                if "email" not in columns:
                    conn.execute(text("ALTER TABLE ngos ADD COLUMN email VARCHAR"))
                if "password_hash" not in columns:
                    conn.execute(text("ALTER TABLE ngos ADD COLUMN password_hash VARCHAR"))
                if "phone" not in columns:
                    conn.execute(text("ALTER TABLE ngos ADD COLUMN phone VARCHAR"))

        if "offers" in inspector.get_table_names():
            offer_columns = [c["name"] for c in inspector.get_columns("offers")]
            with bind_engine.begin() as conn:
                if "food_name" not in offer_columns:
                    conn.execute(text("ALTER TABLE offers ADD COLUMN food_name VARCHAR"))
                if "food_category" not in offer_columns:
                    conn.execute(text("ALTER TABLE offers ADD COLUMN food_category VARCHAR"))
    except Exception:
        pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
