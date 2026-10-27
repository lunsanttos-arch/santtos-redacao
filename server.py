"""Santtos Redação — servidor local, Python 3.11+, sem dependências externas."""
import csv
import hashlib
import hmac
import io
import json
import os
from pathlib import Path
import secrets
import socket
import sqlite3
import time
import workflow
import utc_feed
from http import cookies
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

ROOT = Path(__file__).resolve().parent
DATA = Path(os.environ.get('SANTTOS_DATA', ROOT / 'data'))
DATA.mkdir(parents=True, exist_ok=True)
DB = DATA / 'redacao.sqlite3'
ROLES = ['admin', 'diretor', 'editor', 'produtor', 'reporter', 'dtv']
LEAD = ['admin', 'diretor', 'editor', 'produtor']
VIDEO_EDITORS = ['admin', 'diretor', 'editor']
STATUSES = {'em_producao':'Em produção','falta_video':'Falta vídeo','pronta':'Pronta','no_ar':'No ar','exibida':'Exibida','derrubada':'Derrubada','proximo_dia':'Próximo dia'}
TYPES = ['VT', 'ILUSTRA', 'BOLETIM', 'VV', 'CHAMADA', 'VINHETA', 'COMERCIAL', 'OUTRO']

class Problem(Exception):
    def __init__(self, status, message): self.status, self.message = status, message

def connection():
    c = sqlite3.connect(DB, timeout=15)
    c.row_factory = sqlite3.Row
    c.execute('PRAGMA foreign_keys=ON')
    return c

def initialize():
    with connection() as c:
        c.execute('PRAGMA journal_mode=WAL')
        c.executescript('''
        CREATE TABLE IF NOT EXISTS users(id TEXT PRIMARY KEY, name TEXT NOT NULL, login TEXT UNIQUE NOT NULL, salt TEXT NOT NULL, password TEXT NOT NULL, role TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY, user_id TEXT REFERENCES users(id), expires REAL NOT NULL);
        CREATE TABLE IF NOT EXISTS programs(id TEXT PRIMARY KEY, name TEXT NOT NULL, approval INTEGER NOT NULL DEFAULT 0);
        CREATE TABLE IF NOT EXISTS editions(id TEXT PRIMARY KEY, program_id TEXT NOT NULL REFERENCES programs(id), day TEXT NOT NULL, label TEXT NOT NULL, revision INTEGER NOT NULL, payload TEXT NOT NULL, UNIQUE(program_id,day,label));
        CREATE TABLE IF NOT EXISTS history(id INTEGER PRIMARY KEY AUTOINCREMENT, edition_id TEXT NOT NULL REFERENCES editions(id), revision INTEGER NOT NULL, user_id TEXT NOT NULL, user_name TEXT NOT NULL, action TEXT NOT NULL, stamp REAL NOT NULL, payload TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS desktop_jobs(token TEXT PRIMARY KEY, user_id TEXT NOT NULL, expires REAL NOT NULL, payload TEXT NOT NULL, claimed INTEGER NOT NULL DEFAULT 0, result TEXT);
        CREATE TABLE IF NOT EXISTS templates(id TEXT PRIMARY KEY, program_id TEXT NOT NULL REFERENCES programs(id), name TEXT NOT NULL, payload TEXT NOT NULL, is_default INTEGER NOT NULL DEFAULT 0, UNIQUE(program_id,name));
        CREATE TABLE IF NOT EXISTS sheets(program_id TEXT PRIMARY KEY REFERENCES programs(id), url TEXT NOT NULL, token TEXT NOT NULL, tab TEXT NOT NULL, auto INTEGER NOT NULL DEFAULT 0, edition_id TEXT, generation INTEGER NOT NULL DEFAULT 0, sent_key TEXT NOT NULL DEFAULT '', state TEXT NOT NULL DEFAULT 'Não enviado', last_time REAL, retry_at REAL NOT NULL DEFAULT 0);
        CREATE TABLE IF NOT EXISTS story_carryovers(source_edition TEXT NOT NULL, source_story TEXT NOT NULL, target_edition TEXT NOT NULL, target_story TEXT NOT NULL, PRIMARY KEY(source_edition,source_story));
        CREATE TABLE IF NOT EXISTS login_attempts(ip TEXT PRIMARY KEY, attempts INTEGER NOT NULL, until REAL NOT NULL);
        ''')
        utc_feed.initialize(c)

def uid(): return secrets.token_hex(12)
def new_edition_payload(c,program_id,template_id=None,fallback=None):
    if template_id is None:
        template=c.execute('SELECT * FROM templates WHERE program_id=? AND is_default=1',(program_id,)).fetchone()
    else:
        template=c.execute('SELECT * FROM templates WHERE id=? AND program_id=?',(template_id,program_id)).fetchone() if template_id else None
        require(not template_id or template,400,'Modelo não pertence a este programa.')
    payload=json.loads(template['payload']) if template else {'stories':[],'onair':None,'start':(fallback or {}).get('start','12:00'),'target':(fallback or {}).get('target',3600)}
    for story in payload['stories']:
        story['id']=uid();story['status']='em_producao';story['approved']=False
    workflow.normalize(payload)
    payload['live']=workflow.empty_live()
    for story in payload['stories']:
        story['content_revision']=1;story['editor_seen_revision']=1
        story['editing_state']='pronto' if story.get('media') else 'aguardando'
        for key in ['editing_by','editing_started_at','content_updated_by','content_updated_at']:story.pop(key,None)
    return payload

def carry_story_to_next_day(c,row,story,user):
    # Both editions and the deduplication record commit in the same transaction.
    from datetime import date,timedelta
    source_day=date.fromisoformat(row['day'])
    require(source_day<date.max,400,'Não há uma data seguinte válida.')
    day=(source_day+timedelta(days=1)).isoformat()
    previous=c.execute('SELECT target_edition,target_story FROM story_carryovers WHERE source_edition=? AND source_story=?',(row['id'],story['id'])).fetchone()
    if previous:return dict(previous)
    target=c.execute('SELECT * FROM editions WHERE program_id=? AND day=? AND label=?',(row['program_id'],day,row['label'])).fetchone()
    if not target:
        target_id=uid();data=new_edition_payload(c,row['program_id'],fallback=json.loads(row['payload']))
        c.execute('INSERT INTO editions VALUES(?,?,?,?,?,?)',(target_id,row['program_id'],day,row['label'],0,json.dumps(data,ensure_ascii=False)))
        target=c.execute('SELECT * FROM editions WHERE id=?',(target_id,)).fetchone()
    data=payload_normalize(json.loads(target['payload']))
    copied=json.loads(json.dumps(story));copied.update(id=uid(),status='em_producao',approved=False,updated_by=user['name'],updated_at=time.time())
    source=payload_normalize(json.loads(row['payload']))
    block=next(b for b in source['blocks'] if b['id']==story['block_id'])
    destination=next((b for b in data['blocks'] if b['name']==block['name']),None)
    if not destination:
        destination={'id':uid(),'name':block['name']};data['blocks'].append(destination)
    copied['block_id']=destination['id']
    data['stories'].append(copied)
    workflow.group_stories(data)
    c.execute('INSERT INTO history(edition_id,revision,user_id,user_name,action,stamp,payload) VALUES(?,?,?,?,?,?,?)',(target['id'],target['revision'],user['id'],user['name'],'proximo_dia',time.time(),target['payload']))
    c.execute('UPDATE editions SET revision=revision+1,payload=? WHERE id=?',(json.dumps(data,ensure_ascii=False),target['id']))
    c.execute('INSERT INTO story_carryovers VALUES(?,?,?,?)',(row['id'],story['id'],target['id'],copied['id']))
    return {'target_edition':target['id'],'target_story':copied['id']}

def password_hash(password, salt): return hashlib.pbkdf2_hmac('sha256', password.encode(), bytes.fromhex(salt), 310000).hex()
def require(condition, status, message):
    if not condition: raise Problem(status, message)
def clean(value, maximum=20000):
    require(isinstance(value, str), 400, 'Texto inválido.')
    require(len(value) <= maximum, 400, 'Texto maior que o limite permitido.')
    return value
def user_create(c, b):
    name, login, password = clean(b.get('name',''),100).strip(), clean(b.get('login',''),80).strip().lower(), clean(b.get('password',''),256)
    require(name and login and len(password)>=8,400,'Preencha nome, login e senha com pelo menos 8 caracteres.')
    role = b.get('role','reporter')
    require(role in ROLES,400,'Perfil inválido.')
    salt = secrets.token_hex(16)
    c.execute('INSERT INTO users VALUES(?,?,?,?,?,?)',(uid(),name,login,salt,password_hash(password,salt),role))

def media_clean(media, legacy_type='VT'):
    import ntpath
    require(isinstance(media,list) and len(media)<=100,400,'Lista de vídeos inválida.')
    result=[]
    for item in media:
        if isinstance(item,str):
            if not item.strip(): continue
            item={'title':ntpath.basename(item),'path':item,'type':legacy_type if legacy_type in TYPES else 'OUTRO'}
        require(isinstance(item,dict),400,'Vídeo inválido.')
        title=clean(item.get('title',''),200).strip()
        path=clean(item.get('path',''),2000).strip()
        kind=item.get('type','VT')
        require(title and path,400,'Cada vídeo precisa de título e caminho.')
        require(kind in TYPES,400,'Sinalização de vídeo inválida.')
        result.append({'title':title,'path':path,'type':kind})
    return result

def payload_normalize(payload):
    for story in payload['stories']:
        story['media']=media_clean(story.get('media',[]),story.get('type','VT'))
        story.pop('type',None)
        story.setdefault('status','no_ar' if payload.get('onair')==story['id'] else 'em_producao')
        story.setdefault('fixed',False)
        story.setdefault('material_folder','')
        story.setdefault('script','')
    return workflow.normalize(payload)

def story_clean(b, old, user):
    out = dict(old)
    for k, limit in [('title',200),('tp',40000),('gc_title',200),('gc_secondary',500),('gc_main',500),('notes',5000),('reporter',100),('material_folder',2000),('script',40000)]:
        if k in b: out[k] = clean(b[k],limit)
    require(out.get('title','').strip(),400,'A pauta precisa de uma retranca.')
    duration = b.get('duration',out.get('duration',0))
    require(type(duration) is int and 0<=duration<=86400,400,'Duração inválida. Informe segundos.')
    out['duration'] = duration
    media = b.get('media',out.get('media',[]))
    out['media'] = media_clean(media,old.get('type','VT'))
    require(user['role'] in VIDEO_EDITORS or out['media']==old.get('media',[]),403,'Somente o editor cadastra ou altera o vídeo final.')
    out.pop('type',None)
    if user['role'] in LEAD and 'fixed' in b: out['fixed']=bool(b['fixed'])
    out.setdefault('fixed',False)
    out.setdefault('status','em_producao')
    for key in ['requires_video','requires_tp']:
        if key in b:
            require(type(b[key]) is bool,400,'Exigência de conteúdo inválida.')
            out[key]=b[key]
    out.setdefault('editing_state','pronto' if old.get('media') else 'aguardando')
    out.setdefault('content_revision',1)
    out.setdefault('editor_seen_revision',out['content_revision'])
    workflow.content_updated(old,out,user,time.time())
    if out['media']!=old.get('media',[]):workflow.video_updated(out,user,time.time())
    out['updated_by'], out['updated_at'] = user['name'], time.time()
    if user['role'] in LEAD:
        out['approved'] = bool(b.get('approved',out.get('approved',False)))
    else:
        out['approved'] = False
    return out

class Handler(BaseHTTPRequestHandler):
    server_version = 'SanttosRedacao/0.1'
    def log_message(self, fmt, *args):
        if urlparse(self.path).path == '/api/utc/feed': return
        if args and str(args[1] if len(args)>1 else '') not in ['200','304']: super().log_message(fmt,*args)
    def reply(self, status, data, mime='application/json; charset=utf-8', extra=None):
        raw = data if isinstance(data,bytes) else json.dumps(data,ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header('Content-Type',mime)
        self.send_header('Content-Length',str(len(raw)))
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('X-Frame-Options','DENY')
        self.send_header('Content-Security-Policy',"default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'")
        for k,v in (extra or {}).items(): self.send_header(k,v)
        self.end_headers()
        self.wfile.write(raw)
    def body(self):
        size = int(self.headers.get('Content-Length','0'))
        require(0<size<=2000000,400,'Requisição vazia ou grande demais.')
        b = json.loads(self.rfile.read(size))
        require(isinstance(b,dict),400,'Requisição inválida.')
        return b
    def current_user(self,c):
        jar=cookies.SimpleCookie()
        try: jar.load(self.headers.get('Cookie',''))
        except cookies.CookieError: pass
        token=jar.get('santtos_session')
        user=c.execute('SELECT u.* FROM users u JOIN sessions s ON s.user_id=u.id WHERE s.token=? AND s.expires>?',(token.value if token else '',time.time())).fetchone()
        require(user is not None,401,'Entre novamente para continuar.')
        return dict(user)
    def do_GET(self): self.handle_request(False)
    def do_POST(self): self.handle_request(True)
    def handle_request(self, mutate):
        try:
            path=urlparse(self.path).path
            if path=='/api/events' and not mutate: return self.events()
            if not path.startswith('/api/'):
                require(not mutate,405,'Método inválido.')
                if path in ['/sheets-help','/sheets-script']:
                    name='GOOGLE-SHEETS.txt' if path=='/sheets-help' else 'SanttosSheets.gs'
                    return self.reply(200,(ROOT/'integracoes'/name).read_bytes(),'text/plain; charset=utf-8')
                name={'/':'index.html','/tp':'tp.html','/app.js':'app.js','/tp.js':'tp.js','/style.css':'style.css','/workflow.js':'workflow.js'}.get(path)
                require(name is not None,404,'Página não encontrada.')
                mime='text/html; charset=utf-8' if name.endswith('html') else ('text/css; charset=utf-8' if name.endswith('css') else 'text/javascript; charset=utf-8')
                return self.reply(200,(ROOT/'static'/name).read_bytes(),mime)
            if mutate:
                require(self.headers.get('X-Santtos-Request')=='1',403,'Origem da requisição inválida.')
                origin=self.headers.get('Origin')
                require(not origin or urlparse(origin).netloc==self.headers.get('Host'),403,'Origem da requisição inválida.')
            with connection() as c:
                if mutate: c.execute('BEGIN IMMEDIATE')
                result, extra = self.api(c,path,mutate)
            self.reply(200,result,extra=extra)
        except Problem as e: self.reply(e.status,{'error':e.message})
        except sqlite3.IntegrityError: self.reply(409,{'error':'Já existe um registro com esses dados.'})
        except workflow.WorkflowError as e: self.reply(400,{'error':str(e)})
        except (ValueError,KeyError,TypeError): self.reply(400,{'error':'Dados inválidos ou incompletos.'})
        except Exception:
            import traceback
            traceback.print_exc()
            self.reply(500,{'error':'Falha no servidor. A alteração não foi confirmada.'})
    def events(self):
        from contextlib import closing
        ident=parse_qs(urlparse(self.path).query).get('id',[''])[0]
        with closing(connection()) as c:
            self.current_user(c)
            require(c.execute('SELECT id FROM editions WHERE id=?',(ident,)).fetchone(),404,'Edição não encontrada.')
        self.send_response(200)
        self.send_header('Content-Type','text/event-stream')
        self.send_header('Cache-Control','no-cache, no-store')
        self.send_header('X-Accel-Buffering','no')
        self.send_header('Connection','close')
        self.end_headers()
        self.connection.settimeout(10)
        previous=None
        deadline=time.monotonic()+120
        try:
            while time.monotonic()<deadline:
                with closing(connection()) as c:
                    self.current_user(c)
                    row=c.execute('SELECT e.revision,p.approval FROM editions e JOIN programs p ON p.id=e.program_id WHERE e.id=?',(ident,)).fetchone()
                if row is None: break
                signature=(row['revision'],row['approval'])
                if signature!=previous:
                    data=json.dumps({'revision':row['revision'],'approval':row['approval']})
                    self.wfile.write(('event: edition\ndata: '+data+'\n\n').encode())
                    self.wfile.flush()
                    previous=signature
                time.sleep(0.25)
        except (BrokenPipeError,ConnectionResetError,TimeoutError,Problem): pass
        finally: self.close_connection=True

    def api(self,c,path,mutate):
        b=self.body() if mutate else {}
        q=parse_qs(urlparse(self.path).query)
        if path=='/api/status' and not mutate:
            return {'setup':c.execute('SELECT count(*) FROM users').fetchone()[0]==0},None
        if path=='/api/setup' and mutate:
            require(self.client_address[0] in ['127.0.0.1','::1'],403,'Crie o administrador no próprio servidor.')
            require(c.execute('SELECT count(*) FROM users').fetchone()[0]==0,409,'Administrador já cadastrado.')
            b['role']='admin'; user_create(c,b)
            for name in ['Jornal da Manhã','Ronda Popular','Raio X','Bom Dia Gurizada','Xeque-Mate']:
                c.execute('INSERT INTO programs VALUES(?,?,0)',(uid(),name))
            return {'ok':True},None
        if path=='/api/login' and mutate:
            ip=self.client_address[0]; now=time.time()
            attempt=c.execute('SELECT * FROM login_attempts WHERE ip=?',(ip,)).fetchone()
            require(not attempt or attempt['until']<=now or attempt['attempts']<10,429,'Muitas tentativas. Aguarde 5 minutos.')
            u=c.execute('SELECT * FROM users WHERE login=?',(str(b.get('login','')).strip().lower(),)).fetchone()
            if not u or not hmac.compare_digest(u['password'],password_hash(clean(b.get('password',''),256),u['salt'])):
                count=attempt['attempts']+1 if attempt and attempt['until']>now else 1
                c.execute('INSERT OR REPLACE INTO login_attempts VALUES(?,?,?)',(ip,count,now+300))
                c.commit()
                raise Problem(401,'Login ou senha incorretos.')
            c.execute('DELETE FROM login_attempts WHERE ip=?',(ip,))
            token=secrets.token_hex(32)
            c.execute('DELETE FROM sessions WHERE expires<?',(now,))
            c.execute('INSERT INTO sessions VALUES(?,?,?)',(token,u['id'],now+43200))
            return {'ok':True},{'Set-Cookie':f'santtos_session={token}; HttpOnly; SameSite=Strict; Path=/; Max-Age=43200'}
        if path in ['/api/desktop/claim','/api/desktop/finish'] and mutate:
            token=clean(b.get('ticket',''),100)
            job=c.execute('SELECT * FROM desktop_jobs WHERE token=? AND expires>?',(token,time.time())).fetchone()
            require(job,404,'Solicitação expirada ou inexistente.')
            if path.endswith('/claim'):
                require(not job['claimed'],409,'Solicitação já aberta.')
                c.execute('UPDATE desktop_jobs SET claimed=1 WHERE token=?',(token,))
                return json.loads(job['payload']),None
            require(job['claimed'] and job['result'] is None,409,'Solicitação não aberta ou já concluída.')
            result={'status':b.get('status','error')}
            require(result['status'] in ['ok','cancelled','error'],400,'Resultado inválido.')
            if result['status']=='ok' and json.loads(job['payload'])['mode'] in ['pick','pick_folder']:
                result['path']=clean(b.get('path',''),2000)
                import ntpath
                result['title']=ntpath.basename(result['path'])
                require(result['path'],400,'Caminho vazio.')
            if result['status']=='ok' and json.loads(job['payload'])['mode']=='screens':
                screens=b.get('screens');require(isinstance(screens,list) and 0<len(screens)<=32,400,'Lista de monitores inválida.')
                result['screens']=[]
                for item in screens:
                    require(isinstance(item,dict),400,'Monitor inválido.')
                    out={k:clean(item.get(k,''),100) for k in ['id','label']}
                    for key in ['left','top','width','height']:
                        value=item.get(key);require(type(value) is int and -100000<=value<=100000,400,'Dimensões inválidas.')
                        require(key not in ['width','height'] or value>0,400,'Dimensões inválidas.')
                        out[key]=value
                    result['screens'].append(out)
            if result['status']=='error': result['message']=clean(b.get('message','Falha no componente local.'),500)
            c.execute('UPDATE desktop_jobs SET result=? WHERE token=?',(json.dumps(result),token))
            return {'ok':True},None
        if path=='/api/utc/feed':
            require(not mutate,405,'Método inválido.')
            result=utc_feed.feed(c,q.get('token',[''])[0])
            require(result is not None,404,'Fonte UTC indisponível.')
            return result,None
        user=self.current_user(c)
        require(user['role']!='dtv' or path in ['/api/state','/api/edition','/api/logout','/api/desktop/start','/api/desktop/result'],403,'DTV acessa somente os vídeos prontos e o TP.')
        require(not mutate or user['role']!='editor' or path in ['/api/logout','/api/desktop/start','/api/edition'],403,'O editor consulta o material e envia somente os vídeos finais.')
        require(not mutate or user['role']!='dtv' or path=='/api/logout' or (path=='/api/desktop/start' and b.get('mode') in ['reveal','screens','project']) or (path=='/api/edition' and b.get('action') in ['tp_onair','tp_finish']),403,'O perfil DTV tem acesso de consulta.')
        if path=='/api/utc/config':
            require(user['role'] in ['admin','diretor','produtor'],403,'Somente direção, administração e produção configuram o UTC.')
            ident=b.get('edition_id') if mutate else q.get('edition_id',[''])[0]
            require(c.execute('SELECT id FROM editions WHERE id=?',(ident,)).fetchone(),404,'Edição não encontrada.')
            if mutate:
                operation=b.get('operation')
                require(operation in ['enable','rotate','disable'],400,'Operação UTC inválida.')
                utc_feed.configure(c,ident,operation)
            return utc_feed.configuration(c,ident),None
        if path=='/api/logout' and mutate:
            jar=cookies.SimpleCookie(self.headers.get('Cookie',''))
            c.execute('DELETE FROM sessions WHERE token=?',(jar['santtos_session'].value,))
            return {'ok':True},{'Set-Cookie':'santtos_session=; Max-Age=0; Path=/; HttpOnly; SameSite=Strict'}
        if path=='/api/desktop/start' and mutate:
            mode=b.get('mode');require(mode in ['pick','pick_folder','reveal','screens','project'],400,'Operação inválida.')
            payload={'mode':mode}
            if mode=='pick' and b.get('edition_id') and b.get('story_id'):
                row=c.execute('SELECT payload FROM editions WHERE id=?',(b['edition_id'],)).fetchone()
                require(row,404,'Edição não encontrada.')
                story=next((s for s in payload_normalize(json.loads(row['payload']))['stories'] if s['id']==b['story_id']),None)
                require(story,404,'Pauta não encontrada.')
                payload['initial_dir']=story.get('material_folder','')
            if mode=='project':
                import re
                token=clean(b.get('channel',''),32);require(re.fullmatch('[a-f0-9]{32}',token),400,'Tela de TP inválida.')
                monitor=clean(b.get('monitor',''),100);require(monitor,400,'Selecione o monitor.')
                payload.update(channel=token,monitor=monitor)
            if mode=='reveal':
                row=c.execute('SELECT payload FROM editions WHERE id=?',(b.get('edition_id'),)).fetchone()
                require(row,404,'Edição não encontrada.')
                story=next((x for x in payload_normalize(json.loads(row['payload']))['stories'] if x['id']==b.get('story_id')),None)
                require(story,404,'Pauta não encontrada.')
                index=b.get('media_index')
                require(type(index) is int and 0<=index<len(story['media']),400,'Vídeo não encontrado.')
                payload['path']=story['media'][index]['path']
            c.execute('DELETE FROM desktop_jobs WHERE expires<?',(time.time(),))
            token=secrets.token_hex(32)
            c.execute('INSERT INTO desktop_jobs(token,user_id,expires,payload) VALUES(?,?,?,?)',(token,user['id'],time.time()+300,json.dumps(payload)))
            return {'ticket':token},None
        if path=='/api/desktop/result' and not mutate:
            job=c.execute('SELECT * FROM desktop_jobs WHERE token=? AND user_id=? AND expires>?',(q.get('ticket',[''])[0],user['id'],time.time())).fetchone()
            require(job,404,'Solicitação expirada ou inexistente.')
            return json.loads(job['result']) if job['result'] else {'status':'waiting'},None
        if path=='/api/state' and not mutate:
            if user['role']=='dtv':
                return {'user':{k:user[k] for k in ['id','name','role']},'programs':[dict(r) for r in c.execute('SELECT id,name FROM programs ORDER BY name')],'editions':[dict(r) for r in c.execute('SELECT id,program_id,day,label,revision FROM editions ORDER BY day DESC,label')],'users':[],'templates':[],'types':[],'statuses':{}},None
            return {'user':{k:user[k] for k in ['id','name','role']},'programs':[dict(r) for r in c.execute('SELECT * FROM programs ORDER BY name')], 'editions':[dict(r) for r in c.execute('SELECT id,program_id,day,label,revision FROM editions ORDER BY day DESC,label')], 'users':[dict(r) for r in c.execute('SELECT id,name,role,login FROM users ORDER BY name')], 'types':TYPES,'statuses':STATUSES,'templates':[dict(r) for r in c.execute('SELECT id,program_id,name,is_default FROM templates ORDER BY name')]},None
        if path=='/api/users' and mutate:
            require(user['role']=='admin',403,'Somente o administrador cria usuários.')
            if b.get('action')=='password':
                password=clean(b.get('password',''),256)
                require(len(password)>=8,400,'A senha precisa ter pelo menos 8 caracteres.')
                salt=secrets.token_hex(16)
                require(c.execute('SELECT id FROM users WHERE id=?',(b['id'],)).fetchone(),404,'Usuário não encontrado.')
                c.execute('UPDATE users SET password=?,salt=? WHERE id=?',(password_hash(password,salt),salt,b['id']))
                c.execute('DELETE FROM sessions WHERE user_id=?',(b['id'],))
            else: user_create(c,b)
            return {'ok':True},None
        if path=='/api/programs' and mutate:
            require(user['role'] in LEAD,403,'Perfil sem permissão.')
            name=clean(b.get('name',''),100).strip(); require(name,400,'Informe o nome do programa.')
            ident=b.get('id') or uid()
            c.execute('INSERT INTO programs VALUES(?,?,?) ON CONFLICT(id) DO UPDATE SET name=excluded.name, approval=excluded.approval',(ident,name,int(bool(b.get('approval',False)))))
            return {'id':ident},None
        if path=='/api/sheets':
            require(user['role'] in LEAD,403,'Somente produção, edição e direção configuram GCs.')
            pid=b.get('program_id') if mutate else q.get('program_id',[''])[0]
            require(c.execute('SELECT id FROM programs WHERE id=?',(pid,)).fetchone(),404,'Programa não encontrado.')
            cfg=c.execute('SELECT * FROM sheets WHERE program_id=?',(pid,)).fetchone()
            if not mutate:
                return ({k:cfg[k] for k in ['url','tab','auto','edition_id','state','last_time']}|{'has_token':bool(cfg['token'])}) if cfg else {},None
            if b.get('action')=='publish':
                require(cfg,400,'Configure a integração primeiro.')
                row=c.execute('SELECT id FROM editions WHERE id=? AND program_id=?',(b.get('edition_id'),pid)).fetchone()
                require(row,400,'Escolha uma edição deste programa.')
                c.execute("UPDATE sheets SET edition_id=?,generation=generation+1,state='Pendente',retry_at=0 WHERE program_id=?",(row['id'],pid))
                return {'ok':True},None
            from sheets_sync import valid_url
            url=clean(b.get('url',''),1000).strip();require(valid_url(url),400,'Use a URL /exec do aplicativo da Web no Google Apps Script.')
            token=clean(b.get('token',''),256).strip() or (cfg['token'] if cfg else '')
            require(len(token)>=24,400,'A chave deve ter pelo menos 24 caracteres.')
            tab=clean(b.get('tab',''),100).strip();require(tab,400,'Informe a aba de destino.')
            require(not c.execute('SELECT program_id FROM sheets WHERE url=? AND tab=? AND program_id<>?',(url,tab,pid)).fetchone(),409,'Esta aba já está configurada para outro programa.')
            c.execute("INSERT INTO sheets(program_id,url,token,tab,auto) VALUES(?,?,?,?,?) ON CONFLICT(program_id) DO UPDATE SET url=excluded.url,token=excluded.token,tab=excluded.tab,auto=excluded.auto,generation=sheets.generation+1,state='Não enviado',edition_id=NULL,retry_at=0",(pid,url,token,tab,int(bool(b.get('auto',False)))))
            return {'ok':True},None
        if path=='/api/templates' and mutate:
            require(user['role'] in LEAD,403,'Somente produção, edição e direção gerenciam modelos.')
            if b.get('action')=='delete':
                c.execute('DELETE FROM templates WHERE id=?',(b.get('id'),));return {'ok':True},None
            row=c.execute('SELECT * FROM editions WHERE id=?',(b.get('edition_id'),)).fetchone()
            require(row,404,'Escolha uma edição para criar o modelo.')
            data=payload_normalize(json.loads(row['payload']))
            stories=[]
            for story in data['stories']:
                if b.get('fixed_only',True) and not story['fixed']: continue
                item=dict(story);item['status']='em_producao';item['approved']=False
                for key in ['id','updated_at','updated_by','requested_by','requested_at','deadline']:item.pop(key,None)
                if not b.get('include_media',False):item['media']=[]
                stories.append(item)
            require(stories,400,'Nenhuma pauta selecionada. Marque pautas fixas ou inclua todas no modelo.')
            name=clean(b.get('name',''),100).strip();require(name,400,'Informe o nome do modelo.')
            default=int(bool(b.get('is_default',True)))
            if default:c.execute('UPDATE templates SET is_default=0 WHERE program_id=?',(row['program_id'],))
            previous=c.execute('SELECT id FROM templates WHERE program_id=? AND name=?',(row['program_id'],name)).fetchone()
            tid=previous['id'] if previous else uid()
            data={'stories':stories,'start':data['start'],'target':data['target'],'onair':None,'blocks':data['blocks']}
            c.execute('INSERT INTO templates VALUES(?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET payload=excluded.payload,is_default=excluded.is_default',(tid,row['program_id'],name,json.dumps(data),default))
            return {'id':tid},None
        if path=='/api/editions' and mutate:
            require(user['role'] in LEAD,403,'Perfil sem permissão.')
            from datetime import date
            day=date.fromisoformat(b['day']).isoformat()
            label=clean(b.get('label','Principal'),80).strip(); require(label,400,'Informe o nome da edição.')
            ident=uid(); payload=new_edition_payload(c,b['program_id'],b.get('template_id'))
            c.execute('INSERT INTO editions VALUES(?,?,?,?,?,?)' ,(ident,b['program_id'],day,label,0,json.dumps(payload)))
            return {'id':ident},None
        if path in ['/api/edition','/api/history']:
            ident=b.get('id') if mutate else q.get('id',[''])[0]
            row=c.execute('SELECT e.*,p.approval FROM editions e JOIN programs p ON p.id=e.program_id WHERE e.id=?',(ident,)).fetchone()
            require(row,404,'Edição não encontrada.')
            payload=payload_normalize(json.loads(row['payload']))
            if path=='/api/history' and not mutate:
                return [dict(r) for r in c.execute('SELECT id,revision,user_name,action,stamp FROM history WHERE edition_id=? ORDER BY id DESC LIMIT 100',(ident,))],None
            if not mutate:
                if user['role']=='dtv':
                    stories=[{k:s[k] for k in ['id','title','tp','media','status','approved']} for s in payload['stories']]
                    return {**{k:row[k] for k in ['id','program_id','day','label','revision','approval']},'payload':{'stories':stories,'onair':payload['onair']},'tp_control':True},None
                return {**dict(row),'payload':payload,'workflow':workflow.summary(payload,time.time()),'tp_control':user['role'] in ['admin','diretor','produtor']},None
            require(path=='/api/edition',405,'Método inválido.')
            require(b.get('revision')==row['revision'],409,'Outra pessoa alterou esta edição. Seu texto foi mantido na tela. Recarregue a edição antes de tentar salvar novamente.')
            action=b.get('action'); stories=payload['stories']; leader=user['role'] in LEAD
            require(user['role']!='editor' or action in ['video_save','video_remove','editing_state','editing_ack'],403,'O editor não pode alterar a pauta; envie somente o vídeo final.')
            if action in ['editing_state','editing_ack']:
                require(user['role'] in VIDEO_EDITORS,403,'Somente a edição controla a etapa do vídeo.')
                story=next((s for s in stories if s['id']==b.get('story_id')),None)
                require(story,404,'Pauta não encontrada.')
                if action=='editing_state':workflow.editing_action(story,b.get('state'),user,time.time())
                else:story['editor_seen_revision']=story['content_revision']
            elif action=='block':
                require(user['role'] in ['admin','diretor'],403,'Somente direção e administração organizam os blocos.')
                workflow.block_action(payload,b,uid())
            elif action=='live_control':
                require(user['role'] in ['admin','diretor','produtor'],403,'Somente a produção controla o cronômetro.')
                workflow.live_action(payload,b.get('operation'),time.time())
            elif action in ['add','request']:
                story={'id':uid(),'owner':user['id'],'title':'Nova pauta','tp':'','gc_title':'','gc_secondary':'','gc_main':'','notes':'','reporter':user['name'],'media':[],'duration':0,'approved':False}
                story=story_clean(b.get('story',{}),story,user)
                if action=='request':
                    require(leader,403,'Somente produção, edição e direção solicitam pautas.')
                    assignee=c.execute('SELECT id,name,role FROM users WHERE id=?',(b.get('assignee'),)).fetchone()
                    require(assignee and assignee['role']!='dtv',400,'Escolha um responsável que possa editar.')
                    story.update(owner=assignee['id'],reporter=assignee['name'],requested_by=user['name'],requested_at=time.time(),deadline=clean(b.get('deadline',''),100))
                stories.append(story)
            elif action in ['edit','remove','video_save','video_remove']:
                story=next((s for s in stories if s['id']==b.get('story_id')),None)
                require(story,404,'Pauta não encontrada.')
                require(leader or story['owner']==user['id'],403,'Você só pode editar suas próprias pautas.')
                if action=='remove':
                    require(leader,403,'Somente produção, editor ou direção removem pautas.')
                    require(payload['onair']!=story['id'],409,'Tire a pauta do ar antes de removê-la.')
                    stories.remove(story)
                elif action in ['video_save','video_remove']:
                    require(user['role'] in VIDEO_EDITORS,403,'Somente o editor cadastra ou altera o vídeo final.')
                    index=b.get('media_index')
                    require(index is None or (type(index) is int and 0<=index<len(story['media'])),400,'Vídeo não encontrado. Recarregue a pauta.')
                    if action=='video_save':
                        video=media_clean([b.get('video')])[0]
                        if index is None:
                            require(len(story['media'])<100,400,'Limite de 100 vídeos por pauta.')
                            index=len(story['media'])
                            story['media'].append(video)
                        else: story['media'][index]=video
                    else:
                        require(index is not None,400,'Informe o vídeo.')
                        story['media'].pop(index)
                    story['updated_by'],story['updated_at']=user['name'],time.time()
                    workflow.video_updated(story,user,time.time())
                else: stories[stories.index(story)]=story_clean(b.get('story',{}),story,user)
            elif action=='status':
                story=next((x for x in stories if x['id']==b.get('story_id')),None)
                require(story,404,'Pauta não encontrada.')
                status=b.get('status');require(status in STATUSES,400,'Situação inválida.')
                require(leader or (story['owner']==user['id'] and status in ['em_producao','falta_video','pronta','proximo_dia'] and story['status'] not in ['no_ar','exibida','derrubada']),403,'Seu perfil não pode realizar esta mudança.')
                if status=='proximo_dia':carry_story_to_next_day(c,row,story,user)
                if status=='no_ar':
                    require(story['status'] not in ['derrubada','proximo_dia'],409,'Retorne a pauta à produção antes de colocá-la no ar.')
                    require(not row['approval'] or story['approved'],409,'Esta pauta precisa de aprovação.')
                    for item in stories:
                        if item['id']==payload['onair'] and item['id']!=story['id']:item['status']='exibida'
                    payload['onair']=story['id']
                elif payload['onair']==story['id']:payload['onair']=None
                story['status']=status;story['updated_by']=user['name'];story['updated_at']=time.time()
            elif action=='reorder':
                require(user['role'] in ['admin','diretor','editor'],403,'Somente editor e diretor alteram a ordem.')
                order=b.get('order',[])
                require(isinstance(order,list) and len(order)==len(stories) and set(order)=={s['id'] for s in stories},400,'Ordem incompleta ou duplicada.')
                mapping={s['id']:s for s in stories}; payload['stories']=[mapping[i] for i in order]
            elif action in ['onair','tp_onair','tp_finish']:
                require(leader or (action in ['tp_onair','tp_finish'] and user['role']=='dtv'),403,'Perfil sem permissão.')
                current=next((s for s in stories if s['id']==b.get('story_id')),None)
                require(b.get('story_id') is None or current,400,'Pauta não encontrada.')
                require(not current or not row['approval'] or current['approved'],409,'Esta pauta precisa de aprovação.')
                require(not current or current['status'] not in ['derrubada','proximo_dia'],409,'Retorne a pauta à produção antes de colocá-la no ar.')
                if action=='tp_finish':
                    require(current,400,'Informe a pauta concluída no TP.')
                    if not payload['onair'] and current['status']=='exibida':return {'ok':True,'revision':row['revision']},None
                    require(payload['onair']==current['id'],409,'A pauta no ar mudou. Recarregue o TP.')
                    current=None
                if action=='tp_onair':
                    require(current,400,'Informe a pauta em tela no TP.')
                    if payload['onair']==current['id'] and current['status']=='no_ar':return {'ok':True,'revision':row['revision']},None
                for item in stories:
                    if item['id']==payload['onair']:item['status']='exibida'
                if current:current['status']='no_ar'
                payload['onair']=current['id'] if current else None
            elif action=='timing':
                require(leader,403,'Perfil sem permissão.')
                import re
                require(re.fullmatch(r'([01]\d|2[0-3]):[0-5]\d',b.get('start','')),400,'Horário inválido.')
                require(type(b.get('target')) is int and 0<b['target']<=86400,400,'Duração inválida.')
                payload['start'],payload['target']=b['start'],b['target']
            elif action=='restore':
                require(user['role'] in ['admin','diretor','editor'],403,'Perfil sem permissão.')
                require(not payload['onair'],409,'Encerre o estado no ar antes de restaurar.')
                old=c.execute('SELECT payload FROM history WHERE id=? AND edition_id=?',(b.get('history_id'),ident)).fetchone()
                require(old,404,'Versão não encontrada.')
                current_live=payload['live']
                payload=payload_normalize(json.loads(old['payload']));payload['onair']=None;payload['live']=current_live
                for item in payload['stories']:
                    if item['status']=='no_ar':item['status']='em_producao'
            else: raise Problem(400,'Ação inválida.')
            workflow.normalize(payload)
            workflow.group_stories(payload)
            workflow.sync_live_story(payload,payload.get('onair'),time.time())
            # The history stores the state BEFORE the named action, allowing undo.
            c.execute('INSERT INTO history(edition_id,revision,user_id,user_name,action,stamp,payload) VALUES(?,?,?,?,?,?,?)',(ident,row['revision'],user['id'],user['name'],action,time.time(),row['payload']))
            c.execute('UPDATE editions SET revision=revision+1,payload=? WHERE id=?',(json.dumps(payload,ensure_ascii=False),ident))
            return {'ok':True,'revision':row['revision']+1,**({'story_id':story['id']} if action in ['add','request'] else {}),**({'media_index':index} if action=='video_save' else {})},None
        if path=='/api/gcs' and not mutate:
            row=c.execute('SELECT e.payload,p.approval FROM editions e JOIN programs p ON p.id=e.program_id WHERE e.id=?',(q.get('id',[''])[0],)).fetchone()
            require(row,404,'Edição não encontrada.')
            rows=[['titulo','texto_secundario','texto_principal']]
            for s in json.loads(row['payload'])['stories']:
                if s.get('status') in ['derrubada','proximo_dia']: continue
                if row['approval'] and not s['approved']: continue
                if not any(s.get(k) for k in ['gc_title','gc_secondary','gc_main']): continue
                cells=[s.get(k,'') for k in ['gc_title','gc_secondary','gc_main']]
                # Neutralize spreadsheet formulas while retaining the visible text.
                rows.append(["'"+v if v.lstrip().startswith(('=','+','-','@')) else v for v in cells])
            return {'rows':rows},None
        raise Problem(404,'Rota não encontrada.')

def main():
    import argparse
    parser=argparse.ArgumentParser();parser.add_argument('--host',default='0.0.0.0');parser.add_argument('--port',type=int,default=8790);parser.add_argument('--open',action='store_true')
    args=parser.parse_args();initialize()
    print(f'Santtos Redação 0.2.0\nAbra http://localhost:{args.port} neste computador para criar o administrador.\nNa rede: http://IP-DESTE-PC:{args.port}\nDados: {DATA}\nCtrl+C encerra o servidor.',flush=True)
    from sheets_sync import start_worker
    start_worker(connection)
    httpd=ThreadingHTTPServer((args.host,args.port),Handler)
    if args.open:
        import threading, webbrowser
        threading.Timer(0.8,lambda:webbrowser.open(f'http://localhost:{args.port}')).start()
    httpd.serve_forever()

if __name__=='__main__': main()
