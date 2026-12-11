CREATE TABLE changes (
    change TEXT PRIMARY KEY,
    report TEXT NOT NULL REFERENCES reports(report),
    revision INTEGER NOT NULL,
    action TEXT NOT NULL CHECK(action IN ('upsert','remove')),
    sequence INTEGER NOT NULL DEFAULT 0,
    UNIQUE(report,revision,action),
    UNIQUE(sequence)
);
