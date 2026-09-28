# Santtos Redação — 0.1.3

NRCS local da redação: programas, edições, espelho, pautas, GCs, vídeos por caminho e teleprompter sincronizado. Requer Python 3.11+; atualização pelo Git requer Git para Windows.

## Instalação inicial com Git no Windows

Escolha uma pasta nova para não misturar com a instalação ZIP. No CMD:

```cmd
cd /d C:\
git clone https://github.com/lunsanttos-arch/santtos-redacao.git SanttosRedacao
cd /d C:\SanttosRedacao
```

O repositório é privado: quando o Git pedir, entre na conta GitHub autorizada pelo navegador. Não coloque senha ou token nos comandos.

Se já usava a versão ZIP, faça BACKUP.bat na pasta antiga e pare o servidor. Copie a pasta `data` inteira da instalação antiga para `C:\SanttosRedacao\data`. Não copie os arquivos antigos do programa sobre os do Git. Se não copiar `data`, a instalação será vazia e pedirá um novo administrador.

Depois execute:

```cmd
INICIAR.bat
```

Para escolher vídeos e revelar arquivos no Explorador, execute também `INSTALAR-INTEGRACAO-WINDOWS.bat` em cada PC que usa essas funções. Ao mudar o local da instalação, execute esse instalador novamente.

## Próximas atualizações

Pare o servidor com Ctrl+C na janela dele. No CMD:

```cmd
cd /d C:\SanttosRedacao
ATUALIZAR.bat
INICIAR.bat
```

O atualizador verifica o repositório e a branch, recusa alterações locais, cria backup consistente do banco quando existente e executa `git pull --ff-only origin main`. Não apaga dados nem força conflitos. Ele verifica a porta padrão 8790; se usar outra porta, você também deve parar o servidor antes da atualização.

Atualize o navegador com Ctrl+F5 após uma mudança de versão. Para a correção de TP 0.1.3, reabra a saída do apresentador pelo botão uma vez; as próximas reordenações atualizam com a aba aberta.

`data`, `backups`, bancos, logs e arquivos `.env` estão excluídos do Git. Backup externo continua importante; `.gitignore` não substitui backup.

Consulte [LEIA-ME.md](LEIA-ME.md) para operação e [VALIDACAO.md](VALIDACAO.md) para testes e limitações. A interface e a integração nativa ainda exigem ensaio no Windows da emissora.
