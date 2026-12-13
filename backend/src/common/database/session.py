"""SQLAlchemy 2.0 Base, SQLite WAL + Foreign Key + Busy Timeout engine & session helper."""

from contextlib import contextmanager
from pathlib import Path
from typing import Iterator, Optional

from sqlalchemy import Engine, create_engine, event
from sqlalchemy.orm import Session, declarative_base, sessionmaker

from common.config.paths import DEFAULT_DB_PATH
from common.logging import logger

Base = declarative_base()


def resolve_sqlite_url(db_path: Optional[Path | str] = None) -> tuple[str, Path]:
    if db_path is None:
        resolved = DEFAULT_DB_PATH
        return f"sqlite:///{resolved.as_posix()}", resolved
    if str(db_path).startswith("sqlite://"):
        return str(db_path), Path("in_memory")
    resolved = Path(db_path).resolve()
    return f"sqlite:///{resolved.as_posix()}", resolved


def create_sqlite_engine(db_url: str, *, is_in_memory: bool = False, echo: bool = False) -> Engine:
    engine = create_engine(db_url, echo=echo, connect_args={"check_same_thread": False})

    @event.listens_for(engine, "connect")
    def _set_sqlite_pragmas(dbapi_connection, _connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON;")
        cursor.execute("PRAGMA busy_timeout=5000;")
        if not is_in_memory:
            cursor.execute("PRAGMA journal_mode=WAL;")
        cursor.close()

    return engine


class DatabaseSessionManager:
    """Quản lý SQLAlchemy 2.0 Engine & SessionLocal dùng chung cho API, Worker và CLI."""

    def __init__(self, db_path: Optional[Path | str] = None, echo: bool = False):
        import common.database.models_registry  # noqa: F401

        self.db_url, self.db_path = resolve_sqlite_url(db_path)
        is_mem = self.db_path == Path("in_memory")
        if not is_mem:
            self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.engine = create_sqlite_engine(self.db_url, is_in_memory=is_mem, echo=echo)
        self.SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=self.engine)

    def create_all_tables(self) -> None:
        # Nạp toàn bộ 8 ORM models vào Base.metadata trước khi create_all
        import common.database.models_registry  # noqa: F401

        Base.metadata.create_all(bind=self.engine)
        logger.info(f"Đã khởi tạo/xác thực lược đồ CSDL tại: {self.db_url}")

    @contextmanager
    def get_session(self) -> Iterator[Session]:
        session: Session = self.SessionLocal()
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()
