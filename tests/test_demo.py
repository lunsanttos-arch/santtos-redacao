"""Run the demo generator through real HTTP against a temporary SQLite database."""
from datetime import date
from pathlib import Path
import sys
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from preencher_testes import Client, DemoError, populate
from test_server import BASE, TMP, httpd, server


class DemoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.admin = Client(BASE)
        cls.admin.call('setup', {'name': 'Admin', 'login': 'admin', 'password': 'test-password'})
        cls.admin.call('login', {'login': 'admin', 'password': 'test-password'})
        cls.admin.call('users', {'name': 'Repórter Teste', 'login': 'reporter', 'password': 'test-password', 'role': 'reporter'})
        cls.real_program = cls.admin.call('state')['programs'][0]['id']
        cls.real_edition = cls.admin.call('editions', {'program_id': cls.real_program, 'day': '2026-10-27', 'label': 'Não alterar'})['id']
        cls.admin.call('edition', {'id': cls.real_edition, 'revision': 0, 'action': 'add', 'story': {'title': 'Pauta real preservada', 'script': 'Conteúdo original'}})

    def test_isolated_program_full_workflow_without_fake_video_or_enabled_feed(self):
        before = self.admin.call('edition?id=' + self.real_edition)
        state = self.admin.call('state')
        result = populate(self.admin, date(2026, 10, 27), material_folder=TMP.name, progress=lambda _: None)
        data = self.admin.call('edition?id=' + result['edition_id'])
        self.assertEqual(len(data['payload']['stories']), 8)
        self.assertEqual(len(data['payload']['blocks']), 3)
        self.assertEqual(data['payload']['live']['state'], 'idle')
        self.assertEqual(data['payload']['target'], 600)
        self.assertTrue(all(not story['media'] for story in data['payload']['stories']))
        self.assertTrue(any(item['editing_changed'] for item in data['workflow']['stories']))
        self.assertTrue(any('Sem roteiro' in item['warnings'] for item in data['workflow']['stories']))
        reporter = next(user for user in state['users'] if user['role'] == 'reporter')
        self.assertTrue(all(story['owner'] == reporter['id'] for story in data['payload']['stories']))
        tomorrow = next(e for e in self.admin.call('state')['editions'] if e['program_id'] == result['program_id'] and e['day'] == '2026-10-28')
        self.assertEqual(len(self.admin.call('edition?id=' + tomorrow['id'])['payload']['stories']), 1)
        after = self.admin.call('edition?id=' + self.real_edition)
        self.assertEqual(after['payload'], before['payload'])
        self.assertEqual(after['revision'], before['revision'])
        self.assertEqual(len(self.admin.call('state')['users']), len(state['users']))
        with server.connection() as connection:
            self.assertEqual(connection.execute('SELECT count(*) FROM utc_program_feeds').fetchone()[0], 0)
        today_feed=self.admin.call('utc/config', {'edition_id':result['edition_id'],'operation':'enable'})
        tomorrow_feed=self.admin.call('utc/config', {'edition_id':tomorrow['id'],'operation':'enable'})
        self.assertEqual(today_feed['row_count'],6)
        self.assertEqual(tomorrow_feed['row_count'],1)
        self.assertEqual(today_feed['path'],tomorrow_feed['path'])
        self.assertEqual(tomorrow_feed['preview'][0]['titulo'],'ESPORTE')
        self.assertIn('GC não preenchido',[item['reason'] for item in today_feed['excluded']])

    def test_optional_local_video_creates_ready_delivery_and_runs_stay_separate(self):
        video = Path(TMP.name) / 'arquivo-de-teste.mp4'
        video.write_bytes(b'test fixture, not a playable video')
        first = populate(self.admin, date(2026, 10, 27), TMP.name, str(video), progress=lambda _: None)
        second = populate(self.admin, date(2026, 10, 27), progress=lambda _: None)
        self.assertNotEqual(first['program_id'], second['program_id'])
        self.assertNotEqual(first['program_name'], second['program_name'])
        edition = self.admin.call('edition?id=' + first['edition_id'])
        ready = next(story for story in edition['payload']['stories'] if 'BIBLIOTECA' in story['title'])
        self.assertEqual(ready['media'][0]['path'], str(video))
        self.assertEqual(ready['editing_state'], 'pronto')

    def test_reporter_cannot_create_demo_and_invalid_urls_are_rejected(self):
        reporter = Client(BASE)
        reporter.call('login', {'login': 'reporter', 'password': 'test-password'})
        count = len(self.admin.call('state')['programs'])
        with self.assertRaises(DemoError):
            populate(reporter, date(2026, 10, 27), progress=lambda _: None)
        self.assertEqual(len(self.admin.call('state')['programs']), count)
        for url in ['file:///tmp/db', 'http://user:password@example.com', 'http://localhost/a', 'http://localhost?token=x']:
            with self.assertRaises(DemoError):
                Client(url)


if __name__ == '__main__':
    try:
        unittest.main(verbosity=2)
    finally:
        httpd.shutdown()
        TMP.cleanup()
