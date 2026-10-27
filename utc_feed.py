"""UTC 23/03/2023: JSONPath selects strings; Table splits each string on '|'."""
import json
import secrets

COLUMNS = ('titulo', 'texto_secundario', 'texto_principal')
FIELDS = ('gc_title', 'gc_secondary', 'gc_main')


def initialize(c):
    # Keep old edition tokens as aliases so already configured UTCs keep working.
    c.execute('''CREATE TABLE IF NOT EXISTS utc_feeds(
        edition_id TEXT PRIMARY KEY REFERENCES editions(id), token TEXT UNIQUE NOT NULL
    )''')
    c.execute('''CREATE TABLE IF NOT EXISTS utc_program_feeds(
        program_id TEXT PRIMARY KEY REFERENCES programs(id),
        token TEXT UNIQUE NOT NULL,
        edition_id TEXT REFERENCES editions(id),
        enabled INTEGER NOT NULL DEFAULT 1
    )''')
    legacy = c.execute('''SELECT e.program_id,u.edition_id,u.token
        FROM utc_feeds u JOIN editions e ON e.id=u.edition_id ORDER BY u.rowid DESC''').fetchall()
    for row in legacy:
        c.execute('INSERT OR IGNORE INTO utc_program_feeds VALUES(?,?,?,1)',
                  (row['program_id'], row['token'], row['edition_id']))


def configure(c, program_id, operation, edition_id=None):
    cfg = c.execute('SELECT * FROM utc_program_feeds WHERE program_id=?', (program_id,)).fetchone()
    if operation == 'disable':
        c.execute('UPDATE utc_program_feeds SET enabled=0 WHERE program_id=?', (program_id,))
        return
    if cfg is None:
        c.execute('INSERT INTO utc_program_feeds VALUES(?,?,?,1)',
                  (program_id, secrets.token_hex(32), edition_id))
    elif operation == 'rotate':
        c.execute('UPDATE utc_program_feeds SET token=? WHERE program_id=?', (secrets.token_hex(32), program_id))
    elif operation in ('enable', 'publish'):
        c.execute('''UPDATE utc_program_feeds SET enabled=1,
            edition_id=COALESCE(?,edition_id) WHERE program_id=?''', (edition_id, program_id))
    if operation == 'rotate':
        c.execute('DELETE FROM utc_feeds WHERE edition_id IN (SELECT id FROM editions WHERE program_id=?)', (program_id,))


def entries(payload, approval=False):
    """One eligible GC per story, in rundown order, with explicit exclusion reasons."""
    included, excluded = [], []
    for story in payload.get('stories', []):
        values = [story.get(field, '') for field in FIELDS]
        reason = ('Pauta derrubada' if story.get('status') == 'derrubada' else
                  'Pauta adiada para o próximo dia' if story.get('status') == 'proximo_dia' else
                  'Aprovação pendente' if approval and not story.get('approved', False) else
                  'GC não preenchido' if not any(v.strip() for v in values) else None)
        if reason:
            excluded.append({'story': story.get('title', ''), 'reason': reason})
        else:
            included.append(dict(zip(COLUMNS, values)))
    return included, excluded


def cell(value):
    # UTC has no pipe escaping. Preserve the visible glyph with a broken bar;
    # double tildes because UTC interprets a single tilde as a display-only tag.
    return value.replace('|', '¦').replace('~', '~~').replace('\r\n', ' ').replace('\r', ' ').replace('\n', ' ')


def rows(payload, approval=False, layout='three'):
    result = []
    for item in entries(payload, approval)[0]:
        title, secondary, main = (cell(item[key]) for key in COLUMNS)
        if layout == 'two':
            # Existing two-field GT titles: title is a list tag, never sent on air.
            tag = title if title.strip() else 'GC'
            result.append(secondary + '~' + tag + '|' + main)
        else:
            result.append('|'.join((title, secondary, main)))
    return result


def configuration(c, program_id):
    cfg = c.execute('SELECT * FROM utc_program_feeds WHERE program_id=?', (program_id,)).fetchone()
    program = c.execute('SELECT id,name,approval FROM programs WHERE id=?', (program_id,)).fetchone()
    edition = c.execute('SELECT id,day,label,payload FROM editions WHERE id=? AND program_id=?',
                        (cfg['edition_id'], program_id)).fetchone() if cfg else None
    included, excluded = entries(json.loads(edition['payload']), bool(program['approval'])) if edition else ([], [])
    path = '/api/utc/feed?token=' + cfg['token'] if cfg else None
    return {'enabled': bool(cfg and cfg['enabled']), 'path': path,
            'two_field_path': path + '&layout=two' if path else None,
            'json_path': '$.rows[*]', 'group_by': 1, 'columns': list(COLUMNS),
            'program': {'id': program['id'], 'name': program['name']},
            'edition': {'id': edition['id'], 'day': edition['day'], 'label': edition['label'], 'program': program['name']} if edition else None,
            'editions': [dict(row) for row in c.execute('SELECT id,day,label FROM editions WHERE program_id=? ORDER BY day DESC,label', (program_id,))],
            'row_count': len(included), 'preview': included, 'excluded': excluded}


def feed(c, token, layout='three'):
    if not isinstance(token, str) or len(token) != 64 or layout not in ('three', 'two'):
        return None
    cfg = c.execute('''SELECT u.edition_id,p.approval FROM utc_program_feeds u
        JOIN programs p ON p.id=u.program_id WHERE u.enabled=1 AND
        (u.token=? OR u.program_id IN (SELECT e.program_id FROM utc_feeds old
            JOIN editions e ON e.id=old.edition_id WHERE old.token=?))''', (token, token)).fetchone()
    if cfg is None:
        return None
    edition = c.execute('SELECT payload FROM editions WHERE id=?', (cfg['edition_id'],)).fetchone()
    return {'rows': rows(json.loads(edition['payload']), bool(cfg['approval']), layout) if edition else []}
