"""练习室结构验收台账。"""
from domain.inputs import fail, integer, number, one, rows, text


def register_room(conn, body, role):
    room = text(body, 'room')
    centre = text(body, 'centre')
    volume = integer(body, 'volume', 1,1000)
    max_db = number(body, 'max_db', 20,100)
    wall = text(body, 'wall')


    row_id = conn.execute(
        'INSERT INTO rooms (room, centre, volume, max_db, wall) VALUES (?, ?, ?, ?, ?)',
        (room, centre, volume, max_db, wall,),
    ).lastrowid

    recorded = one(
        conn,
        'SELECT room, centre, volume, max_db, wall FROM rooms WHERE rowid=?',
        (row_id,),
    )
    return {**dict(recorded), 'row_id': row_id}



def room_record(conn, body, role):
    room = text(body, 'room')
    item = one(
        conn,
        'SELECT * FROM rooms WHERE room=?',
        (room,),
        'Unknown rooms reference',
    )

    return {
        **dict(item),
        'found': True,
    }



def centre_inventory(conn, body, role):
    centre = text(body, 'centre')

    data = rows(
        conn,
        'SELECT room,wall,volume FROM rooms WHERE centre=? ORDER BY room  LIMIT 100',
        (centre,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def studio_sizes(conn, body, role):
    low = integer(body, 'low', 1,1000)
    high = integer(body, 'high', 1,1000)

    data = rows(
        conn,
        'SELECT room,volume FROM rooms WHERE volume BETWEEN ? AND ? ORDER BY volume,room  LIMIT 100',
        (low, high,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def quiet_rooms(conn, body, role):
    maximum = number(body, 'maximum', 20,100)

    data = rows(
        conn,
        'SELECT room,max_db FROM rooms WHERE max_db<=? ORDER BY max_db,room  LIMIT 100',
        (maximum,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def panel_groups(conn, body, role):
    centre = text(body, 'centre')

    data = rows(
        conn,
        'SELECT wall,count(*) AS spaces FROM rooms WHERE centre=? GROUP BY wall ORDER BY wall  LIMIT 100',
        (centre,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def suspended_rooms(conn, body, role):

    data = rows(
        conn,
        "SELECT room,revision FROM rooms WHERE state='suspended' ORDER BY room  LIMIT 100",
        (),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def open_volume(conn, body, role):

    data = rows(
        conn,
        "SELECT centre,sum(volume) AS total FROM rooms WHERE state='open' GROUP BY centre  LIMIT 100",
        (),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def suspend_room(conn, body, role):
    room = text(body, 'room')
    expected_revision = integer(body, 'revision', 1)
    previous = one(
        conn,
        'SELECT * FROM rooms WHERE room=?',
        (room,),
    )
    if previous['state'] != 'open':
        fail('Current business state does not support this change', code='wrong_state')
    if previous['revision'] != expected_revision:
        fail('A newer business revision is already present', code='stale_revision')

    conn.execute(
        'UPDATE rooms SET state=?, revision=revision+1 WHERE room=?',
        ('suspended', room),
    )

    return dict(one(
        conn,
        'SELECT room, state, revision FROM rooms WHERE room=?',
        (room,),
    ))
