import time
from typing import Generator, Dict, Any
from sqlalchemy import create_engine, text
from sqlalchemy.orm import declarative_base, sessionmaker, Session
from app.core.config import settings

connect_args = {}
engine_kwargs: Dict[str, Any] = {
    "echo": settings.DB_ECHO,
    "pool_pre_ping": True,
}

if settings.DATABASE_URL.startswith("sqlite"):
    connect_args["check_same_thread"] = False
    engine_kwargs["connect_args"] = connect_args
else:
    # PostgreSQL connection pooling parameters
    engine_kwargs["pool_size"] = settings.DB_POOL_SIZE
    engine_kwargs["max_overflow"] = settings.DB_MAX_OVERFLOW
    engine_kwargs["pool_timeout"] = settings.DB_POOL_TIMEOUT

engine = create_engine(settings.DATABASE_URL, **engine_kwargs)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db() -> Generator[Session, None, None]:
    """Dependency providing a transactional database session per request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def check_db_connectivity() -> Dict[str, Any]:
    """Inspect database connectivity, dialect, and query round-trip latency."""
    start_time = time.time()
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        latency = round((time.time() - start_time) * 1000, 2)
        return {
            "connected": True,
            "dialect": engine.dialect.name,
            "latencyMs": latency,
            "error": None,
        }
    except Exception as exc:
        latency = round((time.time() - start_time) * 1000, 2)
        return {
            "connected": False,
            "dialect": engine.dialect.name,
            "latencyMs": latency,
            "error": str(exc),
        }


def ensure_schema_compatible(target_engine=None) -> None:
    """Safely apply additive column and SQLite constraint upgrades to an existing database."""
    eng = target_engine or engine
    if eng.dialect.name != "sqlite":
        return

    additive_columns = {
        "profiles": [
            ("timezone", "VARCHAR(64) NOT NULL DEFAULT 'Asia/Kolkata'"),
            ("wake_word_enabled", "BOOLEAN NOT NULL DEFAULT 0"),
            ("wake_phrase", "VARCHAR(32) NOT NULL DEFAULT 'Hey Siri'"),
            ("auto_voice_response", "BOOLEAN NOT NULL DEFAULT 1"),
            ("auto_submit_voice", "BOOLEAN NOT NULL DEFAULT 1"),
            ("voice_silence_timeout_ms", "INTEGER NOT NULL DEFAULT 1800"),
            ("snooze_interval_minutes", "INTEGER NOT NULL DEFAULT 10"),
            ("sound_notifications_enabled", "BOOLEAN NOT NULL DEFAULT 1"),
            ("browser_notifications_enabled", "BOOLEAN NOT NULL DEFAULT 0"),
        ],
        "reminders": [
            ("medication_id", "VARCHAR(36)"),
            ("schedule_id", "VARCHAR(36)"),
            ("dosage", "VARCHAR(64)"),
            ("instructions", "VARCHAR(64)"),
        ],
        "notifications": [
            ("source_key", "VARCHAR(128)"),
        ],
        "doses": [
            ("snoozed_until", "DATETIME"),
            ("snooze_count", "INTEGER NOT NULL DEFAULT 0"),
        ],
    }

    with eng.begin() as conn:
        existing_tables = {
            row[0]
            for row in conn.execute(text("SELECT name FROM sqlite_master WHERE type='table'")).fetchall()
        }

        for table_name, columns in additive_columns.items():
            if table_name not in existing_tables:
                continue
            existing_cols = {
                row[1]
                for row in conn.execute(text(f"PRAGMA table_info({table_name})")).fetchall()
            }
            for col_name, col_def in columns:
                if col_name not in existing_cols:
                    conn.execute(text(f"ALTER TABLE {table_name} ADD COLUMN {col_name} {col_def}"))

        if "profiles" in existing_tables:
            profile_cols = {
                row[1]
                for row in conn.execute(text("PRAGMA table_info(profiles)")).fetchall()
            }
            if "wake_phrase" in profile_cols:
                conn.execute(
                    text(
                        "UPDATE profiles SET wake_phrase = 'Hey Siri' "
                        "WHERE wake_phrase = 'Hey Aura'"
                    )
                )

        if "doses" in existing_tables:
            ddl_row = conn.execute(
                text("SELECT sql FROM sqlite_master WHERE type='table' AND name='doses'")
            ).fetchone()
            ddl_sql = (ddl_row[0] or "") if ddl_row else ""
            if "'snoozed'" not in ddl_sql:
                conn.execute(text("PRAGMA foreign_keys=OFF"))
                conn.execute(
                    text(
                        """
                        CREATE TABLE doses_migrated (
                            id VARCHAR(36) NOT NULL PRIMARY KEY,
                            medication_id VARCHAR(36) NOT NULL REFERENCES medications(id) ON DELETE CASCADE,
                            user_id VARCHAR(36) NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                            schedule_id VARCHAR(36) REFERENCES schedules(id) ON DELETE SET NULL,
                            dosage VARCHAR(64) NOT NULL,
                            scheduled_time VARCHAR(8) NOT NULL,
                            scheduled_slot VARCHAR(24) NOT NULL,
                            instructions VARCHAR(24) NOT NULL,
                            status VARCHAR(16) NOT NULL DEFAULT 'pending',
                            taken_at DATETIME,
                            snoozed_until DATETIME,
                            snooze_count INTEGER NOT NULL DEFAULT 0,
                            dose_date VARCHAR(10) NOT NULL,
                            created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                            CONSTRAINT chk_dose_status CHECK (status IN ('taken', 'missed', 'skipped', 'pending', 'snoozed')),
                            CONSTRAINT chk_dose_slot CHECK (scheduled_slot IN ('morning', 'afternoon', 'evening', 'night'))
                        )
                        """
                    )
                )
                conn.execute(
                    text(
                        """
                        INSERT INTO doses_migrated (
                            id, medication_id, user_id, schedule_id, dosage,
                            scheduled_time, scheduled_slot, instructions, status,
                            taken_at, snoozed_until, snooze_count, dose_date, created_at
                        )
                        SELECT
                            id, medication_id, user_id, schedule_id, dosage,
                            scheduled_time, scheduled_slot, instructions, status,
                            taken_at, snoozed_until, COALESCE(snooze_count, 0), dose_date, created_at
                        FROM doses
                        """
                    )
                )
                conn.execute(text("DROP TABLE doses"))
                conn.execute(text("ALTER TABLE doses_migrated RENAME TO doses"))
                conn.execute(text("CREATE INDEX IF NOT EXISTS ix_doses_medication_id ON doses (medication_id)"))
                conn.execute(text("CREATE INDEX IF NOT EXISTS ix_doses_user_id ON doses (user_id)"))
                conn.execute(text("CREATE INDEX IF NOT EXISTS ix_doses_dose_date ON doses (dose_date)"))
                conn.execute(text("PRAGMA foreign_keys=ON"))
