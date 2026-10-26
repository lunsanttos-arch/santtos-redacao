"""Editorial workflow, blocks and persistent live timing (stdlib only)."""
import copy

EDITING_STATES = {'aguardando': 'Aguardando material', 'editando': 'Editando', 'pronto': 'Vídeo pronto'}
CONTENT_FIELDS = ('title', 'reporter', 'duration', 'script', 'material_folder', 'tp',
                  'gc_title', 'gc_secondary', 'gc_main', 'notes', 'requires_video', 'requires_tp')
EXCLUDED = ('derrubada', 'proximo_dia')


class WorkflowError(ValueError):
    pass


def ensure(condition, message):
    if not condition:
        raise WorkflowError(message)


def empty_live():
    return {'state': 'idle', 'elapsed': 0, 'running_since': None,
            'active_story_id': None, 'story_since': None, 'story_elapsed': {}}


def normalize(payload):
    payload.setdefault('blocks', [{'id': 'principal', 'name': 'Bloco 1'}])
    if not payload['blocks']:
        payload['blocks'] = [{'id': 'principal', 'name': 'Bloco 1'}]
    ids = {block['id'] for block in payload['blocks']}
    for story in payload['stories']:
        if story.get('block_id') not in ids:
            story['block_id'] = payload['blocks'][0]['id']
        story.setdefault('requires_video', True)
        story.setdefault('requires_tp', True)
        story.setdefault('content_revision', 1)
        story.setdefault('editing_state', 'pronto' if story.get('media') else 'aguardando')
        story.setdefault('editor_seen_revision', story['content_revision'])
        if story['editing_state'] != 'aguardando':story.setdefault('editing_started_at', story.get('updated_at', 0))
    payload.setdefault('live', empty_live())
    return payload


def changed(story):
    return ('editing_started_at' in story or story.get('editing_state', 'aguardando') != 'aguardando') and story.get('content_revision', 1) > story.get('editor_seen_revision', 1)


def warnings(story):
    if story.get('status') in EXCLUDED or story.get('status') == 'exibida':
        return []
    result = []
    if story.get('requires_video', True):
        if not story.get('script', '').strip(): result.append('Sem roteiro')
        if not story.get('material_folder', '').strip(): result.append('Sem pasta de materiais')
        if not story.get('media'): result.append('Sem vídeo pronto')
        elif story.get('editing_state') != 'pronto': result.append('Vídeo em edição')
    if story.get('requires_tp', True) and not story.get('tp', '').strip(): result.append('Sem texto de TP')
    if changed(story): result.append('Pauta alterada após o início da edição')
    return result


def content_updated(old, new, user, now):
    new['content_revision'] = old.get('content_revision', 1)
    if any(old.get(key) != new.get(key) for key in CONTENT_FIELDS):
        new['content_revision'] += 1
        new['content_updated_by'] = user['name']
        new['content_updated_at'] = now
        if old.get('editing_state') == 'pronto':new['editing_state'] = 'editando'


def editing_action(story, state, user, now):
    ensure(state in EDITING_STATES, 'Etapa de edição inválida.')
    if state == 'pronto':
        ensure(not story.get('requires_video', True) or bool(story.get('media')), 'Adicione o vídeo pronto antes de concluir a edição.')
        ensure(not changed(story), 'A pauta mudou. Confira o roteiro e confirme que leu a alteração antes de concluir.')
    if 'editing_started_at' not in story and state != 'aguardando':
        story['editor_seen_revision'] = story['content_revision']
        story['editing_started_at'] = now
    story['editing_state'] = state
    story['editing_by'] = user['name']


def video_updated(story, user, now):
    if 'editing_started_at' not in story:
        story['editor_seen_revision'] = story['content_revision']
        story['editing_started_at'] = now
    story['editing_state'] = 'pronto' if story.get('media') and not changed(story) else 'editando'
    story['editing_by'] = user['name']


def group_stories(payload):
    order = {block['id']: index for index, block in enumerate(payload['blocks'])}
    payload['stories'].sort(key=lambda story: order[story['block_id']])


def block_action(payload, body, new_id):
    blocks = payload['blocks']
    operation = body.get('operation')
    block = next((b for b in blocks if b['id'] == body.get('block_id')), None)
    if operation in ('add', 'rename'):
        name = body.get('name', '')
        ensure(isinstance(name, str) and 0 < len(name.strip()) <= 100, 'Informe um nome de bloco com até 100 caracteres.')
        if operation == 'add':
            ensure(len(blocks) < 50, 'Limite de 50 blocos por edição.')
            blocks.append({'id': new_id, 'name': name.strip()})
        else:
            ensure(block is not None, 'Bloco não encontrado.')
            block['name'] = name.strip()
    elif operation == 'remove':
        ensure(block is not None and len(blocks) > 1, 'Mantenha pelo menos um bloco na edição.')
        ensure(not any(s['block_id'] == block['id'] for s in payload['stories']), 'Mova as pautas deste bloco antes de removê-lo.')
        blocks.remove(block)
    elif operation == 'move_story':
        story = next((s for s in payload['stories'] if s['id'] == body.get('story_id')), None)
        ensure(block is not None and story is not None, 'Bloco ou pauta não encontrado.')
        story['block_id'] = block['id']
    elif operation == 'reorder':
        order = body.get('order')
        ensure(isinstance(order, list) and all(isinstance(i, str) for i in order) and len(order) == len(blocks) and set(order) == {b['id'] for b in blocks}, 'Informe todos os blocos, sem repetição.')
        blocks[:] = [next(b for b in blocks if b['id'] == ident) for ident in order]
    else:
        raise WorkflowError('Operação de bloco inválida.')
    group_stories(payload)


def accrue(live, now):
    if live['state'] != 'running':
        return
    live['elapsed'] += max(0, now - live['running_since'])
    live['running_since'] = now
    active = live['active_story_id']
    if active and live['story_since'] is not None:
        live['story_elapsed'][active] = live['story_elapsed'].get(active, 0) + max(0, now - live['story_since'])
    live['story_since'] = now if active else None


def sync_live_story(payload, ident, now):
    live = payload['live']
    if live['active_story_id'] == ident:
        return
    accrue(live, now)
    live['active_story_id'] = ident
    live['story_since'] = now if ident and live['state'] == 'running' else None


def live_action(payload, operation, now):
    live = payload['live']
    if operation == 'start':
        ensure(live['state'] == 'idle', 'O programa já foi iniciado. Use Retomar ou reinicie a medição.')
        live['state'] = 'running'
        live['running_since'] = now
        live['active_story_id'] = payload.get('onair')
        live['story_since'] = now if live['active_story_id'] else None
    elif operation == 'pause':
        ensure(live['state'] == 'running', 'O cronômetro não está rodando.')
        accrue(live, now)
        live.update(state='paused', running_since=None, story_since=None)
    elif operation == 'resume':
        ensure(live['state'] == 'paused', 'O cronômetro não está pausado.')
        live.update(state='running', running_since=now, story_since=now if live['active_story_id'] else None)
    elif operation == 'finish':
        ensure(live['state'] in ('running', 'paused'), 'O programa não está em andamento.')
        accrue(live, now)
        live.update(state='finished', running_since=None, story_since=None)
    elif operation == 'reset':
        ensure(live['state'] != 'running', 'Pause ou encerre o programa antes de reiniciar a medição.')
        payload['live'] = empty_live()
    else:
        raise WorkflowError('Operação de cronômetro inválida.')


def summary(payload, now):
    live = copy.deepcopy(payload['live'])
    accrue(live, now)
    active = live['active_story_id']
    rows = []
    for story in payload['stories']:
        rows.append({'id': story['id'], 'block_id': story['block_id'], 'warnings': warnings(story),
                     'editing_changed': changed(story), 'actual': live['story_elapsed'].get(story['id'], 0)})
    blocks = []
    for block in payload['blocks']:
        members = [s for s in payload['stories'] if s['block_id'] == block['id']]
        blocks.append({**block, 'planned': sum(s['duration'] for s in members if s['status'] not in EXCLUDED),
                       'actual': sum(live['story_elapsed'].get(s['id'], 0) for s in members)})
    included = [s for s in payload['stories'] if s['status'] not in EXCLUDED]
    if live['state'] == 'idle':
        remaining = sum(s['duration'] for s in included)
    elif live['state'] == 'finished':
        remaining = 0
    else:
        remaining = sum(max(0, s['duration'] - live['story_elapsed'].get(s['id'], 0)) if s['id'] == active else s['duration'] for s in included if s['status'] != 'exibida')
    active_story = next((s for s in included if s['id'] == active), None)
    return {'at': now, 'stories': rows, 'blocks': blocks, 'live': {
        'state': live['state'], 'elapsed': live['elapsed'], 'active_story_id': active,
        'active_title': active_story['title'] if active_story else '',
        'active_actual': live['story_elapsed'].get(active, 0),
        'active_planned': active_story['duration'] if active_story else 0,
        'remaining': remaining, 'target': payload['target'],
        'forecast_delta': live['elapsed'] + remaining - payload['target']}}
