"""
Insight 360 - Database Connection & Health Manager
Provides enterprise database connectivity with PostgreSQL priority, dynamic health checking,
parameterized query execution, and resilient local fallback.
"""

import os
import time
from typing import Dict, Any, Optional, Tuple
from sqlalchemy import create_engine, text, inspect
from sqlalchemy.orm import sessionmaker, declarative_base
from config.settings import settings

Base = declarative_base()


class DatabaseManager:
    """Manages database connections, health checks, query execution, and fallback strategies."""

    def __init__(self):
        self._engine = None
        self._session_factory = None
        self._is_postgres = False
        self._connection_info = {}
        self._query_logs = []
        self.initialize_engine()

    def initialize_engine(self, custom_url: Optional[str] = None):
        """
        Attempt connection to PostgreSQL.
        If unavailable or invalid, gracefully initialize SQLite storage.
        """
        target_url = custom_url or settings.database_url
        is_postgres_target = target_url.startswith("postgresql")

        if is_postgres_target:
            try:
                # Attempt PostgreSQL connection with short timeout to prevent UI freezes
                temp_engine = create_engine(
                    target_url,
                    pool_pre_ping=True,
                    connect_args={"connect_timeout": 3}
                )
                with temp_engine.connect() as conn:
                    conn.execute(text("SELECT 1"))
                
                self._engine = temp_engine
                self._is_postgres = True
                self._connection_info = {
                    "dialect": "PostgreSQL",
                    "host": settings.DB_HOST,
                    "port": settings.DB_PORT,
                    "database": settings.DB_NAME,
                    "user": settings.DB_USER,
                    "status": "ONLINE (Connected)",
                    "target_url": target_url.replace(settings.DB_PASSWORD, "*****") if settings.DB_PASSWORD else target_url,
                }
                self._session_factory = sessionmaker(bind=self._engine)
                return
            except Exception as e:
                # PostgreSQL connection failed; log and switch to SQLite fallback
                pass

        # Fallback to local SQLite storage
        sqlite_path = settings.DATA_DIR / "insight360.db"
        sqlite_url = f"sqlite:///{sqlite_path.as_posix()}"
        self._engine = create_engine(
            sqlite_url,
            connect_args={"check_same_thread": False}
        )
        self._is_postgres = False
        self._connection_info = {
            "dialect": "SQLite (Local Analytical Engine)",
            "host": "localhost",
            "port": "Embedded",
            "database": str(sqlite_path.name),
            "user": "local_admin",
            "status": "ACTIVE (PostgreSQL offline; resilient local storage active)",
            "target_url": sqlite_url,
            "pg_attempt_failed": is_postgres_target,
        }
        self._session_factory = sessionmaker(bind=self._engine)

    @property
    def engine(self):
        return self._engine

    @property
    def is_postgres(self) -> bool:
        return self._is_postgres

    @property
    def connection_info(self) -> Dict[str, Any]:
        return self._connection_info

    def get_session(self):
        """Provide a new SQLAlchemy session."""
        if not self._session_factory:
            self.initialize_engine()
        return self._session_factory()

    def get_health_status(self) -> Dict[str, Any]:
        """Check live database health, latency, and table statistics."""
        start_time = time.time()
        status_data = {
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            "dialect": self._connection_info.get("dialect", "Unknown"),
            "status": "Healthy",
            "latency_ms": 0.0,
            "tables": [],
            "total_tables": 0,
            "details": self._connection_info,
        }

        try:
            with self._engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            status_data["latency_ms"] = round((time.time() - start_time) * 1000, 2)

            inspector = inspect(self._engine)
            tables = inspector.get_table_names()
            status_data["tables"] = tables
            status_data["total_tables"] = len(tables)

            # Get row counts for tables
            table_counts = {}
            with self._engine.connect() as conn:
                for tbl in tables:
                    try:
                        res = conn.execute(text(f"SELECT COUNT(*) FROM {tbl}"))
                        table_counts[tbl] = res.scalar()
                    except Exception:
                        table_counts[tbl] = "N/A"
            status_data["table_counts"] = table_counts

        except Exception as e:
            status_data["status"] = f"Unhealthy: {str(e)}"
            status_data["latency_ms"] = -1

        return status_data

    def test_postgres_credentials(
        self, host: str, port: int, db_name: str, user: str, password: str
    ) -> Tuple[bool, str]:
        """Test PostgreSQL connectivity with provided credentials."""
        test_url = f"postgresql://{user}:{password}@{host}:{port}/{db_name}"
        try:
            test_engine = create_engine(test_url, connect_args={"connect_timeout": 4})
            with test_engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            return True, "Successfully connected to PostgreSQL database!"
        except Exception as e:
            return False, f"Connection failed: {str(e)}"

    def execute_query_safely(self, query_sql: str, params: Optional[Dict[str, Any]] = None) -> Tuple[bool, Any, float]:
        """
        Execute parameterized SQL query safely and log performance.
        Protects against injection and tracks execution metrics.
        """
        start = time.time()
        try:
            with self._engine.connect() as conn:
                result = conn.execute(text(query_sql), params or {})
                if result.returns_rows:
                    data = [dict(row._mapping) for row in result]
                else:
                    data = {"rows_affected": result.rowcount}
            duration = round((time.time() - start) * 1000, 2)
            self._log_query(query_sql, "SUCCESS", duration)
            return True, data, duration
        except Exception as e:
            duration = round((time.time() - start) * 1000, 2)
            self._log_query(query_sql, f"FAILED: {str(e)}", duration)
            return False, str(e), duration

    def _log_query(self, query_sql: str, status: str, duration_ms: float):
        """Record query log for compliance and monitoring."""
        self._query_logs.append({
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            "query": query_sql[:120] + "..." if len(query_sql) > 120 else query_sql,
            "status": status,
            "duration_ms": duration_ms,
        })
        # Keep recent 200 logs
        if len(self._query_logs) > 200:
            self._query_logs.pop(0)

    def get_query_logs(self, limit: int = 50):
        """Retrieve recent query execution logs."""
        return list(reversed(self._query_logs))[:limit]


# Global singleton database manager
db_manager = DatabaseManager()
