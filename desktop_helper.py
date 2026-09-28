"""Integração local do Windows: seletor de arquivos e revelar no Explorador.
Instale com INSTALAR-INTEGRACAO-WINDOWS.bat em cada computador da equipe.
"""
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from urllib.parse import urlparse, parse_qs
from urllib.request import Request, build_opener, HTTPRedirectHandler

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs): raise ValueError('Redirecionamento do servidor não permitido.')

def decode_uri(uri):
    u=urlparse(uri)
    if u.scheme!='santtos-redacao' or u.netloc!='desktop': raise ValueError('Link inválido.')
    q=parse_qs(u.query);origin=q.get('server',[''])[0];ticket=q.get('ticket',[''])[0]
    base=urlparse(origin)
    if base.scheme not in ['http','https'] or not base.hostname or base.username or base.password or base.path not in ['', '/'] or base.query or base.fragment: raise ValueError('Endereço do servidor inválido.')
    if not re.fullmatch('[a-f0-9]{64}',ticket): raise ValueError('Solicitação inválida.')
    return origin.rstrip('/'),ticket

def request(origin,route,data):
    req=Request(origin+'/api/desktop/'+route,data=json.dumps(data).encode(),headers={'Content-Type':'application/json','X-Santtos-Request':'1'})
    with build_opener(NoRedirect).open(req,timeout=12) as response: return json.load(response)

def install():
    if os.name!='nt': raise SystemExit('Este instalador é para Windows.')
    import winreg
    executable=Path(sys.executable)
    pythonw=executable.with_name('pythonw.exe')
    if pythonw.exists(): executable=pythonw
    command=f'"{executable}" "{Path(__file__).resolve()}" "%1"'
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER,r'Software\Classes\santtos-redacao') as key:
        winreg.SetValueEx(key,'',0,winreg.REG_SZ,'URL:Santtos Redação')
        winreg.SetValueEx(key,'URL Protocol',0,winreg.REG_SZ,'')
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER,r'Software\Classes\santtos-redacao\shell\open\command') as key:
        winreg.SetValueEx(key,'',0,winreg.REG_SZ,command)
    print('Integração instalada para este usuário do Windows. Mantenha esta pasta neste local.')

def explorer_args(path):
    if not isinstance(path,str) or any(ord(c)<32 for c in path) or '"' in path: raise ValueError('Caminho inválido.')
    import ntpath
    path=ntpath.normpath(path)
    if not (re.match(r'^[a-zA-Z]:\\',path) or (path.startswith('\\\\') and not path.startswith(('\\\\.\\','\\\\?\\')))):
        raise ValueError('Use o caminho completo do vídeo ou uma pasta compartilhada.')
    return [str(Path(os.environ.get('WINDIR',r'C:\Windows'))/'explorer.exe'),'/select,',path]

def run(uri):
    import tkinter as tk
    from tkinter import filedialog,messagebox
    root=tk.Tk();root.withdraw();root.attributes('-topmost',True)
    origin=ticket=None;claimed=False
    try:
        if os.name!='nt': raise ValueError('A integração de arquivos desta versão é para Windows.')
        origin,ticket=decode_uri(uri)
        folder=Path(os.environ.get('LOCALAPPDATA',str(Path.home())))/'SanttosRedacao'
        config=folder/'desktop-trusted.json'
        try: trusted=json.loads(config.read_text())
        except (OSError,ValueError): trusted=[]
        if origin not in trusted:
            if not messagebox.askyesno('Santtos Redação',f'Permitir que o sistema em {origin} abra o seletor de vídeos e o Explorador neste computador?',parent=root): return
            folder.mkdir(parents=True,exist_ok=True);trusted.append(origin);config.write_text(json.dumps(trusted))
        job=request(origin,'claim',{'ticket':ticket});claimed=True
        if job['mode']=='pick':
            path=filedialog.askopenfilename(parent=root,title='Selecionar vídeo para a pauta',filetypes=[('Vídeos','*.mp4 *.mov *.mxf *.mkv *.avi *.wmv *.mts *.m2ts *.ts'),('Todos os arquivos','*.*')])
            result={'status':'ok','path':os.path.normpath(path)} if path else {'status':'cancelled'}
        elif job['mode']=='reveal':
            args=explorer_args(job['path'])
            if not Path(args[-1]).is_file(): raise ValueError('O vídeo não foi encontrado neste computador. Confira o caminho e o acesso à pasta de rede.')
            subprocess.Popen(args,shell=False)
            result={'status':'ok'}
        else: raise ValueError('Operação desconhecida.')
        request(origin,'finish',{'ticket':ticket,**result})
    except Exception as error:
        if claimed:
            try: request(origin,'finish',{'ticket':ticket,'status':'error','message':str(error)[:500]})
            except Exception: pass
        messagebox.showerror('Santtos Redação',str(error),parent=root)
    finally: root.destroy()

if __name__=='__main__':
    if len(sys.argv)==2 and sys.argv[1]=='--install': install()
    elif len(sys.argv)==2: run(sys.argv[1])
    else: print('Use INSTALAR-INTEGRACAO-WINDOWS.bat para instalar.')
