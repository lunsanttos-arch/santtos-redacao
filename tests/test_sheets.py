"""Delivery behavior with isolated SQLite and a fake HTTP sender; no Google credentials."""
import json
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import sheets_sync as sync

class SheetsDelivery(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.path=Path(self.tmp.name)/'test.db'
        with self.connect() as c:
            c.executescript('''CREATE TABLE programs(id TEXT PRIMARY KEY,approval INTEGER);
            CREATE TABLE editions(id TEXT PRIMARY KEY,revision INTEGER,payload TEXT);
            CREATE TABLE sheets(program_id TEXT PRIMARY KEY,url TEXT,token TEXT,tab TEXT,auto INTEGER,edition_id TEXT,generation INTEGER,sent_key TEXT,state TEXT,last_time REAL,retry_at REAL);
            INSERT INTO programs VALUES('p',0);
            INSERT INTO sheets VALUES('p','https://script.google.com/macros/s/test/exec','test-key','GC',1,'e',1,'','Pendente',NULL,0);''')
            c.execute('INSERT INTO editions VALUES(?,?,?)',('e',1,json.dumps({'stories':[{'gc_main':'Primeiro'}]})))
        self.calls=[]
    def tearDown(self):self.tmp.cleanup()
    def connect(self):
        c=sqlite3.connect(self.path);c.row_factory=sqlite3.Row;return c
    def cfg(self):
        with self.connect() as c:return dict(c.execute('SELECT * FROM sheets').fetchone())
    def send(self,*args):self.calls.append(args[-1])
    def fail(self,*args):raise TimeoutError('Network failure')
    def test_failed_send_retains_unsent_state_and_retries(self):
        sync.sync_once(self.connect,self.fail)
        self.assertIn('Erro',self.cfg()['state']);self.assertEqual(self.cfg()['sent_key'],'')
        sync.sync_once(self.connect,self.send);self.assertEqual(len(self.calls),0)
        with self.connect() as c:c.execute('UPDATE sheets SET retry_at=0')
        sync.sync_once(self.connect,self.send);self.assertEqual(self.cfg()['state'],'Sincronizado');self.assertEqual(len(self.calls),1)
    def test_manual_does_not_follow_edits_until_publish(self):
        with self.connect() as c:c.execute('UPDATE sheets SET auto=0')
        sync.sync_once(self.connect,self.send)
        with self.connect() as c:c.execute('UPDATE editions SET payload=?',(json.dumps({'stories':[{'gc_main':'Novo'}]}),))
        sync.sync_once(self.connect,self.send);self.assertEqual(len(self.calls),1)
        with self.connect() as c:c.execute("UPDATE sheets SET generation=generation+1,state='Pendente'")
        sync.sync_once(self.connect,self.send);self.assertEqual(self.calls[-1][1][2],'Novo')
    def test_old_response_cannot_mark_new_publication_synced(self):
        def changing_sender(*args):
            with self.connect() as c:c.execute("UPDATE sheets SET generation=2,state='Pendente'")
        sync.sync_once(self.connect,changing_sender)
        self.assertEqual(self.cfg()['state'],'Pendente');self.assertEqual(self.cfg()['sent_key'],'')
        sync.sync_once(self.connect,self.send);self.assertEqual(self.cfg()['state'],'Sincronizado')
    def test_approval_and_formula_filter(self):
        rows=sync.rows_for({'stories':[{'gc_main':'Unapproved'},{'gc_main':'Dropped','approved':True,'status':'derrubada'},{'gc_main':' @FORMULA','approved':True}]},True)
        self.assertEqual(rows,[['titulo','texto_secundario','texto_principal'],['','',"' @FORMULA"]])
    def test_target_url_allowlist(self):
        self.assertTrue(sync.valid_url('https://script.google.com/macros/s/AB_cd-12/exec'))
        for url in ['http://script.google.com/macros/s/a/exec','https://script.google.com.evil/macros/s/a/exec','https://user:pass@script.google.com/macros/s/a/exec','https://script.google.com/macros/s/a/dev']:
            self.assertFalse(sync.valid_url(url))

    def test_next_day_story_is_not_published_today(self):
        payload={'stories':[{'status':'proximo_dia','gc_main':'Amanhã'},{'status':'pronta','gc_main':'Hoje'}]}
        self.assertEqual(sync.rows_for(payload,False),[['titulo','texto_secundario','texto_principal'],['','','Hoje']])

if __name__=='__main__':unittest.main(verbosity=2)
