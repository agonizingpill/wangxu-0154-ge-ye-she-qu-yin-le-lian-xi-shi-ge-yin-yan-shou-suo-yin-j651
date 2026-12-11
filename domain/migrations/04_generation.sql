CREATE TABLE generations (
    generation TEXT PRIMARY KEY,
    parent TEXT NOT NULL,
    through INTEGER NOT NULL,
    state TEXT NOT NULL DEFAULT 'ready' CHECK(state IN ('ready','retired')),
    lifecycle INTEGER NOT NULL DEFAULT 1,
    document_count INTEGER NOT NULL DEFAULT 0,
    digest TEXT,
    UNIQUE(generation,parent)
);
CREATE TABLE postings (
    generation TEXT NOT NULL REFERENCES generations(generation),
    term TEXT NOT NULL,
    report TEXT NOT NULL REFERENCES reports(report),
    revision INTEGER NOT NULL,
    PRIMARY KEY(generation,term,report)
);
CREATE TABLE index_review (
    generation TEXT NOT NULL REFERENCES generations(generation),
    report TEXT NOT NULL REFERENCES reports(report),
    posting_revision INTEGER NOT NULL,
    PRIMARY KEY(generation,report,posting_revision)
);
