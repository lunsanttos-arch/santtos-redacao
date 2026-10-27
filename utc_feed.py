"""UTC 23/03/2023: JSONPath selects strings; Table splits each string on '|'."""
import json
import secrets

COLUMNS = ('titulo', 'texto_secundario', 'texto_principal')
FIELDS = ('gc_title', 'gc_secondary', 'gc_main')


def initialize(c):
    c.execute('''CREATE TABLE IF NOT EXISTS utc_feeds(
        edition_id TEXT PRIMARY KEY REFERENCES editions(id),
        token TEXT UNIQUE NOT NULL
    )''')


def configure(c, edition_id, operation):
    if operation == 'disable':
        c.execute('DELETE FROM utc_feeds WHERE edition_id=?', (edition_id,))
    elif operation in ('enable', 'rotate'):
        existing = c.execute('SELECT token FROM utc_feeds WHERE edition_id=?',
                             (edition_id,)).fetchone()
        if operation == 'rotate' or existing is None:
            c.execute('INSERT OR REPLACE INTO utc_feeds VALUES(?,?)',
                      (edition_id, secrets.token_hex(32)))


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


def configuration(c, edition_id):
    cfg = c.execute('SELECT token FROM utc_feeds WHERE edition_id=?', (edition_id,)).fetchone()
    edition = c.execute('''SELECT e.day,e.label,e.payload,p.name,p.approval
        FROM editions e JOIN programs p ON p.id=e.program_id WHERE e.id=?''', (edition_id,)).fetchone()
    included, excluded = entries(json.loads(edition['payload']), bool(edition['approval']))
    path = '/api/utc/feed?token=' + cfg['token'] if cfg else None
    return {'enabled': cfg is not None, 'path': path,
            'two_field_path': path + '&layout=two' if path else None,
            'json_path': '$.rows[*]', 'group_by': 1, 'columns': list(COLUMNS),
            'edition': {'day': edition['day'], 'label': edition['label'], 'program': edition['name']},
            'row_count': len(included), 'preview': included, 'excluded': excluded}


def feed(c, token, layout='three'):
    if not isinstance(token, str) or len(token) != 64 or layout not in ('three', 'two'):
        return None
    row = c.execute('''SELECT e.payload,p.approval
        FROM utc_feeds u JOIN editions e ON e.id=u.edition_id
        JOIN programs p ON p.id=e.program_id WHERE u.token=?''', (token,)).fetchone()
    if row is None:
        return None
    return {'rows': rows(json.loads(row['payload']), bool(row['approval']), layout)}
