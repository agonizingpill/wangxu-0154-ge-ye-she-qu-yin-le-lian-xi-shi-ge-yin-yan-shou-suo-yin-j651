"""索引代际与增量倒排。"""
from domain.inputs import fail, integer, one, rows, text


def build_generation(conn, body, role):
    generation = text(body, 'generation')
    parent = text(body, 'parent')
    through = integer(body, 'through')
    initial=0
    if parent!='root':
        base=one(conn,'SELECT * FROM generations WHERE generation=?',(parent,))
        if base['state']!='ready':
            fail('Cannot branch an unretained parent',code='retired_parent')
        initial=base['through']
    tip=conn.execute('SELECT coalesce(max(sequence),0) FROM changes').fetchone()[0]
    if not initial<=through<=tip:
        fail('Generation cursor is beyond the available index events',code='index_watermark')

    row_id = conn.execute(
        'INSERT INTO generations (generation, parent, through) VALUES (?, ?, ?)',
        (generation, parent, through,),
    ).lastrowid
    fill(conn,generation,parent,initial,through)
    recorded = one(
        conn,
        'SELECT generation, parent, through FROM generations WHERE rowid=?',
        (row_id,),
    )
    return {**dict(recorded), 'row_id': row_id}



def generation_record(conn, body, role):
    generation = text(body, 'generation')
    item = one(
        conn,
        'SELECT * FROM generations WHERE generation=?',
        (generation,),
        'Unknown generations reference',
    )

    return {
        **dict(item),
        'found': True,
    }



def generation_history(conn, body, role):
    parent = text(body, 'parent')

    data = rows(
        conn,
        'SELECT generation,parent,through,state FROM generations WHERE parent=? ORDER BY through,generation  LIMIT 100',
        (parent,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def posting_terms(conn, body, role):
    generation = text(body, 'generation')

    data = rows(
        conn,
        'SELECT term,count(*) AS documents FROM postings WHERE generation=? GROUP BY term ORDER BY term  LIMIT 100',
        (generation,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def report_posting_list(conn, body, role):
    generation = text(body, 'generation')
    report = text(body, 'report')

    data = rows(
        conn,
        'SELECT term,report,revision FROM postings WHERE generation=? AND report=? ORDER BY term  LIMIT 100',
        (generation, report,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def candidate_coverage(conn, body, role):
    through = integer(body, 'through')

    data = rows(
        conn,
        'SELECT generation,document_count FROM generations WHERE through>=? ORDER BY generation  LIMIT 100',
        (through,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def obsolete_generations(conn, body, role):

    data = rows(
        conn,
        "SELECT generation,through FROM generations WHERE state='retired' ORDER BY generation  LIMIT 100",
        (),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def branch_extensions(conn, body, role):

    data = rows(
        conn,
        'SELECT parent,count(*) AS versions FROM generations GROUP BY parent ORDER BY parent  LIMIT 100',
        (),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def retire_generation(conn, body, role):
    generation = text(body, 'generation')
    expected_revision = integer(body, 'revision', 1)
    previous = one(
        conn,
        'SELECT * FROM generations WHERE generation=?',
        (generation,),
    )
    if previous['state'] != 'ready':
        fail('Current business state does not support this change', code='wrong_state')
    if previous['lifecycle'] != expected_revision:
        fail('A newer business revision is already present', code='stale_revision')
    if conn.execute('SELECT 1 FROM routes WHERE live_generation=? OR gray_generation=?',(generation,generation)).fetchone():
        fail('Routing reference still pins this generation',code='pinned_generation')
    conn.execute(
        'UPDATE generations SET state=?, lifecycle=lifecycle+1 WHERE generation=?',
        ('retired', generation),
    )

    return dict(one(
        conn,
        'SELECT generation, state, lifecycle FROM generations WHERE generation=?',
        (generation,),
    ))




def tokenize(value):
    from re import findall
    return sorted(set(findall(r'\w+',value.casefold())))


def fill(conn,key,parent,first,through):
    if parent!='root':
        conn.execute('INSERT INTO postings SELECT ?,term,report,revision FROM postings WHERE generation=?',(key,parent))
    for event in rows(conn,'SELECT * FROM changes WHERE sequence BETWEEN ? AND ? ORDER BY sequence',(first+1,through)):
        conn.execute('DELETE FROM postings WHERE generation=? AND report=?',(key,event['report']))
        if event['action']=='remove':
            continue
        item=conn.execute('SELECT * FROM reports WHERE report=?',(event['report'],)).fetchone()
        if item['revision']!=event['revision']:
            continue
        for term in tokenize(item['remarks']):
            conn.execute('INSERT INTO postings VALUES (?,?,?,?)',(key,term,item['report'],item['revision']))
    count=conn.execute('SELECT count(DISTINCT report) FROM postings WHERE generation=?',(key,)).fetchone()[0]
    from hashlib import sha256
    listing=rows(conn,'SELECT term,report,revision FROM postings WHERE generation=? ORDER BY term,report',(key,))
    conn.execute('UPDATE generations SET document_count=?,digest=? WHERE generation=?',(count,sha256(repr(listing).encode()).hexdigest(),key))



def reconcile(conn):
    conn.execute("""
      INSERT OR IGNORE INTO index_review
      SELECT DISTINCT p.generation,p.report,p.revision FROM postings p
      JOIN reports f USING(report) JOIN rooms r USING(room)
      WHERE f.state!='released' OR f.revision!=p.revision OR r.state!='open' OR r.revision!=f.room_revision
    """)


def stale_posting_review(conn, body, role):
    generation = text(body, 'generation')
    one(
                                 conn,
                                 'SELECT 1 FROM generations WHERE generation=?',
                                 (generation,),
                              )

    data = rows(
        conn,
        'SELECT generation,report,posting_revision FROM index_review WHERE generation=? ORDER BY report LIMIT 100',
        (generation,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }
