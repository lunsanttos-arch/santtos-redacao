"""Atualizador conservador: verifica instalação, faz backup e usa fast-forward."""
from pathlib import Path
import os
import shutil
import socket
import subprocess
import sys
ROOT=Path(__file__).resolve().parent
EXPECTED='https://github.com/lunsanttos-arch/santtos-redacao'

def git(*args):
    return subprocess.check_output(['git',*args],cwd=ROOT,text=True,stderr=subprocess.STDOUT).strip()

def main():
    if not shutil.which('git'): raise RuntimeError('Git não encontrado. Instale Git para Windows e reabra o CMD.')
    if not (ROOT/'.git').exists(): raise RuntimeError('Esta pasta veio de um ZIP. Faça a instalação inicial com git clone conforme o README.')
    origin=git('remote','get-url','origin').removesuffix('.git').rstrip('/')
    if origin!=EXPECTED: raise RuntimeError('O remoto origin não corresponde ao repositório Santtos Redação esperado.')
    if git('branch','--show-current')!='main': raise RuntimeError('A atualização espera a branch main. Nenhuma alteração foi feita.')
    if git('status','--porcelain'): raise RuntimeError('Existem arquivos locais alterados ou novos. Preserve suas alterações antes de atualizar. Não foi usado reset.')
    try:
        with socket.create_connection(('127.0.0.1',8790),timeout=1):
            raise RuntimeError('A porta 8790 está em uso. Pare o servidor antes de atualizar. Se usa outra porta, pare-o também.')
    except OSError: pass
    data=Path(os.environ.get('SANTTOS_DATA',ROOT/'data'))
    if (data/'redacao.sqlite3').exists():
        subprocess.run([sys.executable,str(ROOT/'backup.py')],cwd=ROOT,check=True)
    print('Baixando atualizações do GitHub...',flush=True)
    subprocess.run(['git','pull','--ff-only','origin','main'],cwd=ROOT,check=True)
    print('Atualização concluída. Abra INICIAR.bat e atualize o navegador com Ctrl+F5.')

if __name__=='__main__':
    try: main()
    except (RuntimeError,subprocess.CalledProcessError,OSError) as e:
        print('Atualização interrompida:',e)
        sys.exit(1)
