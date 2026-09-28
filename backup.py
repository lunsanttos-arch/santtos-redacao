"""Cria uma cópia consistente do banco mesmo com o servidor aberto."""
from datetime import datetime
from pathlib import Path
import os
import sqlite3
root=Path(__file__).resolve().parent
data=Path(os.environ.get('SANTTOS_DATA',root/'data'))
source=data/'redacao.sqlite3'
if not source.exists(): raise SystemExit('Ainda não há banco de dados. Inicie o sistema primeiro.')
folder=root/'backups';folder.mkdir(exist_ok=True)
target=folder/('redacao-'+datetime.now().strftime('%Y%m%d-%H%M%S-%f')+'.sqlite3')
with sqlite3.connect(source) as src, sqlite3.connect(target) as dst: src.backup(dst)
print('Backup criado:',target)
