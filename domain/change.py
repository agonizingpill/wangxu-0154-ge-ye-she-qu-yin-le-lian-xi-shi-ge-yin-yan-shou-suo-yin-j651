"""索引事务日志。"""
from domain.inputs import fail, integer, one, rows, text


def append_change(conn, body, role):
    change = text(body, 'change')
    report = text(body, 'report')
    revision = integer(body, 'revision', 1)
    action = text(body, 'action')
    source=one(conn,'SELECT * FROM reports WHERE report=?',(report,))
    if source['revision']!=revision or action not in ('upsert','remove'):
        fail('Index event must reference a recognized current field report',code='stale_event')
    if action=='upsert' and not current(conn,report) or action=='remove' and source['state']!='withdrawn':
        fail('Event must agree with the certificate status',code='stale_event')
    sequence=conn.execute('SELECT coalesce(max(sequence),0)+1 FROM changes').fetchone()[0]

    row_id = conn.execute(
        'INSERT INTO changes (change, report, revision, action) VALUES (?, ?, ?, ?)',
        (change, report, revision, action,),
    ).lastrowid
    conn.execute('UPDATE changes SET sequence=? WHERE change=?',(sequence,change))
    recorded = one(
        conn,
        'SELECT change, report, revision, action FROM changes WHERE rowid=?',
        (row_id,),
    )
    return {**dict(recorded), 'row_id': row_id}



def change_record(conn, body, role):
    change = text(body, 'change')
    item = one(
        conn,
        'SELECT * FROM changes WHERE change=?',
        (change,),
        'Unknown changes reference',
    )

    return {
        **dict(item),
        'found': True,
    }



def report_change_log(conn, body, role):
    report = text(body, 'report')

    data = rows(
        conn,
        'SELECT change,action,sequence,revision FROM changes WHERE report=? ORDER BY sequence  LIMIT 100',
        (report,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def change_pages(conn, body, role):
    since = integer(body, 'since')

    data = rows(
        conn,
        'SELECT change,report,action,sequence FROM changes WHERE sequence>? ORDER BY sequence  LIMIT 100',
        (since,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def action_counts(conn, body, role):

    data = rows(
        conn,
        'SELECT action,count(*) AS n FROM changes GROUP BY action ORDER BY action  LIMIT 100',
        (),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def removed_index_events(conn, body, role):

    data = rows(
        conn,
        "SELECT change,report,sequence FROM changes WHERE action='remove' ORDER BY sequence  LIMIT 100",
        (),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def changes_by_centre(conn, body, role):
    centre = text(body, 'centre')

    data = rows(
        conn,
        'SELECT r.centre,ch.change,ch.report,ch.sequence FROM changes ch JOIN reports rp USING(report) JOIN rooms r USING(room) WHERE r.centre=? ORDER BY ch.sequence  LIMIT 100',
        (centre,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def changes_at_revision(conn, body, role):
    revision = integer(body, 'revision', 1)

    data = rows(
        conn,
        'SELECT change,report,action FROM changes WHERE revision>=? ORDER BY sequence  LIMIT 100',
        (revision,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



from domain.report import current


def index_backlog(conn,body,role):
    since=integer(body,'through')
    values=rows(conn,'SELECT change,sequence FROM changes WHERE sequence>? ORDER BY sequence LIMIT 100',(since,))
    tip=conn.execute('SELECT max(sequence) FROM changes').fetchone()[0] or 0
    return {'tip':tip,'pending':tip-since if tip>=since else 0,'events':values}
