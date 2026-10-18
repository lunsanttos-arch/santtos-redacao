"""Google Sheets via Apps Script. No external Python dependencies."""
import hashlib
import json
import re
import threading
import time
from contextlib import closing
from urllib.parse import urlparse
from urllib.request import Request, HTTPRedirectHandler, build_opener


def valid_url(url):
    return bool(re.fullmatch(r'https://script\.google\.com/macros/s/[A-Za-z0-9_-]+/exec',url))

class GoogleRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        u=urlparse(newurl)
        if u.scheme!='https' or u.hostname not in ['script.google.com','script.googleusercontent.com'] or u.username or u.password:
            raise ValueError('Redirecionamento não permitido.')
        return super().redirect_request(req,fp,code,msg,headers,newurl)

def rows_for(payload, approval):
    rows=[['titulo','texto_secundario','texto_principal']]
    for story in payload['stories']:
        if story.get('status') in ['derrubada','proximo_dia'] or (approval and not story.get('approved')):continue
        cells=[story.get(k,'') for k in ['gc_title','gc_secondary','gc_main']]
        if any(cells):rows.append(["'"+v if v.lstrip().startswith(('=','+','-','@')) else v for v in cells])
    return rows

def send(url, token, tab, rows):
    if not valid_url(url):raise ValueError('URL inválida.')
    request=Request(url,data=json.dumps({'token':token,'tab':tab,'rows':rows}).encode(),headers={'Content-Type':'application/json'})
    with build_opener(GoogleRedirect).open(request,timeout=15) as response:
        data=json.loads(response.read(100000))
    if data.get('ok') is not True:raise ValueError('Confira a chave, a aba e as permissões do Apps Script.')
    return data

def sync_once(connection, sender=send):
    # One worker serializes deliveries. Do not hold a DB lock during network IO.
    with closing(connection()) as c:
        jobs=[dict(r) for r in c.execute('SELECT s.*,e.revision,e.payload,p.approval FROM sheets s JOIN editions e ON e.id=s.edition_id JOIN programs p ON p.id=s.program_id WHERE s.retry_at<=?',(time.time(),))]
    for job in jobs:
        rows=rows_for(json.loads(job['payload']),job['approval'])
        key=hashlib.sha256(json.dumps([job['edition_id'],job['generation'],rows],ensure_ascii=False).encode()).hexdigest()
        if key==job['sent_key']:continue
        if not job['auto'] and job['state'] not in ['Pendente','Enviando']:continue
        with closing(connection()) as c:
            changed=c.execute('UPDATE sheets SET state=? WHERE program_id=? AND generation=?',('Enviando',job['program_id'],job['generation'])).rowcount;c.commit()
        if not changed:continue
        try:
            sender(job['url'],job['token'],job['tab'],rows)
            with closing(connection()) as c:
                c.execute('UPDATE sheets SET sent_key=?,state=?,last_time=?,retry_at=0 WHERE program_id=? AND generation=?',(key,'Sincronizado',time.time(),job['program_id'],job['generation']));c.commit()
        except Exception:
            with closing(connection()) as c:
                c.execute('UPDATE sheets SET state=?,retry_at=? WHERE program_id=? AND generation=?',('Erro: confira conexão, URL, chave e implantação',time.time()+15,job['program_id'],job['generation']));c.commit()

def start_worker(connection):
    def loop():
        while True:
            try:sync_once(connection)
            except Exception:pass
            time.sleep(1)
    threading.Thread(target=loop,name='GoogleSheets',daemon=True).start()
