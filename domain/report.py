"""隔音验收报告。"""
from domain.inputs import fail, integer, number, one, rows, text


def record_report(conn, body, role):
    report = text(body, 'report')
    room = text(body, 'room')
    reading = number(body, 'reading', 20,140)
    inspector = text(body, 'inspector')
    month = integer(body, 'month', 1,12)
    remarks = text(body, 'remarks')
    place=one(conn,'SELECT * FROM rooms WHERE room=?',(room,))
    if place['state']!='open':
        fail('The practice room is suspended',code='room_closed')
    if reading>place['max_db']:
        fail('Sound reading exceeds the acceptance limit',code='failed_acoustics')

    row_id = conn.execute(
        'INSERT INTO reports (report, room, reading, inspector, month, remarks) VALUES (?, ?, ?, ?, ?, ?)',
        (report, room, reading, inspector, month, remarks,),
    ).lastrowid
    conn.execute('UPDATE reports SET room_revision=? WHERE report=?',(place['revision'],report))
    recorded = one(
        conn,
        'SELECT report, room, reading, inspector, month, remarks FROM reports WHERE rowid=?',
        (row_id,),
    )
    return {**dict(recorded), 'row_id': row_id}



def report_record(conn, body, role):
    report = text(body, 'report')
    item = one(
        conn,
        'SELECT * FROM reports WHERE report=?',
        (report,),
        'Unknown reports reference',
    )

    return {
        **dict(item),
        'found': True,
    }



def room_reports(conn, body, role):
    room = text(body, 'room')

    data = rows(
        conn,
        'SELECT report,month,reading FROM reports WHERE room=? ORDER BY month  LIMIT 100',
        (room,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def examiner_reports(conn, body, role):
    inspector = text(body, 'inspector')

    data = rows(
        conn,
        'SELECT report,room,reading FROM reports WHERE inspector=? ORDER BY report  LIMIT 100',
        (inspector,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def monthly_proofs(conn, body, role):
    room = text(body, 'room')

    data = rows(
        conn,
        'SELECT month,count(*) AS reports FROM reports WHERE room=? GROUP BY month  LIMIT 100',
        (room,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def passing_readings(conn, body, role):
    centre = text(body, 'centre')

    data = rows(
        conn,
        """SELECT p.report,p.reading,r.max_db FROM reports p JOIN rooms r USING(room)
            WHERE p.reading<=r.max_db AND r.centre=?
              AND p.state='released' AND r.state='open' AND p.room_revision=r.revision
            ORDER BY p.reading,p.report LIMIT 100""",
        (centre,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def closed_certificates(conn, body, role):

    data = rows(
        conn,
        "SELECT report,revision FROM reports WHERE state='withdrawn' ORDER BY report  LIMIT 100",
        (),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def weak_soundroom(conn, body, role):
    centre = text(body, 'centre')

    data = rows(
        conn,
        'SELECT p.report,p.reading-r.max_db AS excess FROM reports p JOIN rooms r USING(room) WHERE p.reading>r.max_db AND r.centre=? ORDER BY excess DESC,p.report  LIMIT 100',
        (centre,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def withdraw_report(conn, body, role):
    report = text(body, 'report')
    expected_revision = integer(body, 'revision', 1)
    previous = one(
        conn,
        'SELECT * FROM reports WHERE report=?',
        (report,),
    )
    if previous['state'] != 'released':
        fail('Current business state does not support this change', code='wrong_state')
    if previous['revision'] != expected_revision:
        fail('A newer business revision is already present', code='stale_revision')

    conn.execute(
        'UPDATE reports SET state=?, revision=revision+1 WHERE report=?',
        ('withdrawn', report),
    )

    return dict(one(
        conn,
        'SELECT report, state, revision FROM reports WHERE report=?',
        (report,),
    ))




def current(conn,report):
    row=conn.execute('SELECT p.*,r.max_db,r.state AS room_state,r.revision AS room_version,r.centre FROM reports p JOIN rooms r USING(room) WHERE report=?',(report,)).fetchone()
    return dict(row) if row and row['state']=='released' and row['room_state']=='open' and row['room_revision']==row['room_version'] and row['reading']<=row['max_db'] else None
