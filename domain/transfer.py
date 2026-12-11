"""转场单：把东馆与西馆当月合格读数的房间配成对。

开单时冻结当时仍开放、当月报告仍有效的房间，之后晚到的撤回记录只影响
下一张新单。同一单号重试返回签单时保存的房对，不会重新换房。配对先求
最多对数，再让需要重新调音的场次最少，最后让相差最多的那对尽量接近。
"""
from collections import deque
from functools import lru_cache

from domain.inputs import fail, integer, one, rows, text

RETUNE_LIMIT = 3.0
DEFAULT_EAST = "hall-east"
DEFAULT_WEST = "hall-west"

ORDER_KEYS = ("transfer_order", "transfer", "order", "order_number", "order_no", "number")
EAST_KEYS = ("east_centre", "east_hall", "east", "from_centre", "from")
WEST_KEYS = ("west_centre", "west_hall", "west", "to_centre", "to")


def _pick(body, keys):
    for key in keys:
        if key in body:
            return text(body, key)
    return None


def _order(body):
    number = _pick(body, ORDER_KEYS)
    if number is None:
        fail("transfer_order requires text", 400, "invalid_input")
    return number


def _month(body):
    for key in ("month", "report_month"):
        if key in body:
            return integer(body, key, 1, 12)
    fail("month requires an integer within [1, 12]", 400, "invalid_input")


def eligible_rooms(conn, centre, month):
    """Rooms still open now whose released report for the month is still valid.

    A report that was withdrawn, a room that was suspended, a report recorded
    against an older room revision, or a reading above the room limit all drop
    out here. This is the query that must not count reports which were only
    filed and then withdrawn.
    """
    return rows(
        conn,
        """
        SELECT r.room AS room, p.reading AS reading
          FROM reports p JOIN rooms r ON p.room = r.room
         WHERE r.centre = ? AND p.month = ?
           AND r.state = 'open' AND p.state = 'released'
           AND p.room_revision = r.revision AND p.reading <= r.max_db
         ORDER BY r.room
        """,
        (centre, month),
    )


class _Flow:
    """Small residual network used for the bucket-level matching."""

    def __init__(self, size):
        self.size = size
        self.graph = [[] for _ in range(size)]

    def add(self, tail, head, capacity, cost):
        forward = [head, capacity, cost, len(self.graph[head])]
        backward = [tail, 0, -cost, len(self.graph[tail])]
        self.graph[tail].append(forward)
        self.graph[head].append(backward)
        return len(self.graph[tail]) - 1

    def run(self, source, sink, limit):
        total = 0
        cost = 0
        while total < limit:
            distance = [None] * self.size
            previous = [None] * self.size
            distance[source] = 0
            queue = deque([source])
            # Edge costs are only 0 or 1, so a 0-1 deque search keeps the
            # cheapest augmenting path at the front without a heap.
            while queue:
                node = queue.popleft()
                here = distance[node]
                for index, edge in enumerate(self.graph[node]):
                    head, capacity, price, _ = edge
                    if capacity <= 0:
                        continue
                    candidate = here + price
                    if distance[head] is None or candidate < distance[head]:
                        distance[head] = candidate
                        previous[head] = (node, index)
                        if price:
                            queue.append(head)
                        else:
                            queue.appendleft(head)
            if distance[sink] is None:
                break
            amount = limit - total
            node = sink
            while node != source:
                tail, index = previous[node]
                amount = min(amount, self.graph[tail][index][1])
                node = tail
            node = sink
            while node != source:
                tail, index = previous[node]
                edge = self.graph[tail][index]
                edge[1] -= amount
                self.graph[node][edge[3]][1] += amount
                node = tail
            total += amount
            cost += amount * distance[sink]
        return total, cost


def _matches(east_counts, west_counts, ceiling, limit):
    """Min-cost matching of buckets using only pairs within ``ceiling`` dB."""
    east = list(east_counts)
    west = list(west_counts)
    nodes = 2 + len(east) + len(west)
    source, sink = 0, nodes - 1
    flow = _Flow(nodes)
    for index, (_, count) in enumerate(east, start=1):
        flow.add(source, index, count, 0)
    for index, (_, count) in enumerate(west, start=1 + len(east)):
        flow.add(index, sink, count, 0)
    tracked = []
    for i, (left, left_count) in enumerate(east, start=1):
        for j, (right, right_count) in enumerate(west, start=1 + len(east)):
            gap = abs(left - right)
            if gap > ceiling:
                continue
            index = flow.add(i, j, min(left_count, right_count), 1 if gap > RETUNE_LIMIT else 0)
            tracked.append((i, index, (left, right, gap)))
    total, cost = flow.run(source, sink, limit)
    used = []
    for tail, index, (left, right, gap) in tracked:
        edge = flow.graph[tail][index]
        pushed = flow.graph[edge[0]][edge[3]][1]
        if pushed > 0:
            used.append((left, right, pushed, gap))
    return total, cost, used


@lru_cache(maxsize=1024)
def _plan(east_counts, west_counts):
    """Return the lexicographically best matching as value-pair counts.

    ``east_counts`` and ``west_counts`` are sorted ``(reading, count)`` tuples.
    The objective, in order, is: pair as many rooms as possible, then minimize
    pairs louder than the retune limit apart, then minimize the largest gap.
    """
    target = min(sum(count for _, count in east_counts), sum(count for _, count in west_counts))
    if target == 0:
        return ()
    gaps = sorted({abs(left - right) for left, _ in east_counts for right, _ in west_counts})
    total, heavy, _ = _matches(east_counts, west_counts, gaps[-1], target)
    if total != target:
        return ()
    # Feasibility of "target pairs with as few retunes as possible and every
    # gap at most the ceiling" is monotone in the ceiling, so binary search it.
    low, high = 0, len(gaps) - 1
    while low < high:
        middle = (low + high) // 2
        found, cost, _ = _matches(east_counts, west_counts, gaps[middle], target)
        if found == target and cost == heavy:
            high = middle
        else:
            low = middle + 1
    _, _, used = _matches(east_counts, west_counts, gaps[low], target)
    return tuple(sorted((left, right, count) for left, right, count, _ in used))


def _groups(rooms):
    buckets = {}
    for item in rooms:
        buckets.setdefault(item["reading"], []).append(item["room"])
    return {reading: sorted(names) for reading, names in buckets.items()}


def pair_rooms(east_rooms, west_rooms):
    """Pair actual rooms using the optimal value-level plan.

    Rooms sharing a reading are interchangeable, so the bucket plan is applied
    deterministically to rooms in name order. Any leftover room can only be on
    the larger side because every pair is allowed.
    """
    east_groups = _groups(east_rooms)
    west_groups = _groups(west_rooms)
    east_counts = tuple(sorted((reading, len(names)) for reading, names in east_groups.items()))
    west_counts = tuple(sorted((reading, len(names)) for reading, names in west_groups.items()))
    plan = _plan(east_counts, west_counts)
    east_used = {reading: 0 for reading in east_groups}
    west_used = {reading: 0 for reading in west_groups}
    pairs = []
    for east_reading, west_reading, count in plan:
        east_names = east_groups[east_reading]
        west_names = west_groups[west_reading]
        for offset in range(count):
            east_room = east_names[east_used[east_reading] + offset]
            west_room = west_names[west_used[west_reading] + offset]
            difference = abs(east_reading - west_reading)
            pairs.append({
                "east_room": east_room,
                "west_room": west_room,
                "east_reading": east_reading,
                "west_reading": west_reading,
                "difference": difference,
                "retune": difference > RETUNE_LIMIT,
            })
        east_used[east_reading] += count
        west_used[west_reading] += count
    pairs.sort(key=lambda pair: (pair["east_room"], pair["west_room"]))
    unmatched = []
    for reading, names in east_groups.items():
        for room in names[east_used[reading]:]:
            unmatched.append({"side": "east", "room": room, "reading": reading})
    for reading, names in west_groups.items():
        for room in names[west_used[reading]:]:
            unmatched.append({"side": "west", "room": room, "reading": reading})
    unmatched.sort(key=lambda item: (item["side"], item["room"]))
    return pairs, unmatched


def _payload(conn, order):
    pairs = rows(
        conn,
        """
        SELECT ordinal, east_room, west_room, east_reading, west_reading, difference, retune
          FROM transfer_pairs WHERE transfer_order = ? ORDER BY ordinal
        """,
        (order["transfer_order"],),
    )
    for pair in pairs:
        pair["retune"] = bool(pair["retune"])
    unmatched = rows(
        conn,
        "SELECT side, room, reading FROM transfer_unmatched WHERE transfer_order = ? ORDER BY side, room",
        (order["transfer_order"],),
    )
    return {
        "transfer_order": order["transfer_order"],
        "month": order["month"],
        "east_centre": order["east_centre"],
        "west_centre": order["west_centre"],
        "east_available": order["east_available"],
        "west_available": order["west_available"],
        "pair_count": order["pair_count"],
        "retunes": order["retunes"],
        "largest_difference": order["largest_difference"],
        "pairs": pairs,
        "unmatched": unmatched,
        "found": True,
    }


def open_transfer(conn, body, role):
    number = _order(body)
    existing = conn.execute(
        "SELECT * FROM transfer_orders WHERE transfer_order = ?", (number,)
    ).fetchone()
    if existing:
        # A retried order keeps the room pairs frozen when it was first signed,
        # even if a withdrawal arrived in between, and a retry may omit fields.
        return _payload(conn, existing)

    month = _month(body)
    east = _pick(body, EAST_KEYS) or DEFAULT_EAST
    west = _pick(body, WEST_KEYS) or DEFAULT_WEST
    if east == west:
        fail("The two halls must be different", 400, "invalid_input")

    east_rooms = eligible_rooms(conn, east, month)
    west_rooms = eligible_rooms(conn, west, month)
    pairs, unmatched = pair_rooms(east_rooms, west_rooms)
    retunes = sum(1 for pair in pairs if pair["retune"])
    largest = max((pair["difference"] for pair in pairs), default=0)

    conn.execute(
        """
        INSERT INTO transfer_orders
            (transfer_order, month, east_centre, west_centre, east_available, west_available,
             pair_count, retunes, largest_difference)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (number, month, east, west, len(east_rooms), len(west_rooms), len(pairs), retunes, largest),
    )
    for ordinal, pair in enumerate(pairs, start=1):
        conn.execute(
            """
            INSERT INTO transfer_pairs
                (transfer_order, ordinal, east_room, west_room, east_reading, west_reading,
                 difference, retune)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (number, ordinal, pair["east_room"], pair["west_room"], pair["east_reading"],
             pair["west_reading"], pair["difference"], int(pair["retune"])),
        )
    for item in unmatched:
        conn.execute(
            "INSERT INTO transfer_unmatched (transfer_order, side, room, reading) VALUES (?, ?, ?, ?)",
            (number, item["side"], item["room"], item["reading"]),
        )
    return _payload(conn, one(
        conn,
        "SELECT * FROM transfer_orders WHERE transfer_order = ?",
        (number,),
    ))


def transfer_record(conn, body, role):
    number = _order(body)
    order = one(
        conn,
        "SELECT * FROM transfer_orders WHERE transfer_order = ?",
        (number,),
        "Unknown transfer orders reference",
    )
    return _payload(conn, order)
