CREATE TABLE reports (
    report TEXT PRIMARY KEY,
    room TEXT NOT NULL REFERENCES rooms(room),
    reading REAL NOT NULL,
    inspector TEXT NOT NULL,
    month INTEGER NOT NULL CHECK(month BETWEEN 1 AND 12),
    remarks TEXT NOT NULL,
    revision INTEGER NOT NULL DEFAULT 1,
    room_revision INTEGER NOT NULL DEFAULT 1,
    state TEXT NOT NULL DEFAULT 'released' CHECK(state IN ('released','withdrawn')),
    UNIQUE(room,month)
);
