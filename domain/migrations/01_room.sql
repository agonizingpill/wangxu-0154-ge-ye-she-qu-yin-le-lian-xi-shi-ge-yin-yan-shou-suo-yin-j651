CREATE TABLE IF NOT EXISTS demo_manifest (
    fixture TEXT PRIMARY KEY,
    installed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE rooms (
    room TEXT PRIMARY KEY,
    centre TEXT NOT NULL,
    volume INTEGER NOT NULL CHECK(volume>0),
    max_db REAL NOT NULL CHECK(max_db>0),
    wall TEXT NOT NULL,
    revision INTEGER NOT NULL DEFAULT 1,
    state TEXT NOT NULL DEFAULT 'open' CHECK(state IN ('open','suspended')),
    UNIQUE(centre,room)
);
