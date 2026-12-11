"""Open the small SQLite store and apply local migrations atomically."""
from contextlib import contextmanager
import os
from pathlib import Path
import sqlite3
from threading import Lock

from runtime.errors import BusinessError

BASE = Path(__file__).resolve().parents[1]
DOMAIN = BASE / "domain"


def location():
    return Path(os.environ.get("SERVICE_DATABASE", "./data/service.sqlite3"))


def statements(path):
    buffer = []
    for line in path.read_text(encoding="utf-8").splitlines(keepends=True):
        buffer.append(line)
        value = "".join(buffer)
        if sqlite3.complete_statement(value):
            yield value.strip()
            buffer.clear()
    if any(line.strip() and not line.lstrip().startswith("--") for line in buffer):
        raise RuntimeError(f"Incomplete SQL in {path.name}")


def initialize(conn):
    schema = DOMAIN / "schema.sql"
    migrations = sorted((DOMAIN / "migrations").glob("*.sql"))
    known = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name='service_metadata'"
    ).fetchone()
    if known and not migrations and conn.execute(
        "SELECT 1 FROM service_metadata WHERE name='schema:domain'"
    ).fetchone():
        return
    conn.execute("BEGIN IMMEDIATE")
    try:
        for sql in statements(BASE / "runtime" / "schema.sql"):
            conn.execute(sql)
        for key, path in [("schema:domain", schema), *((f"schema:{p.name}", p) for p in migrations)]:
            if not path.is_file() or conn.execute(
                "SELECT 1 FROM service_metadata WHERE name=?", (key,),
            ).fetchone():
                continue
            for sql in statements(path):
                conn.execute(sql)
            conn.execute("INSERT INTO service_metadata VALUES (?, 'applied')", (key,))
        conn.commit()
    except BaseException:
        conn.rollback()
        raise


def connect(path=None, shared=False):
    path = Path(path) if path is not None else location()
    if str(path) != ":memory:":
        path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, timeout=8, check_same_thread=not shared)
    conn.row_factory = sqlite3.Row
    try:
        conn.execute("PRAGMA busy_timeout=8000")
        conn.execute("PRAGMA foreign_keys=ON")
        conn.execute("PRAGMA journal_mode=WAL")
        initialize(conn)
    except BaseException:
        conn.close()
        raise
    return conn


def _identity(path):
    try:
        status = os.stat(path)
    except OSError:
        return None
    return (status.st_dev, status.st_ino)


class _Lease:
    """A checked-out shared connection; ``close`` returns it to its owner."""

    def __init__(self, owner, conn):
        self._owner = owner
        self._conn = conn
        self._closed = False

    def __getattr__(self, name):
        return getattr(self._conn, name)

    def close(self):
        if not self._closed:
            self._closed = True
            self._owner.release()


class _Pool:
    """One long-lived connection per database file, handed out one at a time.

    SQLite serializes writers on a file anyway, so a single lease per file
    keeps the same isolation while avoiding repeated setup and teardown. The
    handle is reopened if the file behind the path is replaced (for example a
    restored snapshot) so writes never land on the previous inode.
    """

    def __init__(self, path):
        self.path = path
        self.identity = _identity(path)
        self.conn = None
        self.lock = Lock()
        self.leases = 0

    def checkout(self):
        self.lock.acquire()
        try:
            identity = _identity(self.path)
            if self.conn is None or identity != self.identity:
                if self.conn is not None:
                    self.conn.close()
                self.conn = connect(self.path, shared=True)
                self.identity = _identity(self.path)
            return _Lease(self, self.conn)
        except BaseException:
            self.lock.release()
            raise

    def release(self):
        self.lock.release()
        with _pools.lock:
            self.leases -= 1


class _Pools:
    def __init__(self):
        self.entries = {}
        self.lock = Lock()


_pools = _Pools()


def reusable(path=None):
    """Lease the pooled connection for the database file behind ``path``."""
    key = str(Path(path) if path is not None else location())
    with _pools.lock:
        pool = _pools.entries.get(key)
        if pool is None:
            pool = _pools.entries[key] = _Pool(key)
            # Close idle leases whose database file has been removed (temporary
            # stores) so a long-lived process does not hold them.
            for stale_key in [name for name in _pools.entries if not os.path.exists(name)]:
                stale = _pools.entries[stale_key]
                if stale is pool or stale.leases:
                    continue
                del _pools.entries[stale_key]
                if stale.conn is not None:
                    stale.conn.close()
        pool.leases += 1
    try:
        return pool.checkout()
    except BaseException:
        pool.release()
        raise


@contextmanager
def transaction(path=None, *, write=True):
    """Run one command in a transaction on the pooled connection.

    Opening a connection runs schema discovery and ``PRAGMA journal_mode``, and
    closing a WAL connection flushes or checkpoints the log. Repeating that for
    every short command cost more than the command itself, so a burst of
    transfer orders could not meet its response budget. The connection stays
    open and is leased for the duration of the transaction instead; each lease
    still commits or rolls back on its own.
    """
    conn = reusable(path)
    try:
        conn.execute("BEGIN IMMEDIATE" if write else "BEGIN")
        yield conn
        conn.commit()
    except sqlite3.IntegrityError as error:
        conn.rollback()
        raise BusinessError("This record conflicts with persistent constraints", code="constraint") from error
    except BaseException:
        conn.rollback()
        raise
    finally:
        conn.close()
