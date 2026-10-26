"""Deterministic timing and workflow regressions, with no sleeps or external services."""
import copy
from pathlib import Path
import sys
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import workflow


def payload():
    return workflow.normalize({'stories': [
        {'id': 'a', 'title': 'Abertura', 'duration': 60, 'status': 'em_producao', 'media': []},
        {'id': 'b', 'title': 'Matéria', 'duration': 30, 'status': 'em_producao', 'media': []}],
        'onair': None, 'target': 90, 'start': '12:00'})


class WorkflowTests(unittest.TestCase):
    def test_legacy_content_is_preserved_and_normalization_is_repeatable(self):
        data = payload()
        before = copy.deepcopy(data)
        self.assertEqual(workflow.normalize(data), before)
        self.assertEqual(data['blocks'], [{'id': 'principal', 'name': 'Bloco 1'}])
        self.assertEqual(data['stories'][0]['block_id'], 'principal')
        self.assertEqual(data['stories'][0]['editing_state'], 'aguardando')

    def test_clock_tracks_pauses_story_switches_blocks_and_finish(self):
        data = payload()
        workflow.block_action(data, {'operation': 'add', 'name': 'Bloco 2'}, 'second')
        workflow.block_action(data, {'operation': 'move_story', 'story_id': 'b', 'block_id': 'second'}, '')
        data['onair'] = 'a'
        workflow.live_action(data, 'start', 100)
        self.assertEqual(workflow.summary(data, 110)['live']['elapsed'], 10)
        workflow.sync_live_story(data, 'b', 120)
        data['onair'] = 'b'; data['stories'][0]['status'] = 'exibida'
        workflow.live_action(data, 'pause', 130)
        self.assertEqual(workflow.summary(data, 150)['live']['elapsed'], 30)
        workflow.live_action(data, 'resume', 150)
        workflow.live_action(data, 'finish', 170)
        result = workflow.summary(data, 10000)
        self.assertEqual(result['live']['elapsed'], 50)
        self.assertEqual([b['actual'] for b in result['blocks']], [20, 30])
        self.assertEqual(result['live']['remaining'], 0)
        self.assertEqual(result['live']['forecast_delta'], -40)
        self.assertEqual(data['live']['story_elapsed'], {'a': 20, 'b': 30})

    def test_live_forecast_accounts_for_overrun_and_gaps(self):
        data = payload(); data['onair'] = 'a'
        workflow.live_action(data, 'start', 0)
        self.assertEqual(workflow.summary(data, 75)['live']['forecast_delta'], 15)
        workflow.sync_live_story(data, None, 75)
        data['stories'][0]['status'] = 'exibida'
        self.assertEqual(workflow.summary(data, 85)['live']['forecast_delta'], 25)
        with self.assertRaises(workflow.WorkflowError): workflow.live_action(data, 'reset', 90)
        workflow.live_action(data, 'pause', 90)
        workflow.live_action(data, 'reset', 95)
        self.assertEqual(workflow.summary(data, 100)['live']['elapsed'], 0)

    def test_blocks_preserve_internal_order_and_reject_nonempty_removal(self):
        data = payload()
        workflow.block_action(data, {'operation': 'add', 'name': 'Segundo'}, 'second')
        workflow.block_action(data, {'operation': 'move_story', 'story_id': 'a', 'block_id': 'second'}, '')
        self.assertEqual([s['id'] for s in data['stories']], ['b', 'a'])
        workflow.block_action(data, {'operation': 'reorder', 'order': ['second', 'principal']}, '')
        self.assertEqual([s['id'] for s in data['stories']], ['a', 'b'])
        with self.assertRaises(workflow.WorkflowError): workflow.block_action(data, {'operation': 'remove', 'block_id': 'second'}, '')
        with self.assertRaises(workflow.WorkflowError): workflow.block_action(data, {'operation': 'reorder', 'order': ['second', 'second']}, '')

    def test_warnings_respect_optional_media_and_inactive_stories(self):
        story = payload()['stories'][0]
        self.assertEqual(workflow.warnings(story), ['Sem roteiro', 'Sem pasta de materiais', 'Sem vídeo pronto', 'Sem texto de TP'])
        story.update(requires_video=False, requires_tp=False)
        self.assertEqual(workflow.warnings(story), [])
        story.update(requires_video=True, requires_tp=True, status='proximo_dia')
        self.assertEqual(workflow.warnings(story), [])

    def test_content_change_requires_ack_and_reopens_completed_video(self):
        story = payload()['stories'][0]; user = {'name': 'Editor'}
        workflow.editing_action(story, 'editando', user, 10)
        updated = {**story, 'script': 'Roteiro novo'}
        workflow.content_updated(story, updated, {'name': 'Repórter'}, 20)
        self.assertTrue(workflow.changed(updated))
        workflow.editing_action(updated, 'aguardando', user, 21)
        self.assertTrue(workflow.changed(updated))
        workflow.editing_action(updated, 'editando', user, 22)
        self.assertTrue(workflow.changed(updated))
        updated['media'] = [{'title': 'Final'}]
        workflow.video_updated(updated, user, 25)
        self.assertEqual(updated['editing_state'], 'editando')
        with self.assertRaises(workflow.WorkflowError): workflow.editing_action(updated, 'pronto', user, 30)
        updated['editor_seen_revision'] = updated['content_revision']
        workflow.editing_action(updated, 'pronto', user, 30)
        again = {**updated, 'material_folder': 'Outra pasta'}
        workflow.content_updated(updated, again, {'name': 'Repórter'}, 40)
        self.assertTrue(workflow.changed(again))
        self.assertEqual(again['editing_state'], 'editando')


if __name__ == '__main__':
    unittest.main(verbosity=2)
