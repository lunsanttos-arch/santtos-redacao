"""Contract tests against a real HTTP server and isolated SQLite database."""
import concurrent.futures
import http.cookiejar
import importlib.util
import json
import os
from pathlib import Path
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
        for c in [self.reporter1,self.produtor]:self.assertEqual(self.write('reorder',c,order=[two,one])[0],403)
        for c in [self.editor,self.diretor]:self.assertEqual(self.write('reorder',c,order=[two,one])[0],200)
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

if __name__=='__main__':
    try: unittest.main(verbosity=2)
    finally: httpd.shutdown();TMP.cleanup()
