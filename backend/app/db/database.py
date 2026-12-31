from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from backend.app.core.config import settings


connect_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}
engine = create_engine(settings.database_url, connect_args=connect_args)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


class Base(DeclarativeBase):
    pass


def initialize_database(bind=engine):
    Base.metadata.create_all(bind=bind)
    interview_columns = {
        column["name"] for column in inspect(bind).get_columns("interviews")
    }
    interview_migrations = {
        "duration_minutes": "INTEGER NOT NULL DEFAULT 30",
        "question_mode": "TEXT NOT NULL DEFAULT 'legacy'",
        "pending_followup": "TEXT",
        "questions_json": "TEXT",
    }
    with bind.begin() as connection:
        for column, definition in interview_migrations.items():
            if column not in interview_columns:
                connection.execute(
                    text(f"ALTER TABLE interviews ADD COLUMN {column} {definition}")
                )
        answer_columns = {
            column["name"] for column in inspect(bind).get_columns("answers")
        }
        if "is_followup" not in answer_columns:
            connection.execute(
                text("ALTER TABLE answers ADD COLUMN is_followup BOOLEAN NOT NULL DEFAULT 0")
            )


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
