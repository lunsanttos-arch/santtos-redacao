"""Contract tests against a real HTTP server and isolated SQLite database."""
import concurrent.futures
import http.cookiejar
import importlib.util
import json
import os
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import tempfile
import threading
import unittest
import urllib.error
import urllib.request

TMP=tempfile.TemporaryDirectory()
os.environ['SANTTOS_DATA']=TMP.name
spec=importlib.util.spec_from_file_location('redacao',Path(__file__).resolve().parents[1]/'server.py')
server=importlib.util.module_from_spec(spec);spec.loader.exec_module(server)
server.initialize()
httpd=server.ThreadingHTTPServer(('127.0.0.1',0),server.Handler)
threading.Thread(target=httpd.serve_forever,daemon=True).start()
BASE='http://127.0.0.1:'+str(httpd.server_port)

def client(): return urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
def call(c,path,body=None,headers=True):
    req=urllib.request.Request(BASE+'/api/'+path,data=None if body is None else json.dumps(body).encode(),headers={'Content-Type':'application/json',**({'X-Santtos-Request':'1'} if headers else {})})
    try:
        with c.open(req) as r:return r.status,json.load(r)
    except urllib.error.HTTPError as e:return e.code,json.load(e)

class Contracts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.admin=client();assert call(cls.admin,'setup',{'name':'Admin Teste','login':'admin','password':'test-password'})[0]==200
        assert call(cls.admin,'login',{'login':'admin','password':'test-password'})[0]==200
        cls.program=call(cls.admin,'state')[1]['programs'][0]['id']
        for login,role in [('reporter1','reporter'),('reporter2','reporter'),('produtor','produtor'),('editor','editor'),('diretor','diretor'),('dtv','dtv')]:
            assert call(cls.admin,'users',{'name':login,'login':login,'password':'test-password','role':role})[0]==200
            c=client();call(c,'login',{'login':login,'password':'test-password'});setattr(cls,login,c)
    def setUp(self):
        self.edition=call(self.admin,'editions',{'program_id':self.program,'day':'2026-09-21','label':self._testMethodName})[1]['id']
    def read(self):return call(self.admin,'edition?id='+self.edition)[1]
    def write(self,action,c=None,**extra):return call(c or self.admin,'edition',{'id':self.edition,'revision':self.read()['revision'],'action':action,**extra})
    def add(self,c=None,**extra):
        status,_=self.write('add',c,story={'title':'Teste','tp':'Texto de teste',**extra});self.assertEqual(status,200);return self.read()['payload']['stories'][-1]['id']
    def test_01_setup_and_auth(self):
        self.assertEqual(call(client(),'state')[0],401)
        self.assertEqual(call(client(),'setup',{'name':'Other'})[0],409)
        self.assertEqual(call(client(),'login',{'login':'admin','password':'wrong'})[0],401)
    def test_02_csrf(self):self.assertEqual(call(self.admin,'programs',{'name':'Bad'},headers=False)[0],403)
    def test_03_reporter_ownership(self):
        sid=self.add(self.reporter1)
        self.assertEqual(self.write('edit',self.reporter2,story_id=sid,story={'title':'Stolen'})[0],403)
        self.assertEqual(self.write('edit',self.reporter1,story_id=sid,story={'title':'Minha pauta','approved':True})[0],200)
        self.assertFalse(self.read()['payload']['stories'][0]['approved'])
        self.assertEqual(self.write('remove',self.reporter1,story_id=sid)[0],403)
    def test_04_order_roles(self):
        one,two=self.add(),self.add()
        for c in [self.reporter1,self.produtor,self.editor]:self.assertEqual(self.write('reorder',c,order=[two,one])[0],403)
        for c in [self.diretor]:self.assertEqual(self.write('reorder',c,order=[two,one])[0],200)
        self.assertEqual([s['id'] for s in self.read()['payload']['stories']],[two,one])
    def test_05_order_validation(self):
        one,two=self.add(),self.add()
        for order in [[one],[one,one],[two,'unknown']]:self.assertEqual(self.write('reorder',order=order)[0],400)
        self.assertEqual(len(self.read()['payload']['stories']),2)
    def test_06_concurrent_writes(self):
        sid=self.add();rev=self.read()['revision']
        def edit(title):return call(self.admin,'edition',{'id':self.edition,'revision':rev,'action':'edit','story_id':sid,'story':{'title':title}})[0]
        with concurrent.futures.ThreadPoolExecutor(2) as pool:results=list(pool.map(edit,['Primeiro','Segundo']))
        self.assertEqual(sorted(results),[200,409])
    def test_07_paths_and_unicode(self):
        path=r'\\SERVIDOR\Vídeos\matéria.mp4';sid=self.add(media=[path],title='Educação & Saúde',gc_main='Informação "ao vivo"')
        s=self.read()['payload']['stories'][0];self.assertEqual(s['media'],[{'title':'matéria.mp4','path':path,'type':'VT'}]);self.assertEqual(s['gc_main'],'Informação "ao vivo"')
    def test_08_gc_columns_and_injection(self):
        self.add(gc_title='Identificação',gc_secondary='Linha 2',gc_main='Linha 3')
        self.add(gc_title='=1+1',gc_main='Conteúdo')
        rows=call(self.admin,'gcs?id='+self.edition)[1]['rows']
        self.assertEqual(rows[0],['titulo','texto_secundario','texto_principal'])
        self.assertEqual(rows[1],['Identificação','Linha 2','Linha 3']);self.assertEqual(rows[2][0],"'=1+1")
    def test_09_live_delete_protection(self):
        sid=self.add();self.assertEqual(self.write('onair',self.produtor,story_id=sid)[0],200)
        self.assertEqual(self.write('remove',story_id=sid)[0],409)
        self.write('onair',story_id=None);self.assertEqual(self.write('remove',story_id=sid)[0],200)
    def test_10_history_restore(self):
        sid=self.add(title='Original');self.write('edit',story_id=sid,story={'title':'Mudança'})
        history=call(self.admin,'history?id='+self.edition)[1];hid=history[0]['id']
        self.assertEqual(self.write('restore',history_id=hid)[0],200)
        self.assertEqual(self.read()['payload']['stories'][0]['title'],'Original')
    def test_11_editions_isolation(self):
        self.add(title='Exclusiva')
        other=call(self.admin,'editions',{'program_id':self.program,'day':'2026-09-21','label':'Outra simultânea'})[1]['id']
        self.assertEqual(call(self.admin,'edition?id='+other)[1]['payload']['stories'],[])
    def test_12_optional_approval(self):
        program=call(self.admin,'programs',{'name':'Com aprovação','approval':True})[1]['id']
        self.edition=call(self.admin,'editions',{'program_id':program,'day':'2026-09-21','label':'Principal'})[1]['id']
        sid=self.add(self.reporter1,gc_main='Pendente')
        self.assertEqual(self.write('onair',story_id=sid)[0],409)
        self.assertEqual(len(call(self.admin,'gcs?id='+self.edition)[1]['rows']),1)
        self.write('edit',story_id=sid,story={'approved':True})
        self.assertEqual(self.write('onair',story_id=sid)[0],200)
        self.assertEqual(len(call(self.admin,'gcs?id='+self.edition)[1]['rows']),2)
    def test_13_validation_rollback(self):
        before=self.read()['revision'];self.assertEqual(self.write('add',story={'title':'Bad','duration':-1})[0],400)
        self.assertEqual(self.read()['revision'],before)
        self.assertEqual(self.write('timing',start='99:00',target=3600)[0],400)
    def test_14_persistence(self):
        self.add(title='Persistente')
        server.initialize()
        self.assertEqual(self.read()['payload']['stories'][0]['title'],'Persistente')
    def test_15_admin_permissions(self):
        self.assertEqual(call(self.reporter1,'users',{'name':'x','login':'x','password':'password1','role':'admin'})[0],403)
        self.assertEqual(call(self.reporter1,'editions',{'program_id':self.program,'day':'2026-09-21','label':'Forbidden'})[0],403)
    def test_16_session_revocation(self):
        call(self.admin,'users',{'name':'Temporary','login':'temporary','password':'password1','role':'reporter'})
        c=client();call(c,'login',{'login':'temporary','password':'password1'})
        ident=call(c,'state')[1]['user']['id']
        self.assertEqual(call(self.admin,'users',{'action':'password','id':ident,'password':'password2'})[0],200)
        self.assertEqual(call(c,'state')[0],401)

    def test_17_each_video_has_title_and_type(self):
        videos=[{'title':'Matéria completa','type':'VT','path':r'C:\Videos\vt.mp4'}, {'title':'Imagens de apoio','type':'ILUSTRA','path':r'C:\Videos\apoio.mp4'}]
        sid=self.add(media=videos)
        story=self.read()['payload']['stories'][0]
        self.assertEqual(story['media'],videos)
        self.assertNotIn('type',story)
        self.write('edit',story_id=sid,story={'media':[videos[1]]})
        self.assertEqual(self.read()['payload']['stories'][0]['media'],[videos[1]])
    def test_18_invalid_video(self):
        for video in [{'title':'','path':'x','type':'VT'},{'title':'x','path':'','type':'VT'},{'title':'x','path':'x','type':'INVALID'}]:
            self.assertEqual(self.write('add',story={'title':'Pauta','media':[video]})[0],400)
    def test_19_dtv_access_and_write_denial(self):
        sid=self.add(media=[{'title':'Vídeo','type':'VV','path':r'C:\Videos\vv.mp4'}])
        code,data=call(self.dtv,'edition?id='+self.edition)
        self.assertEqual(code,200)
        self.assertEqual(data['payload']['stories'][0]['media'][0]['type'],'VV')
        for action,args in [('add',{'story':{'title':'Não'}}),('edit',{'story_id':sid,'story':{'title':'Não'}}),('remove',{'story_id':sid}),('reorder',{'order':[sid]}),('onair',{'story_id':sid})]:
            self.assertEqual(self.write(action,self.dtv,**args)[0],403)
    def test_20_legacy_media_migration(self):
        self.add()
        with server.connection() as c:
            row=c.execute('SELECT payload FROM editions WHERE id=?',(self.edition,)).fetchone()
            data=json.loads(row['payload']);data['stories'][0]['media']=[r'C:\Videos\legado.mp4'];data['stories'][0]['type']='ILUSTRA'
            c.execute('UPDATE editions SET payload=? WHERE id=?',(json.dumps(data),self.edition))
        video=self.read()['payload']['stories'][0]['media'][0]
        self.assertEqual(video,{'title':'legado.mp4','path':r'C:\Videos\legado.mp4','type':'ILUSTRA'})

    def test_21_save_video_independently(self):
        sid=self.add(tp='Texto preservado')
        video={'title':'Arquivo A','path':r'C:\Videos\a.mp4','type':'VT'}
        code,result=self.write('video_save',story_id=sid,media_index=None,video=video)
        self.assertEqual(code,200);self.assertEqual(result['media_index'],0)
        self.assertEqual(self.read()['payload']['stories'][0]['tp'],'Texto preservado')
        video['title']='Novo título';video['type']='ILUSTRA'
        self.assertEqual(self.write('video_save',story_id=sid,media_index=0,video=video)[0],200)
        self.assertEqual(self.read()['payload']['stories'][0]['media'],[video])
        self.assertEqual(self.write('video_remove',story_id=sid,media_index=0)[0],200)
        self.assertEqual(self.read()['payload']['stories'][0]['media'],[])
    def test_22_picker_roundtrip(self):
        token=call(self.admin,'desktop/start',{'mode':'pick'})[1]['ticket']
        self.assertEqual(call(self.reporter1,'desktop/result?ticket='+token)[0],404)
        self.assertEqual(call(client(),'desktop/claim',{'ticket':token})[1]['mode'],'pick')
        self.assertEqual(call(client(),'desktop/claim',{'ticket':token})[0],409)
        self.assertEqual(call(client(),'desktop/finish',{'ticket':token,'status':'ok','path':r'C:\Vídeos\arquivo.mp4'})[0],200)
        result=call(self.admin,'desktop/result?ticket='+token)[1]
        self.assertEqual(result['title'],'arquivo.mp4')
        self.assertEqual(result['status'],'ok')
        self.assertEqual(call(client(),'desktop/finish',{'ticket':token,'status':'cancelled'})[0],409)
    def test_23_dtv_can_reveal_but_not_pick_or_save(self):
        video={'title':'Vídeo DTV','path':r'C:\Videos\dtv.mp4','type':'VV'}
        sid=self.add(media=[video])
        self.assertEqual(call(self.dtv,'desktop/start',{'mode':'pick'})[0],403)
        code,r=call(self.dtv,'desktop/start',{'mode':'reveal','edition_id':self.edition,'story_id':sid,'media_index':0})
        self.assertEqual(code,200)
        self.assertEqual(call(client(),'desktop/claim',{'ticket':r['ticket']})[1]['path'],video['path'])
        self.assertEqual(self.write('video_save',self.dtv,story_id=sid,media_index=0,video=video)[0],403)
    def test_24_expired_desktop_request(self):
        token=call(self.admin,'desktop/start',{'mode':'pick'})[1]['ticket']
        with server.connection() as c:c.execute('UPDATE desktop_jobs SET expires=0 WHERE token=?',(token,))
        self.assertEqual(call(client(),'desktop/claim',{'ticket':token})[0],404)
    def test_25_video_save_rejects_stale_revision(self):
        sid=self.add();revision=self.read()['revision'];self.write('edit',story_id=sid,story={'tp':'Novo TP'})
        code,_=call(self.admin,'edition',{'id':self.edition,'revision':revision,'action':'video_save','story_id':sid,'media_index':None,'video':{'title':'X','path':'x.mp4','type':'VT'}})
        self.assertEqual(code,409)
        self.assertEqual(self.read()['payload']['stories'][0]['tp'],'Novo TP')

    def test_26_live_event_connection_survives_reorder(self):
        one,two=self.add(title='Primeira'),self.add(title='Segunda')
        request=urllib.request.Request(BASE+'/api/events?id='+self.edition)
        with self.admin.open(request,timeout=4) as stream:
            self.assertIn('text/event-stream',stream.headers['Content-Type'])
            self.assertEqual(stream.readline().decode().strip(),'event: edition')
            initial=json.loads(stream.readline().decode()[6:]);stream.readline()
            self.assertEqual(self.write('reorder',order=[two,one])[0],200)
            self.assertEqual(stream.readline().decode().strip(),'event: edition')
            updated=json.loads(stream.readline().decode()[6:])
            self.assertGreater(updated['revision'],initial['revision'])
            self.assertEqual(self.read()['payload']['stories'][0]['id'],two)
    def test_27_event_stream_requires_session(self):
        self.assertEqual(call(client(),'events?id='+self.edition)[0],401)


    def test_28_story_status_and_live_transitions(self):
        one,two=self.add(self.reporter1,gc_main='Primeiro'),self.add(gc_main='Segundo')
        self.assertEqual(self.write('status',self.reporter2,story_id=one,status='pronta')[0],403)
        self.assertEqual(self.write('status',self.reporter1,story_id=one,status='pronta')[0],200)
        self.assertEqual(self.write('status',self.reporter1,story_id=one,status='no_ar')[0],403)
        self.assertEqual(self.write('status',story_id=one,status='no_ar')[0],200)
        self.write('onair',story_id=two)
        self.assertEqual([s['status'] for s in self.read()['payload']['stories']],['exibida','no_ar'])
        self.write('status',story_id=two,status='derrubada')
        self.assertIsNone(self.read()['payload']['onair'])
        self.assertEqual(len(call(self.admin,'gcs?id='+self.edition)[1]['rows']),2)
        self.assertEqual(self.write('status',story_id=two,status='no_ar')[0],409)
        self.assertEqual(self.write('status',self.dtv,story_id=one,status='pronta')[0],403)
        self.assertEqual(self.write('status',story_id=one,status='INVALID')[0],400)

    def test_29_request_assigns_edit_permission(self):
        users=call(self.admin,'state')[1]['users'];rep=next(u for u in users if u['login']=='reporter1')
        code,result=self.write('request',self.produtor,story={'title':'Entrevista','notes':'Falar com a fonte'},assignee=rep['id'],deadline='2026-10-01T10:00')
        self.assertEqual(code,200);sid=result['story_id']
        story=self.read()['payload']['stories'][0]
        self.assertEqual(story['owner'],rep['id']);self.assertEqual(story['requested_by'],'produtor')
        self.assertEqual(self.write('edit',self.reporter1,story_id=sid,story={'tp':'Entrevista pronta'})[0],200)
        self.assertEqual(self.write('edit',self.reporter2,story_id=sid,story={'tp':'Outro'})[0],403)
        self.assertEqual(self.write('request',self.reporter1,story={'title':'Teste'},assignee=rep['id'])[0],403)
        dtv=next(u for u in users if u['role']=='dtv')
        self.assertEqual(self.write('request',story={'title':'Teste'},assignee=dtv['id'])[0],400)

    def test_30_fixed_template_is_independent_and_program_scoped(self):
        # Separate program prevents this default template affecting other tests.
        pid=call(self.admin,'programs',{'name':'Programa de modelos'})[1]['id']
        self.edition=call(self.admin,'editions',{'program_id':pid,'day':'2026-09-28','label':'Origem'})[1]['id']
        sid=self.add(fixed=True,tp='Abertura',media=[{'title':'A','path':'C:/a.mp4','type':'VT'}]);self.add(title='Variável')
        code,tpl=call(self.admin,'templates',{'edition_id':self.edition,'name':'Diário','is_default':True})
        self.assertEqual(code,200)
        next_id=call(self.admin,'editions',{'program_id':pid,'day':'2026-09-29','label':'Principal'})[1]['id']
        copy=call(self.admin,'edition?id='+next_id)[1]['payload']['stories']
        self.assertEqual(len(copy),1);self.assertNotEqual(copy[0]['id'],sid);self.assertEqual(copy[0]['media'],[])
        self.assertTrue(copy[0]['fixed']);self.assertEqual(copy[0]['status'],'em_producao');self.assertFalse(copy[0]['approved'])
        self.write('edit',story_id=sid,story={'tp':'Alterado'})
        self.assertEqual(call(self.admin,'edition?id='+next_id)[1]['payload']['stories'][0]['tp'],'Abertura')
        self.assertEqual(call(self.admin,'editions',{'program_id':self.program,'day':'2026-10-01','label':'Inválido','template_id':tpl['id']})[0],400)
        empty=call(self.admin,'editions',{'program_id':pid,'day':'2026-09-30','label':'Vazio','template_id':''})[1]['id']
        self.assertEqual(call(self.admin,'edition?id='+empty)[1]['payload']['stories'],[])
        self.assertEqual(call(self.reporter1,'templates',{'edition_id':self.edition,'name':'Sem permissão'})[0],403)
        call(self.admin,'templates',{'edition_id':self.edition,'name':'Com vídeos','include_media':True})
        templates=call(self.admin,'state')[1]['templates'];self.assertEqual(sum(t['is_default'] for t in templates if t['program_id']==pid),1)
        copied_id=call(self.admin,'editions',{'program_id':pid,'day':'2026-10-01','label':'Vídeos'})[1]['id']
        self.assertEqual(len(call(self.admin,'edition?id='+copied_id)[1]['payload']['stories'][0]['media']),1)

    def test_31_sheets_removed_without_deleting_legacy_data(self):
        with server.connection() as c:
            c.execute('CREATE TABLE IF NOT EXISTS sheets(program_id TEXT,token TEXT,auto INTEGER)')
            c.execute("INSERT INTO sheets VALUES('legacy','keep-private',1)")
        server.initialize()
        for route in ['sheets?program_id='+self.program]:
            self.assertEqual(call(self.admin,route)[0],404)
        self.assertEqual(call(self.admin,'sheets',{'program_id':self.program,'action':'publish'})[0],404)
        for route in ['/sheets-help','/sheets-script']:
            with self.assertRaises(urllib.error.HTTPError) as error:self.admin.open(BASE+route)
            self.assertEqual(error.exception.code,404)
        with server.connection() as c:
            self.assertEqual(c.execute("SELECT token FROM sheets WHERE program_id='legacy'").fetchone()[0],'keep-private')

    def test_32_monitor_protocol_and_permissions(self):
        code,result=call(self.dtv,'desktop/start',{'mode':'screens'});self.assertEqual(code,200);ticket=result['ticket']
        self.assertEqual(call(client(),'desktop/claim',{'ticket':ticket})[1]['mode'],'screens')
        screens=[{'id':'display1','label':'Principal','left':-1920,'top':0,'width':1920,'height':1080}]
        self.assertEqual(call(client(),'desktop/finish',{'ticket':ticket,'status':'ok','screens':screens})[0],200)
        self.assertEqual(call(self.dtv,'desktop/result?ticket='+ticket)[1]['screens'],screens)
        self.assertEqual(call(self.reporter1,'desktop/result?ticket='+ticket)[0],404)
        self.assertEqual(call(self.dtv,'desktop/start',{'mode':'project','channel':'x','monitor':'display1'})[0],400)
        code,result=call(self.dtv,'desktop/start',{'mode':'project','channel':'a'*32,'monitor':'display1'})
        self.assertEqual(code,200)
        self.assertEqual(call(client(),'desktop/claim',{'ticket':result['ticket']})[1]['channel'],'a'*32)

    def test_33_restore_clears_live_status(self):
        sid=self.add();self.write('onair',story_id=sid);self.write('edit',story_id=sid,story={'tp':'Changed while live'})
        history=call(self.admin,'history?id='+self.edition)[1];hid=history[0]['id']
        self.write('onair',story_id=None);self.write('restore',history_id=hid)
        self.assertIsNone(self.read()['payload']['onair']);self.assertEqual(self.read()['payload']['stories'][0]['status'],'em_producao')

    def test_34_material_folder_and_final_video_permissions(self):
        folder=r'\\SERVIDOR\Materiais\Educação'
        sid=self.add(self.reporter1,material_folder=folder)
        video={'title':'VT final','path':r'C:\Videos\final.mp4','type':'VT'}
        self.assertEqual(self.read()['payload']['stories'][0]['material_folder'],folder)
        revision=self.read()['revision']
        for actor in [self.reporter1,self.produtor]:
            self.assertEqual(self.write('video_save',actor,story_id=sid,media_index=None,video=video)[0],403)
            self.assertEqual(self.write('edit',actor,story_id=sid,story={'media':[video]})[0],403)
            self.assertEqual(self.write('add',actor,story={'title':'Tentativa','media':[video]})[0],403)
        self.assertEqual(self.read()['revision'],revision)
        self.assertEqual(self.write('video_save',self.editor,story_id=sid,media_index=None,video=video)[0],200)
        self.assertEqual(self.write('edit',self.reporter1,story_id=sid,story={'tp':'Texto atualizado','material_folder':folder+' revisada'})[0],200)
        story=self.read()['payload']['stories'][0]
        self.assertEqual(story['media'],[video])
        self.assertEqual(story['material_folder'],folder+' revisada')
        self.assertEqual(self.write('edit',self.reporter1,story_id=sid,story={'media':[]})[0],403)
        self.assertEqual(self.write('video_remove',self.reporter1,story_id=sid,media_index=0)[0],403)
        self.assertEqual(self.write('video_remove',self.editor,story_id=sid,media_index=0)[0],200)

    def test_35_script_persists_separately_from_tp(self):
        script='ABERTURA — imagens da escola\nOFF: Educação & cultura\nSONORA: professora'
        sid=self.add(self.reporter1,script=script,tp='Cabeça para o apresentador')
        story=self.read()['payload']['stories'][0]
        self.assertEqual(story['script'],script)
        self.assertEqual(story['tp'],'Cabeça para o apresentador')
        self.assertEqual(self.write('edit',self.reporter2,story_id=sid,story={'script':'Sem permissão'})[0],403)
        self.assertEqual(self.write('edit',self.produtor,story_id=sid,story={'script':script+'\nENCERRAMENTO'})[0],200)
        self.assertEqual(self.read()['payload']['stories'][0]['script'],script+'\nENCERRAMENTO')
        self.assertEqual(self.write('edit',self.reporter1,story_id=sid,story={'notes':'Observações'})[0],200)
        self.assertEqual(self.read()['payload']['stories'][0]['script'],script+'\nENCERRAMENTO')
        self.assertEqual(self.write('edit',self.reporter1,story_id=sid,story={'script':''})[0],200)
        self.assertEqual(self.read()['payload']['stories'][0]['script'],'')

    def test_36_folder_picker_ticket_and_permissions(self):
        folder=r'\\SERVIDOR\Materiais\Pauta com acentos'
        code,job=call(self.reporter1,'desktop/start',{'mode':'pick_folder'})
        self.assertEqual(code,200)
        token=job['ticket']
        self.assertEqual(call(self.dtv,'desktop/start',{'mode':'pick_folder'})[0],403)
        self.assertEqual(call(self.admin,'desktop/result?ticket='+token)[0],404)
        self.assertEqual(call(client(),'desktop/claim',{'ticket':token})[1]['mode'],'pick_folder')
        self.assertEqual(call(client(),'desktop/finish',{'ticket':token,'status':'ok','path':folder})[0],200)
        result=call(self.reporter1,'desktop/result?ticket='+token)[1]
        self.assertEqual(result['path'],folder)
        self.assertEqual(call(client(),'desktop/finish',{'ticket':token,'status':'ok','path':folder})[0],409)

    def test_37_editor_can_only_deliver_final_video(self):
        sid=self.add(self.reporter1,script='Roteiro original',material_folder=r'C:\Materiais')
        before=self.read()
        for action in ['add','request','edit','remove','status','reorder','onair','timing','restore']:
            self.assertEqual(self.write(action,self.editor,story_id=sid,story={'title':'Alterada','script':'Alterado'},status='pronta')[0],403)
        for path,body in [('programs',{'name':'Outro'}),('editions',{'program_id':self.program,'day':'2026-09-21','label':'Editor'}),('templates',{'edition_id':self.edition,'name':'Editor'}),('sheets',{'program_id':self.program})]:
            self.assertEqual(call(self.editor,path,body)[0],403)
        self.assertEqual(self.read()['revision'],before['revision'])
        video={'title':'Final','path':r'C:\Videos\final.mp4','type':'VT'}
        self.assertEqual(self.write('video_save',self.editor,story_id=sid,media_index=None,video=video)[0],200)
        after=self.read()['payload']['stories'][0]
        for key in ['title','script','material_folder','tp','owner','approved','status']:
            self.assertEqual(after[key],before['payload']['stories'][0][key])
        self.assertEqual(after['media'],[video])

    def test_38_dtv_only_receives_final_video_and_tp(self):
        self.add(script='Roteiro restrito',material_folder=r'C:\Material restrito',notes='Notas restritas',gc_main='GC restrito',tp='Texto permitido',media=[{'title':'Final','path':r'C:\final.mp4','type':'VT'}])
        data=call(self.dtv,'edition?id='+self.edition)[1]
        story=data['payload']['stories'][0]
        self.assertEqual(story['tp'],'Texto permitido')
        self.assertEqual(story['media'][0]['title'],'Final')
        self.assertEqual(set(story),{'id','title','tp','media','status','approved'})
        state=call(self.dtv,'state')[1]
        self.assertEqual(state['users'],[])
        self.assertEqual(state['templates'],[])
        for route in ['history?id='+self.edition,'gcs?id='+self.edition,'sheets?program_id='+self.program]:
            self.assertEqual(call(self.dtv,route)[0],403)

    def test_39_editor_picker_starts_in_material_folder(self):
        folder=r'\\SERVIDOR\Materiais\Pauta'
        sid=self.add(material_folder=folder)
        code,job=call(self.editor,'desktop/start',{'mode':'pick','edition_id':self.edition,'story_id':sid})
        self.assertEqual(code,200)
        payload=call(client(),'desktop/claim',{'ticket':job['ticket']})[1]
        self.assertEqual(payload['initial_dir'],folder)

    def test_40_next_day_creates_copy_and_is_repeatable(self):
        with server.connection() as c:c.execute('UPDATE editions SET day=? WHERE id=?',('2026-12-31',self.edition))
        sid=self.add(self.reporter1,title='Educação',script='Roteiro',material_folder=r'\\SERVIDOR\Materiais',tp='Texto',gc_main='GC',approved=True)
        original=self.read()['payload']['stories'][0]
        self.assertEqual(self.write('status',self.reporter1,story_id=sid,status='proximo_dia')[0],200)
        targets=[e for e in call(self.admin,'state')[1]['editions'] if e['program_id']==self.program and e['day']=='2027-01-01' and e['label']==self._testMethodName]
        self.assertEqual(len(targets),1)
        target=call(self.admin,'edition?id='+targets[0]['id'])[1]
        copied=target['payload']['stories'][0]
        self.assertNotEqual(copied['id'],sid)
        for key in ['owner','title','script','material_folder','tp','gc_main','media']:self.assertEqual(copied[key],original[key])
        self.assertEqual(copied['status'],'em_producao');self.assertFalse(copied['approved'])
        self.assertEqual(self.read()['payload']['stories'][0]['status'],'proximo_dia')
        self.assertEqual(call(self.admin,'gcs?id='+self.edition)[1]['rows'],[['titulo','texto_secundario','texto_principal']])
        self.write('status',story_id=sid,status='em_producao')
        self.write('status',story_id=sid,status='proximo_dia')
        self.assertEqual(len(call(self.admin,'edition?id='+target['id'])[1]['payload']['stories']),1)
        self.write('edit',story_id=sid,story={'tp':'Texto modificado'})
        self.assertEqual(call(self.admin,'edition?id='+target['id'])[1]['payload']['stories'][0]['tp'],'Texto')

    def test_41_next_day_reuses_edition_and_avoids_concurrent_duplicates(self):
        target_id=call(self.admin,'editions',{'program_id':self.program,'day':'2026-09-22','label':self._testMethodName})[1]['id']
        target=call(self.admin,'edition?id='+target_id)[1]
        call(self.admin,'edition',{'id':target_id,'revision':target['revision'],'action':'add','story':{'title':'Já existente'}})
        sid=self.add(self.reporter1,gc_main='Adiada')
        self.assertEqual(self.write('status',self.reporter2,story_id=sid,status='proximo_dia')[0],403)
        revision=self.read()['revision']
        def defer(_):return call(self.admin,'edition',{'id':self.edition,'revision':revision,'action':'status','story_id':sid,'status':'proximo_dia'})[0]
        with concurrent.futures.ThreadPoolExecutor(2) as pool:results=list(pool.map(defer,range(2)))
        self.assertEqual(sorted(results),[200,409])
        result=call(self.admin,'edition?id='+target_id)[1]
        self.assertEqual(len(result['payload']['stories']),2)
        self.assertEqual(result['payload']['stories'][0]['title'],'Já existente')
        self.assertEqual(len([e for e in call(self.admin,'state')[1]['editions'] if e['day']=='2026-09-22' and e['label']==self._testMethodName]),1)

    def test_42_tp_marks_onair_exhibited_and_final_completion(self):
        one,two=self.add(tp='Primeira'),self.add(tp='Segunda')
        self.assertTrue(call(self.dtv,'edition?id='+self.edition)[1]['tp_control'])
        self.assertFalse(call(self.reporter1,'edition?id='+self.edition)[1]['tp_control'])
        for actor in [self.reporter1,self.editor]:self.assertEqual(self.write('tp_onair',actor,story_id=one)[0],403)
        self.assertEqual(self.write('tp_onair',self.dtv,story_id=one)[0],200)
        revision=self.read()['revision']
        self.assertEqual(self.write('tp_onair',self.dtv,story_id=one)[0],200)
        self.assertEqual(self.read()['revision'],revision)
        self.assertEqual(self.write('tp_onair',self.dtv,story_id=two)[0],200)
        current=self.read();stories=current['payload']['stories']
        self.assertEqual([s['status'] for s in stories],['exibida','no_ar'])
        self.assertEqual(current['payload']['onair'],two)
        self.assertEqual(self.write('tp_finish',self.dtv,story_id=one)[0],409)
        self.assertEqual(self.write('tp_finish',self.dtv,story_id=two)[0],200)
        self.assertIsNone(self.read()['payload']['onair'])
        self.assertEqual([s['status'] for s in self.read()['payload']['stories']],['exibida','exibida'])
        revision=self.read()['revision'];self.write('tp_finish',self.dtv,story_id=two)
        self.assertEqual(self.read()['revision'],revision)

    def test_43_tp_respects_revision_approval_and_deferred_status(self):
        sid=self.add(self.reporter1,tp='Pendente')
        call(self.admin,'programs',{'id':self.program,'name':'Aprovação TP','approval':True})
        self.assertEqual(self.write('tp_onair',self.dtv,story_id=sid)[0],409)
        self.write('edit',story_id=sid,story={'approved':True})
        revision=self.read()['revision']
        self.write('edit',story_id=sid,story={'tp':'Texto novo'})
        self.assertEqual(call(self.dtv,'edition',{'id':self.edition,'revision':revision,'action':'tp_onair','story_id':sid})[0],409)
        self.assertEqual(self.write('tp_onair',self.dtv,story_id=sid)[0],200)
        self.write('status',story_id=sid,status='proximo_dia')
        self.assertIsNone(self.read()['payload']['onair'])
        self.assertEqual(self.write('tp_onair',self.dtv,story_id=sid)[0],409)
        call(self.admin,'programs',{'id':self.program,'name':'Sem aprovação','approval':False})

    def test_44_editing_progress_alert_ack_and_video_delivery(self):
        sid=self.add(self.reporter1,script='Roteiro original',material_folder=r'C:\Materiais')
        self.assertEqual(self.write('editing_state',self.editor,story_id=sid,state='editando')[0],200)
        for actor in [self.reporter1,self.produtor,self.dtv]:
            self.assertEqual(self.write('editing_state',actor,story_id=sid,state='pronto')[0],403)
        self.assertEqual(self.write('editing_state',self.editor,story_id=sid,state='pronto')[0],400)
        self.write('edit',self.reporter1,story_id=sid,story={'script':'Roteiro revisado'})
        edition=self.read();story=edition['payload']['stories'][0]
        self.assertTrue(edition['workflow']['stories'][0]['editing_changed'])
        self.assertEqual(story['content_updated_by'],'reporter1')
        self.assertEqual(self.write('editing_ack',self.reporter1,story_id=sid)[0],403)
        video={'title':'Final','path':r'C:\Final.mp4','type':'VT'}
        self.assertEqual(self.write('video_save',self.editor,story_id=sid,media_index=None,video=video)[0],200)
        self.assertEqual(self.read()['payload']['stories'][0]['editing_state'],'editando')
        self.assertTrue(self.read()['workflow']['stories'][0]['editing_changed'])
        self.assertEqual(self.write('editing_ack',self.editor,story_id=sid)[0],200)
        self.assertEqual(self.write('editing_state',self.editor,story_id=sid,state='pronto')[0],200)
        self.assertFalse(self.read()['workflow']['stories'][0]['editing_changed'])
        before=self.read()['payload']['stories'][0]['content_revision']
        self.write('status',story_id=sid,status='pronta')
        self.assertEqual(self.read()['payload']['stories'][0]['content_revision'],before)
        self.write('edit',self.reporter1,story_id=sid,story={'script':'Mudou novamente'})
        self.assertEqual(self.read()['payload']['stories'][0]['editing_state'],'editando')
        self.assertTrue(self.read()['workflow']['stories'][0]['editing_changed'])

    def test_45_pending_checklist_and_dtv_privacy(self):
        sid=self.add(self.reporter1,tp='')
        result=self.read()['workflow']['stories'][0]
        self.assertIn('Sem roteiro',result['warnings'])
        self.assertIn('Sem vídeo pronto',result['warnings'])
        self.write('edit',self.reporter1,story_id=sid,story={'requires_video':False,'requires_tp':False})
        self.assertEqual(self.read()['workflow']['stories'][0]['warnings'],[])
        self.assertNotIn('workflow',call(self.dtv,'edition?id='+self.edition)[1])
        self.assertNotIn('editing_state',call(self.dtv,'edition?id='+self.edition)[1]['payload']['stories'][0])

    def test_46_blocks_permissions_order_and_template_preservation(self):
        first,second=self.add(fixed=True),self.add()
        for actor in [self.reporter1,self.produtor,self.editor,self.dtv]:
            self.assertEqual(self.write('block',actor,operation='add',name='Não permitido')[0],403)
        self.assertEqual(self.write('block',operation='add',name='Bloco 2')[0],200)
        blocks=self.read()['payload']['blocks'];target=blocks[1]['id']
        self.assertEqual(self.write('block',operation='move_story',story_id=first,block_id=target)[0],200)
        self.assertEqual([s['id'] for s in self.read()['payload']['stories']],[second,first])
        self.assertEqual(self.write('block',operation='remove',block_id=target)[0],400)
        self.assertEqual(self.write('block',operation='reorder',order=[target,blocks[0]['id']])[0],200)
        self.assertEqual([s['id'] for s in self.read()['payload']['stories']],[first,second])
        code,template=call(self.admin,'templates',{'edition_id':self.edition,'name':'Com blocos','fixed_only':False,'is_default':False})
        self.assertEqual(code,200)
        _,result=call(self.admin,'editions',{'program_id':self.program,'day':'2026-09-23','label':'Blocos','template_id':template['id']})
        restored=call(self.admin,'edition?id='+result['id'])[1]['payload']
        self.assertEqual(restored['blocks'],self.read()['payload']['blocks'])
        self.assertEqual(restored['stories'][0]['block_id'],target)
        self.assertEqual(restored['live']['state'],'idle')

    def test_47_live_controls_permissions_and_persistence(self):
        sid=self.add()
        for actor in [self.reporter1,self.editor,self.dtv]:self.assertEqual(self.write('live_control',actor,operation='start')[0],403)
        self.write('onair',story_id=sid)
        self.assertEqual(self.read()['payload']['live']['state'],'idle')
        self.assertEqual(self.write('live_control',self.produtor,operation='start')[0],200)
        self.assertEqual(self.read()['payload']['live']['active_story_id'],sid)
        self.assertEqual(self.write('live_control',operation='start')[0],400)
        self.assertEqual(self.write('live_control',operation='reset')[0],400)
        self.assertEqual(self.write('live_control',operation='pause')[0],200)
        paused=self.read()['workflow']['live']['elapsed']
        self.assertEqual(self.read()['workflow']['live']['elapsed'],paused)
        self.assertEqual(self.write('live_control',operation='resume')[0],200)
        self.assertEqual(self.write('live_control',operation='finish')[0],200)
        self.assertGreaterEqual(self.read()['workflow']['live']['elapsed'],paused)
        self.assertEqual(self.write('live_control',operation='reset')[0],200)
        self.assertEqual(self.read()['workflow']['live']['elapsed'],0)

    def test_48_deferred_story_preserves_block_without_copying_live_clock(self):
        sid=self.add()
        self.write('block',operation='rename',block_id='principal',name='Abertura')
        self.write('status',story_id=sid,status='proximo_dia')
        target=next(e for e in call(self.admin,'state')[1]['editions'] if e['day']=='2026-09-22' and e['label']==self._testMethodName)
        result=call(self.admin,'edition?id='+target['id'])[1]['payload']
        copied=result['stories'][0]
        self.assertEqual(next(b['name'] for b in result['blocks'] if b['id']==copied['block_id']),'Abertura')
        self.assertEqual(result['live']['elapsed'],0)

    def test_49_restoring_content_does_not_restore_a_running_clock(self):
        self.add()
        self.write('live_control',operation='start')
        self.write('live_control',operation='pause')
        live=self.read()['payload']['live']
        history=call(self.admin,'history?id='+self.edition)[1]
        self.assertEqual(self.write('restore',history_id=history[0]['id'])[0],200)
        self.assertEqual(self.read()['payload']['live'],live)
        self.assertEqual(self.read()['payload']['live']['state'],'paused')

    def test_50_stale_editor_ack_cannot_hide_a_new_change(self):
        sid=self.add(self.reporter1,script='Original')
        self.write('editing_state',self.editor,story_id=sid,state='editando')
        self.write('edit',self.reporter1,story_id=sid,story={'script':'Primeira alteração'})
        revision=self.read()['revision']
        self.write('edit',self.reporter1,story_id=sid,story={'script':'Nova alteração durante a conferência'})
        self.assertEqual(call(self.editor,'edition',{'id':self.edition,'revision':revision,'action':'editing_ack','story_id':sid})[0],409)
        self.assertTrue(self.read()['workflow']['stories'][0]['editing_changed'])


    def test_51_utc_feed_access_and_revocation(self):
        public=client()
        self.assertEqual(call(public,'utc/config?edition_id='+self.edition)[0],401)
        for actor in [self.reporter1,self.editor,self.dtv]:
            self.assertEqual(call(actor,'utc/config?edition_id='+self.edition)[0],403)
            self.assertEqual(call(actor,'utc/config',{'edition_id':self.edition,'operation':'enable'})[0],403)
        self.assertEqual(call(self.admin,'utc/config?edition_id='+self.edition)[1]['enabled'],False)
        self.assertEqual(call(self.admin,'utc/config',{'edition_id':self.edition,'operation':'bad'})[0],400)
        self.assertEqual(call(self.admin,'utc/config',{'edition_id':'missing','operation':'enable'})[0],404)
        self.assertEqual(call(self.admin,'utc/config',{'edition_id':self.edition,'operation':'enable'},headers=False)[0],403)
        _,config=call(self.produtor,'utc/config',{'edition_id':self.edition,'operation':'enable'})
        self.assertEqual(config['json_path'],'$.rows[*]')
        self.assertEqual(config['group_by'],1)
        self.assertEqual(config['columns'],['titulo','texto_secundario','texto_principal'])
        path=config['path'].removeprefix('/api/')
        self.assertEqual(call(public,path),(200,{'rows':[]}))
        self.assertEqual(call(public,'utc/feed')[0],404)
        self.assertEqual(call(public,'utc/feed?token='+'a'*64)[0],404)
        again=call(self.admin,'utc/config',{'edition_id':self.edition,'operation':'enable'})[1]
        self.assertEqual(again['path'],config['path'])
        server.initialize()
        self.assertEqual(call(public,path)[0],200)
        rotated=call(self.diretor,'utc/config',{'edition_id':self.edition,'operation':'rotate'})[1]
        self.assertNotEqual(rotated['path'],config['path'])
        self.assertEqual(call(public,path)[0],404)
        self.assertEqual(call(public,rotated['path'].removeprefix('/api/'))[0],200)
        call(self.admin,'utc/config',{'edition_id':self.edition,'operation':'disable'})
        self.assertEqual(call(public,rotated['path'].removeprefix('/api/'))[0],404)

    def test_52_utc_feed_live_order_text_and_privacy(self):
        one=self.add(gc_title='=Título "ação"',gc_secondary='Secundário',gc_main='Principal\nLinha 2',notes='SEGREDO',script='ROTEIRO PRIVADO')
        two=self.add(gc_title='Outro',gc_main='Texto')
        self.add(gc_title='   ',gc_secondary='\n')
        _,config=call(self.admin,'utc/config',{'edition_id':self.edition,'operation':'enable'})
        path=config['path'].removeprefix('/api/')
        public=client()
        before=self.read()['revision']
        rows=call(public,path)[1]['rows']
        self.assertEqual(len(rows),2)
        self.assertEqual(rows[0],'=Título "ação"|Secundário|Principal Linha 2')
        self.assertEqual(rows[1],'Outro||Texto')
        self.assertNotIn('SEGREDO',json.dumps(rows))
        self.assertNotIn('ROTEIRO PRIVADO',json.dumps(rows))
        self.assertEqual(self.read()['revision'],before)
        order=[s['id'] for s in self.read()['payload']['stories']]
        self.write('reorder',order=[two,one,order[2]])
        self.assertEqual(call(public,path)[1]['rows'][0].split('|')[0],'Outro')
        self.write('edit',story_id=two,story={'gc_main':'Atualizado'})
        self.assertEqual(call(public,path)[1]['rows'][0].split('|')[2],'Atualizado')
        self.write('status',story_id=two,status='derrubada')
        self.assertEqual(len(call(public,path)[1]['rows']),1)
        self.write('status',story_id=one,status='proximo_dia')
        self.assertEqual(call(public,path)[1],{'rows':[]})

    def test_53_utc_feed_approval_and_edition_isolation(self):
        program=call(self.admin,'programs',{'name':'UTC aprovação','approval':True})[1]['id']
        self.edition=call(self.admin,'editions',{'program_id':program,'day':'2026-10-27','label':'UTC'})[1]['id']
        sid=self.add(gc_main='Pendente')
        _,config=call(self.admin,'utc/config',{'edition_id':self.edition,'operation':'enable'})
        path=config['path'].removeprefix('/api/')
        public=client()
        self.assertEqual(call(public,path)[1],{'rows':[]})
        self.write('edit',story_id=sid,story={'approved':True})
        self.assertEqual(call(public,path)[1]['rows'][0].split('|')[2],'Pendente')
        other=call(self.admin,'editions',{'program_id':program,'day':'2026-10-28','label':'UTC'})[1]['id']
        self.assertEqual(call(self.admin,'utc/config?edition_id='+other)[1]['edition']['id'],self.edition)
        self.assertEqual(call(public,path)[1]['rows'][0].split('|')[2],'Pendente')

    def test_54_utc_all_stories_and_two_field_list_tags(self):
        for i in range(12):self.add(gc_title=f'GC {i}',gc_secondary=f'Secundário {i}',gc_main=f'Principal {i}')
        special=self.add(gc_title='Título ~teste|ok',gc_secondary='',gc_main='Principal ~nome|valor\ncontinua')
        self.add(gc_main='Não aprovada',approved=False)
        self.add(gc_main='Sem problema de vídeo',requires_video=True)
        _,cfg=call(self.admin,'utc/config',{'edition_id':self.edition,'operation':'enable'})
        self.assertEqual(cfg['row_count'],15)
        self.assertEqual(cfg['edition']['day'],'2026-09-21')
        self.assertEqual(len(cfg['preview']),15)
        path=cfg['path'].removeprefix('/api/')
        rows=call(client(),path)[1]['rows']
        self.assertEqual(len(rows),15)
        self.assertEqual([r.split('|')[0] for r in rows[:12]],[f'GC {i}' for i in range(12)])
        self.assertTrue(all(len(r.split('|'))==3 for r in rows))
        self.assertEqual(rows[12],'Título ~~teste¦ok||Principal ~~nome¦valor continua')
        two=call(client(),cfg['two_field_path'].removeprefix('/api/'))[1]['rows']
        self.assertEqual(len(two),15)
        self.assertEqual(two[0],'Secundário 0~GC 0|Principal 0')
        # Mirror UTC 2023 EscapeAt/ConvertBack: doubled ~ is literal; single ~ is tag.
        def utc_value(value):return value.replace('~~','\0').split('~')[0].replace('\0','~')
        self.assertEqual([utc_value(v) for v in two[12].split('|')],['','Principal ~nome¦valor continua'])
        self.write('status',story_id=special,status='derrubada')
        cfg=call(self.admin,'utc/config?edition_id='+self.edition)[1]
        self.assertEqual(cfg['row_count'],14)
        self.assertEqual(cfg['excluded'][0]['reason'],'Pauta derrubada')
        self.assertEqual(call(client(),path+'&layout=bad')[0],404)

    def test_55_utc_program_url_is_fixed_across_dates(self):
        self.add(gc_title='Hoje',gc_main='GC de hoje')
        _,cfg=call(self.admin,'utc/config',{'program_id':self.program,'edition_id':self.edition,'operation':'publish'})
        path=cfg['two_field_path'].removeprefix('/api/')
        tomorrow=call(self.admin,'editions',{'program_id':self.program,'day':'2026-09-22','label':'Amanhã UTC'})[1]['id']
        call(self.admin,'edition',{'id':tomorrow,'revision':0,'action':'add','story':{'title':'Amanhã','gc_title':'Amanhã','gc_main':'GC de amanhã'}})
        # Browsing/creating another edition never changes the published source.
        self.assertEqual(call(self.admin,'utc/config?edition_id='+tomorrow)[1]['path'],cfg['path'])
        self.assertIn('GC de hoje',call(client(),path)[1]['rows'][0])
        code,next_cfg=call(self.produtor,'utc/config',{'program_id':self.program,'edition_id':tomorrow,'operation':'publish'})
        self.assertEqual(code,200)
        self.assertEqual(next_cfg['path'],cfg['path'])
        self.assertEqual(next_cfg['two_field_path'],cfg['two_field_path'])
        self.assertEqual(next_cfg['edition']['id'],tomorrow)
        self.assertEqual(call(client(),path)[1]['rows'],['~Amanhã|GC de amanhã'])
        server.initialize()
        self.assertEqual(call(self.admin,'utc/config?program_id='+self.program)[1]['path'],cfg['path'])
        call(self.admin,'utc/config',{'program_id':self.program,'operation':'disable'})
        self.assertEqual(call(client(),path)[0],404)
        enabled=call(self.admin,'utc/config',{'program_id':self.program,'operation':'enable'})[1]
        self.assertEqual(enabled['path'],cfg['path'])
        self.assertEqual(call(client(),path)[0],200)

    def test_56_utc_legacy_urls_migrate_as_program_aliases(self):
        program=call(self.admin,'programs',{'name':'Migração UTC'})[1]['id']
        ids=[]
        for day in ['2026-09-20','2026-09-21']:
            eid=call(self.admin,'editions',{'program_id':program,'day':day,'label':'Migração'})[1]['id'];ids.append(eid)
            call(self.admin,'edition',{'id':eid,'revision':0,'action':'add','story':{'title':day,'gc_main':day}})
        tokens=[server.secrets.token_hex(32),server.secrets.token_hex(32)]
        with server.connection() as c:
            for eid,token in zip(ids,tokens):c.execute('INSERT INTO utc_feeds VALUES(?,?)',(eid,token))
        server.initialize()
        config=call(self.admin,'utc/config?program_id='+program)[1]
        self.assertTrue(config['path'].endswith(tokens[-1]))
        self.assertEqual(config['edition']['id'],ids[-1])
        for token in tokens:self.assertEqual(call(client(),'utc/feed?token='+token)[1],{'rows':['||2026-09-21']})
        next_cfg=call(self.admin,'utc/config',{'program_id':program,'edition_id':ids[0],'operation':'publish'})[1]
        self.assertEqual(config['path'],next_cfg['path'])
        server.initialize()  # Repeated migration must not reset the selection.
        for token in tokens:self.assertEqual(call(client(),'utc/feed?token='+token)[1],{'rows':['||2026-09-20']})
        call(self.admin,'utc/config',{'program_id':program,'operation':'disable'})
        for token in tokens:self.assertEqual(call(client(),'utc/feed?token='+token)[0],404)
        call(self.admin,'utc/config',{'program_id':program,'operation':'enable'})
        rotated=call(self.admin,'utc/config',{'program_id':program,'operation':'rotate'})[1]
        server.initialize()
        for token in tokens:self.assertEqual(call(client(),'utc/feed?token='+token)[0],404)
        self.assertEqual(call(client(),rotated['path'].removeprefix('/api/'))[1],{'rows':['||2026-09-20']})

    def test_57_utc_program_isolation_and_no_edition(self):
        program=call(self.admin,'programs',{'name':'Programa sem edição'})[1]['id']
        cfg=call(self.admin,'utc/config?program_id='+program)[1]
        self.assertIsNone(cfg['edition']);self.assertEqual(cfg['editions'],[])
        code,cfg=call(self.admin,'utc/config',{'program_id':program,'operation':'enable'})
        self.assertEqual(code,200)
        path=cfg['path'].removeprefix('/api/')
        self.assertEqual(call(client(),path)[1],{'rows':[]})
        self.assertEqual(call(self.admin,'utc/config',{'program_id':program,'edition_id':self.edition,'operation':'publish'})[0],400)
        self.assertEqual(call(self.admin,'utc/config',{'program_id':program,'operation':'publish'})[0],400)
        for actor in [self.reporter1,self.editor,self.dtv]:
            self.assertEqual(call(actor,'utc/config',{'program_id':program,'edition_id':self.edition,'operation':'publish'})[0],403)
            self.assertEqual(call(actor,'utc/config?program_id='+program)[0],403)
        self.assertEqual(call(self.admin,'utc/config',{'program_id':'missing','operation':'enable'})[0],404)
        self.assertEqual(call(client(),path)[1],{'rows':[]})

if __name__=='__main__':
    try: unittest.main(verbosity=2)
    finally: httpd.shutdown();TMP.cleanup()
