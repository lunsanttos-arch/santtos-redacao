"""Read-only JSON feed for UTC vMix JSON Data (23/03/2023).

A feed is tied to one edition; reading never changes the rundown or on-air state.
"""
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


def configuration(c, edition_id):
    row = c.execute('SELECT token FROM utc_feeds WHERE edition_id=?',
                    (edition_id,)).fetchone()
    return {
        'enabled': row is not None,
        'path': '/api/utc/feed?token=' + row['token'] if row else None,
        'json_path': '$.rows[*]',
        'group_by': 1,
        'columns': list(COLUMNS),
    }


def rows(payload, approval=False):
    result = []
    for story in payload.get('stories', []):
        if story.get('status') in ('derrubada', 'proximo_dia'):
            continue
        if approval and not story.get('approved', False):
            continue
        values = [story.get(field, '') for field in FIELDS]
        if not any(value.strip() for value in values):
            continue
        # JSON is text, not a spreadsheet: preserve formulas, accents and newlines.
        result.append(dict(zip(COLUMNS, values)))
    return result


def feed(c, token):
    if not isinstance(token, str) or len(token) != 64:
        return None
    row = c.execute('''SELECT e.payload,p.approval
        FROM utc_feeds u JOIN editions e ON e.id=u.edition_id
        JOIN programs p ON p.id=e.program_id WHERE u.token=?''', (token,)).fetchone()
    if row is None:
        return None
    return {'rows': rows(json.loads(row['payload']), bool(row['approval']))}
