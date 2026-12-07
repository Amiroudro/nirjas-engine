from __future__ import annotations

from contextlib import contextmanager
from types import SimpleNamespace

import pytest

# These tests specify the PostgreSQL migration-runner acceptance contract.
# The greenfield main branch does not yet contain that runtime module; keep the
# tests visible but explicitly deferred until the implementation is delivered.
pytest.importorskip(
    "nirjas_engine.postgres_migration_runner",
    reason="PostgreSQL migration runner is not implemented on main yet",
)

from nirjas_engine.postgres_migration_runner import (
    PostgresMigrationError,
    apply_postgres_migrations,
)
\n\nclass FakeCursor:
    def __init__(self, rows=()):
        self.rows = list(rows)
        self.statements = []

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def execute(self, sql, params=None, **kwargs):
        self.statements.append((sql, params, kwargs))
        if sql.lstrip().startswith("INSERT INTO postgres_schema_migrations"):
            self.rows.append(params)

    def fetchall(self):
        return list(self.rows)


class FakeConnection:
    def __init__(self, rows=()):
        self.info = SimpleNamespace(
            transaction_status=SimpleNamespace(name="IDLE")
        )
        self.db_cursor = FakeCursor(rows)
        self.commits = 0
        self.rollbacks = 0

    @contextmanager
    def transaction(self):
        self.info.transaction_status.name = "INTRANS"
        try:
            yield
        except Exception:
            self.rollbacks += 1
            raise
        else:
            self.commits += 1
        finally:
            self.info.transaction_status.name = "IDLE"

    def cursor(self):
        return self.db_cursor


