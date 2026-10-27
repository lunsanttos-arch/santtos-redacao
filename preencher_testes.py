"""Create an isolated demo program through the running Santtos HTTP API.

No direct database access, user creation, deletion, or feed activation.
Python 3.11+; standard library only. Run PREENCHER-PAUTAS-TESTE.bat on Windows.
"""
import argparse
from datetime import date, datetime
import getpass
import http.cookiejar
import json
from pathlib import Path
import secrets
import sys
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, build_opener, HTTPCookieProcessor, HTTPRedirectHandler


class DemoError(RuntimeError):
    pass


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        raise DemoError('O servidor redirecionou a conexão. Confira o endereço informado.')


class Client:
    def __init__(self, url):
        parsed = urlparse(url)
        if (parsed.scheme not in ('http', 'https') or not parsed.hostname or parsed.username
                or parsed.password or parsed.path not in ('', '/') or parsed.query or parsed.fragment):
            raise DemoError('Informe somente o endereço do servidor, como http://localhost:8790.')
        self.url = url.rstrip('/')
        self.opener = build_opener(NoRedirect, HTTPCookieProcessor(http.cookiejar.CookieJar()))

    def call(self, route, body=None):
        headers = {'Content-Type': 'application/json', 'X-Santtos-Request': '1'} if body is not None else {}
        request = Request(self.url + '/api/' + route,
                          data=json.dumps(body).encode() if body is not None else None,
                          headers=headers)
        try:
            with self.opener.open(request, timeout=20) as response:
                return json.load(response)
        except HTTPError as error:
            try:
                message = json.load(error).get('error', 'Falha na solicitação.')
            except (ValueError, AttributeError):
                message = 'Resposta inesperada do servidor.'
            raise DemoError(message) from error
        except (URLError, TimeoutError, ValueError) as error:
            raise DemoError('Não foi possível acessar o Santtos. Confira o endereço e deixe INICIAR.bat aberto.') from error


def examples():
    return [
        {'title': 'TESTE — ABERTURA DO JORNAL', 'block': 'Abertura', 'duration': 40,
         'fixed': True, 'requires_video': False, 'requires_tp': True,
         'script': 'APRESENTADOR EM CÂMERA. Abrir o jornal e chamar as principais notícias.',
         'tp': 'BOA TARDE! / ESTE É UM PROGRAMA DE TESTE DO SANTTOS REDAÇÃO.\n'
               'HOJE VOCÊ VAI VER AS NOVIDADES DA EDUCAÇÃO, DA SAÚDE E DO ESPORTE.\n'
               'TODOS OS NOMES E ACONTECIMENTOS DESTE ESPELHO SÃO FICTÍCIOS.',
         'gc_title': 'JORNAL DE TESTE', 'gc_secondary': 'Conteúdo fictício', 'gc_main': 'Ensaio da redação'},
        {'title': 'TESTE — ESCOLA RECEBE BIBLIOTECA', 'block': 'Reportagens', 'duration': 120,
         'script': 'IMAGENS: fachada da escola, estantes e alunos lendo.\n'
                   'OFF 1: A escola do bairro recebeu uma biblioteca renovada.\n'
                   'SONORA: professora explica o projeto (20 segundos).\n'
                   'OFF 2: Os livros ficam disponíveis no contraturno.\n'
                   'ENCERRAMENTO: alunos escolhendo livros.',
         'tp': 'UMA BIBLIOTECA RENOVADA ESTÁ APROXIMANDO OS ALUNOS DA LEITURA. / '
               'O PROJETO TAMBÉM OFERECE ATIVIDADES NO CONTRATURNO. / VEJA NA REPORTAGEM.',
         'gc_title': 'EDUCAÇÃO', 'gc_secondary': 'Projeto de leitura', 'gc_main': 'Escola ganha biblioteca renovada',
         'sample_video': True},
        {'title': 'TESTE — ATENDIMENTO NO POSTO', 'block': 'Reportagens', 'duration': 100,
         'script': 'IMAGENS: fachada do posto e sala de atendimento.\n'
                   'OFF: A unidade ampliou os horários de atendimento.\n'
                   'SONORA: profissional explica como agendar.\n'
                   'ATENÇÃO: confirmar o horário na revisão do roteiro.',
         'tp': 'O POSTO DO BAIRRO TEM NOVOS HORÁRIOS DE ATENDIMENTO. / '
               'A REPORTAGEM EXPLICA COMO FUNCIONA O AGENDAMENTO.',
         'gc_title': 'SAÚDE', 'gc_secondary': 'Atendimento à comunidade', 'gc_main': 'Unidade amplia horários',
         'editing': 'editando'},
        {'title': 'TESTE — ROTEIRO ALTERADO DURANTE A EDIÇÃO', 'block': 'Reportagens', 'duration': 90,
         'script': 'OFF: A feira começa às oito horas.\nSONORA: organização fala da programação.',
         'tp': 'A FEIRA DO BAIRRO TEM ATIVIDADES PARA TODA A FAMÍLIA. / CONFIRA A PROGRAMAÇÃO.',
         'gc_title': 'COMUNIDADE', 'gc_secondary': 'Feira do bairro', 'gc_main': 'Atividades para toda a família',
         'changed_script': 'ROTEIRO REVISADO — EXEMPLO DE ALERTA.\n'
                           'OFF: A feira agora começa às NOVE horas.\n'
                           'SONORA: organização confirma o novo horário.\n'
                           'EDITOR: conferir esta alteração antes de concluir o vídeo.'},
        {'title': 'TESTE — PAUTA COM PENDÊNCIAS', 'block': 'Reportagens', 'duration': 60,
         'script': '', 'tp': '', 'missing_folder': True,
         'gc_title': 'PENDÊNCIA', 'gc_secondary': 'Exercício de produção', 'gc_main': 'Completar roteiro e materiais'},
        {'title': 'TESTE — INTERVALO', 'block': 'Intervalo e encerramento', 'duration': 60,
         'requires_video': False, 'requires_tp': False, 'script': '', 'tp': '',
         'gc_title': '', 'gc_secondary': '', 'gc_main': ''},
        {'title': 'TESTE — ESPORTE PARA O PRÓXIMO DIA', 'block': 'Reportagens', 'duration': 80,
         'script': 'IMAGENS: treino da equipe.\nSONORA: treinador comenta a preparação.\n'
                   'EXERCÍCIO: esta pauta será copiada para a edição do dia seguinte.',
         'tp': 'A EQUIPE DO BAIRRO SE PREPARA PARA UM NOVO DESAFIO. / '
               'OS DETALHES FICAM PARA A PRÓXIMA EDIÇÃO.',
         'gc_title': 'ESPORTE', 'gc_secondary': 'Preparação da equipe', 'gc_main': 'Time se prepara para o próximo jogo',
         'defer': True},
        {'title': 'TESTE — ENCERRAMENTO', 'block': 'Intervalo e encerramento', 'duration': 30,
         'fixed': True, 'requires_video': False, 'requires_tp': True,
         'script': 'APRESENTADOR EM CÂMERA. Agradecer e encerrar o programa de teste.',
         'tp': 'ESTE FOI O NOSSO PROGRAMA DE TESTE. / OBRIGADO PELA COMPANHIA.\n'
               'VOLTAMOS NA PRÓXIMA EDIÇÃO. / ATÉ LÁ!',
         'gc_title': 'ATÉ A PRÓXIMA', 'gc_secondary': 'Santtos Redação', 'gc_main': 'Fim do ensaio'},
    ]


def populate(client, day, material_folder='', video_path='', progress=print):
    state = client.call('state')
    if state['user']['role'] not in ('admin', 'diretor'):
        raise DemoError('Entre com uma conta de administrador ou diretor para criar o programa e os blocos de teste.')
    assignee = next((user for user in state['users'] if user['role'] == 'reporter'), None)
    name = 'TESTE — DEMONSTRAÇÃO ' + datetime.now().strftime('%d-%m-%Y %Hh%Mm%Ss') + ' ' + secrets.token_hex(2)
    program = client.call('programs', {'name': name, 'approval': False})['id']
    edition = client.call('editions', {'program_id': program, 'day': day.isoformat(),
                                     'label': 'Ensaio', 'template_id': ''})['id']
    progress('Programa separado criado: ' + name)

    def change(action, **extra):
        current = client.call('edition?id=' + edition)
        return client.call('edition', {'id': edition, 'revision': current['revision'], 'action': action, **extra})

    current = client.call('edition?id=' + edition)
    change('block', operation='rename', block_id=current['payload']['blocks'][0]['id'], name='Abertura')
    for block in ['Reportagens', 'Intervalo e encerramento']:
        change('block', operation='add', name=block)
    blocks = {block['name']: block['id'] for block in client.call('edition?id=' + edition)['payload']['blocks']}
    change('timing', start='12:00', target=600)
    ids = []
    for item in examples():
        story = {key: value for key, value in item.items() if key in {
            'title', 'duration', 'script', 'tp', 'gc_title', 'gc_secondary', 'gc_main',
            'fixed', 'requires_video', 'requires_tp'}}
        story.update(material_folder='' if item.get('missing_folder') else material_folder,
                     notes='DEMONSTRAÇÃO: conteúdo fictício. Não utilizar em um programa real.', approved=True)
        if assignee:
            result = change('request', story=story, assignee=assignee['id'])
        else:
            story['reporter'] = state['user']['name']
            result = change('add', story=story)
        ident = result['story_id']; ids.append(ident)
        change('block', operation='move_story', story_id=ident, block_id=blocks[item['block']])
        if item.get('editing') or item.get('changed_script'):
            change('editing_state', story_id=ident, state='editando')
        if item.get('changed_script'):
            change('edit', story_id=ident, story={'script': item['changed_script']})
        if item.get('sample_video') and video_path:
            change('video_save', story_id=ident, media_index=None,
                   video={'title': 'VÍDEO DE TESTE — Biblioteca', 'path': video_path, 'type': 'VT'})
        if item.get('defer'):
            change('status', story_id=ident, status='proximo_dia')
        progress('Pauta criada: ' + item['title'])
    return {'program_id': program, 'edition_id': edition, 'program_name': name, 'story_ids': ids,
            'assignee': assignee['name'] if assignee else state['user']['name']}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--server', help='Endereço do Santtos em execução')
    parser.add_argument('--day', type=date.fromisoformat, default=date.today())
    args = parser.parse_args()
    print('SANTTOS — PAUTAS DE DEMONSTRAÇÃO\n')
    print('Cria 8 pautas em um NOVO programa TESTE, 3 blocos e uma cópia no próximo dia.')
    print('Não altera as pautas reais, não cria contas e não ativa fontes de GC.')
    url = args.server or input('Servidor [http://localhost:8790]: ').strip() or 'http://localhost:8790'
    client = Client(url)
    if client.call('status').get('setup'):
        raise DemoError('Primeiro crie o administrador pelo navegador. O gerador não cria contas.')
    login = input('Login do administrador ou diretor: ').strip()
    password = getpass.getpass('Senha (não aparece na tela): ')
    client.call('login', {'login': login, 'password': password})
    del password
    try:
        material = input('Pasta REAL dos materiais (opcional; Enter deixa pendência): ').strip().strip('"')
        video = input('Caminho de um vídeo REAL para teste (opcional; Enter deixa sem vídeo): ').strip().strip('"')
        if video and not Path(video).is_file():
            raise DemoError('O vídeo informado não existe neste PC. Execute novamente e use um arquivo real ou deixe vazio.')
        if video:
            video = str(Path(video).resolve())
        if input('Criar o programa separado de demonstração? Digite SIM: ').strip().upper() != 'SIM':
            print('Cancelado. Nenhuma pauta criada.'); return
        result = populate(client, args.day, material, video)
        print('\nCONCLUÍDO. No navegador, pressione Ctrl+F5 e abra: ' + result['program_name'])
        print('Edição: Ensaio | Data: ' + args.day.strftime('%d/%m/%Y'))
        print('Responsável pelas pautas: ' + result['assignee'])
        print('Teste o espelho, os 3 blocos, o TP, as etapas de edição, as pendências e o aviso de roteiro alterado.')
        print('A pauta de esporte foi copiada para o dia seguinte; os relógios não foram iniciados.')
        print('Para DTV em outro computador, use caminhos de rede compartilhados acessíveis também naquele PC.')
        print('Abra UTC vMix · JSON e use a edição Ensaio desta data na fonte fixa do programa: há 6 GCs elegíveis. A edição do dia seguinte tem somente ESPORTE.')
    finally:
        client.call('logout', {})


if __name__ == '__main__':
    try:
        main()
    except (DemoError, OSError, KeyboardInterrupt, EOFError) as error:
        print('\nOperação interrompida:', error)
        print('Se a criação já começou, os itens concluídos ficam no programa TESTE. Nenhum dado foi apagado.')
        sys.exit(1)
