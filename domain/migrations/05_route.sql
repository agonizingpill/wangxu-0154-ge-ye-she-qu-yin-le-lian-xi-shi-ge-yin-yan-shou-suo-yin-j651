CREATE TABLE routes (
    route TEXT PRIMARY KEY,
    live_generation TEXT NOT NULL REFERENCES generations(generation),
    gray_generation TEXT NOT NULL REFERENCES generations(generation),
    percent INTEGER NOT NULL CHECK(percent BETWEEN 0 AND 100),
    salt TEXT NOT NULL,
    revision INTEGER NOT NULL DEFAULT 1,
    state TEXT NOT NULL DEFAULT 'active' CHECK(state IN ('active','stopped'))
);
