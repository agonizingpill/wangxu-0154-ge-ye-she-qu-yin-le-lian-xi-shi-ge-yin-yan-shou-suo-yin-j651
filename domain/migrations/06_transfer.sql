CREATE TABLE IF NOT EXISTS transfer_orders (
    transfer_order TEXT PRIMARY KEY,
    month INTEGER NOT NULL CHECK(month BETWEEN 1 AND 12),
    east_centre TEXT NOT NULL,
    west_centre TEXT NOT NULL,
    east_available INTEGER NOT NULL CHECK(east_available>=0),
    west_available INTEGER NOT NULL CHECK(west_available>=0),
    pair_count INTEGER NOT NULL CHECK(pair_count>=0),
    retunes INTEGER NOT NULL CHECK(retunes>=0),
    largest_difference REAL NOT NULL CHECK(largest_difference>=0)
);
CREATE TABLE IF NOT EXISTS transfer_pairs (
    transfer_order TEXT NOT NULL REFERENCES transfer_orders(transfer_order),
    ordinal INTEGER NOT NULL,
    east_room TEXT NOT NULL REFERENCES rooms(room),
    west_room TEXT NOT NULL REFERENCES rooms(room),
    east_reading REAL NOT NULL,
    west_reading REAL NOT NULL,
    difference REAL NOT NULL CHECK(difference>=0),
    retune INTEGER NOT NULL CHECK(retune IN (0,1)),
    PRIMARY KEY(transfer_order, ordinal),
    UNIQUE(transfer_order, east_room),
    UNIQUE(transfer_order, west_room)
);
CREATE TABLE IF NOT EXISTS transfer_unmatched (
    transfer_order TEXT NOT NULL REFERENCES transfer_orders(transfer_order),
    side TEXT NOT NULL CHECK(side IN ('east','west')),
    room TEXT NOT NULL REFERENCES rooms(room),
    reading REAL NOT NULL,
    PRIMARY KEY(transfer_order, side, room)
);
