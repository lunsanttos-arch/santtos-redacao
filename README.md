# Santtos Redação — 0.2.0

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

Para escolher vídeos, revelar arquivos no Explorador e projetar o TP em monitores pela rede local, execute também `INSTALAR-INTEGRACAO-WINDOWS.bat` em cada PC que usa essas funções. Ao mudar o local da instalação, execute esse instalador novamente.

## Próximas atualizações

Para fazer atualização, registro da integração Windows e inicialização em sequência, pare o servidor com Ctrl+C e dê dois cliques em **ATUALIZAR-E-INICIAR.bat**. Ele mantém o backup e as verificações do atualizador e interrompe o processo se uma etapa falhar. A integração é registrada para o usuário do Windows que executar o arquivo. Depois, pressione Ctrl+F5 no navegador.

Na primeira vez, use `ATUALIZAR.bat` para baixar esse novo arquivo. Nos PCs clientes, continue usando apenas `INSTALAR-INTEGRACAO-WINDOWS.bat`; o arquivo combinado inicia o servidor e deve ser usado no computador servidor.

Pare o servidor com Ctrl+C na janela dele. No CMD:

```cmd
cd /d C:\SanttosRedacao
ATUALIZAR.bat
INSTALAR-INTEGRACAO-WINDOWS.bat
INICIAR.bat
```

O atualizador verifica o repositório e a branch, recusa alterações locais, cria backup consistente do banco quando existente e executa `git pull --ff-only origin main`. Não apaga dados nem força conflitos. Ele verifica a porta padrão 8790; se usar outra porta, você também deve parar o servidor antes da atualização.

Atualize o navegador com Ctrl+F5 após uma mudança de versão e reabra a saída do apresentador. Atualize também a pasta e a integração Windows nos computadores que operam o TP; não é necessário iniciar outro servidor nos clientes.

`data`, `backups`, bancos, logs e arquivos `.env` estão excluídos do Git. Backup externo continua importante; `.gitignore` não substitui backup.

Consulte [LEIA-ME.md](LEIA-ME.md) para operação e [VALIDACAO.md](VALIDACAO.md) para testes e limitações. A interface e a integração nativa ainda exigem ensaio no Windows da emissora.

## Novidades 0.2.0

- Situação de cada pauta no espelho: em produção, falta vídeo, pronta, no ar, exibida e derrubada.
- Solicitação de pautas com responsável, prazo e orientações; filtro Minhas pautas.
- Pautas fixas e modelos de edição por programa, com cópias independentes a cada dia.
- Publicação de GCs direto no Google Sheets via Apps Script, com sincronização automática opcional da edição publicada e estado de envio.
- TP com detecção e seleção do monitor de projeção e controle deslizante de fonte atualizado durante o movimento.

Para o Google Sheets, siga [a configuração inicial](integracoes/GOOGLE-SHEETS.txt). O código do Apps Script está incluído no repositório e também pode ser aberto pelo botão Google Sheets dentro do sistema. É necessário implantar o script na sua planilha; a instalação do Santtos sozinha não autoriza a conta Google.

## Fluxo da redação e operação ao vivo

- Etapas da edição: Aguardando material, Editando e Vídeo pronto, visíveis para a produção.
- Pendências por pauta e confirmação de alterações do roteiro pelo editor.
- Espelho por blocos, com duração prevista e realizada.
- Cronômetro persistente do programa, com pausa, retomada e previsão de atraso.

A atualização preserva as pautas existentes e atribui Bloco 1 aos espelhos antigos. Consulte os fluxos e permissões em LEIA-ME.md.
