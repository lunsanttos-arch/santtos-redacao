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


def monitors():
    import ctypes
    from ctypes import wintypes as w
    user=ctypes.WinDLL('user32',use_last_error=True)
    try:user.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
    except (AttributeError,OSError):user.SetProcessDPIAware()
    class MonitorInfo(ctypes.Structure):
        _fields_=[('cbSize',w.DWORD),('rcMonitor',w.RECT),('rcWork',w.RECT),('dwFlags',w.DWORD),('szDevice',w.WCHAR*32)]
    callback=ctypes.WINFUNCTYPE(w.BOOL,w.HANDLE,w.HDC,ctypes.POINTER(w.RECT),w.LPARAM)
    user.GetMonitorInfoW.argtypes=[w.HANDLE,ctypes.POINTER(MonitorInfo)]
    user.EnumDisplayMonitors.argtypes=[w.HDC,ctypes.POINTER(w.RECT),callback,w.LPARAM]
    result=[]
    @callback
    def add(handle,dc,rect,data):
        info=MonitorInfo();info.cbSize=ctypes.sizeof(info)
        if user.GetMonitorInfoW(handle,ctypes.byref(info)):
            r=info.rcWork
            result.append({'id':info.szDevice,'label':info.szDevice+(' (principal)' if info.dwFlags&1 else ''),'left':r.left,'top':r.top,'width':r.right-r.left,'height':r.bottom-r.top})
        return True
    if not user.EnumDisplayMonitors(None,None,add,0) or not result:raise ValueError('Não foi possível enumerar os monitores.')
    return sorted(result,key=lambda x:('(principal)' not in x['label'],x['id']))

def projection_marker(channel):
    if not isinstance(channel,str) or not re.fullmatch('[a-f0-9]{32}',channel):raise ValueError('Tela de TP inválida.')
    return 'Santtos TP '+channel

def project(channel,monitor):
    import ctypes,time
    from ctypes import wintypes as w
    marker=projection_marker(channel)
    destination=next((m for m in monitors() if m['id']==monitor),None)
    if not destination:raise ValueError('Monitor desconectado. Detecte os monitores novamente.')
    user=ctypes.WinDLL('user32',use_last_error=True)
    callback=ctypes.WINFUNCTYPE(w.BOOL,w.HWND,w.LPARAM)
    user.EnumWindows.argtypes=[callback,w.LPARAM]
    user.GetWindowTextW.argtypes=[w.HWND,w.LPWSTR,ctypes.c_int]
    user.IsWindowVisible.argtypes=[w.HWND]
    user.ShowWindow.argtypes=[w.HWND,ctypes.c_int]
    user.SetWindowPos.argtypes=[w.HWND,w.HWND,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_int,w.UINT]
    found=[]
    @callback
    def find(handle,data):
        title=ctypes.create_unicode_buffer(1024);user.GetWindowTextW(handle,title,len(title))
        # Match only the fresh TP channel, followed by an optional browser suffix.
        if user.IsWindowVisible(handle) and (title.value==marker or title.value.startswith(marker+' - ') or title.value.startswith(marker+' — ')):
            found.append(handle)
        return True
    deadline=time.monotonic()+12
    while not found and time.monotonic()<deadline:
        user.EnumWindows(find,0)
        if not found:time.sleep(.2)
    if len(found)!=1:raise ValueError('Não foi possível localizar a janela exclusiva do TP. Permita pop-ups, feche saídas antigas e tente novamente.')
    handle=found[0];user.ShowWindow(handle,9)
    if not user.SetWindowPos(handle,None,destination['left'],destination['top'],destination['width'],destination['height'],0x0004|0x0010):raise ValueError('O Windows não permitiu mover a janela do TP.')

def select_material_folder(parent):
    from tkinter import filedialog
    path=filedialog.askdirectory(parent=parent,title='Selecionar pasta do material da pauta',mustexist=True)
    return {'status':'ok','path':os.path.normpath(path)} if path else {'status':'cancelled'}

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
            if not messagebox.askyesno('Santtos Redação',f'Permitir que o sistema em {origin} abra o seletor de vídeos e pastas, o Explorador e posicione a janela do TP nos monitores deste computador?',parent=root): return
            folder.mkdir(parents=True,exist_ok=True);trusted.append(origin);config.write_text(json.dumps(trusted))
        job=request(origin,'claim',{'ticket':ticket});claimed=True
        if job['mode']=='pick':
            path=filedialog.askopenfilename(parent=root,initialdir=job.get('initial_dir') or None,title='Selecionar vídeo para a pauta',filetypes=[('Vídeos','*.mp4 *.mov *.mxf *.mkv *.avi *.wmv *.mts *.m2ts *.ts'),('Todos os arquivos','*.*')])
            result={'status':'ok','path':os.path.normpath(path)} if path else {'status':'cancelled'}
        elif job['mode']=='pick_folder':
            result=select_material_folder(root)
        elif job['mode']=='screens':
            result={'status':'ok','screens':monitors()}
        elif job['mode']=='project':
            project(job['channel'],job['monitor']);result={'status':'ok'}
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
