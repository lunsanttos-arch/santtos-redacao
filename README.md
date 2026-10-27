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
- Fonte JSON direta para o UTC vMix, com todos os GCs elegíveis da edição e conferência da quantidade de linhas.
- TP com detecção e seleção do monitor de projeção e controle deslizante de fonte atualizado durante o movimento.

## Fluxo da redação e operação ao vivo

- Etapas da edição: Aguardando material, Editando e Vídeo pronto, visíveis para a produção.
- Pendências por pauta e confirmação de alterações do roteiro pelo editor.
- Espelho por blocos, com duração prevista e realizada.
- Cronômetro persistente do programa, com pausa, retomada e previsão de atraso.

A atualização preserva as pautas existentes e atribui Bloco 1 aos espelhos antigos. Consulte os fluxos e permissões em LEIA-ME.md.

## Preencher pautas para testar

Com o Santtos aberto, execute **PREENCHER-PAUTAS-TESTE.bat** na pasta do sistema. Informe o endereço do servidor e entre como administrador ou diretor. A senha é solicitada somente no terminal local e não é salva. Opcionalmente, informe uma pasta de materiais e um vídeo real; se deixar vazio, os exemplos ficam com pendências para o editor completar. Confirme digitando SIM.

O gerador cria um novo programa TESTE — DEMONSTRAÇÃO a cada execução, uma edição Ensaio com 8 pautas e 3 blocos e uma cópia de esporte no dia seguinte. Inclui roteiro, TP, GCs, pautas fixas, intervalo sem exigência de vídeo/TP, edição em andamento e um roteiro alterado para exercitar a conferência. As pautas são atribuídas ao primeiro repórter já cadastrado, quando existir; caso contrário, à conta que executou o gerador. Nenhuma conta é criada.

O programa de teste tem previsão de 10 minutos. Os relógios não são iniciados, os dados reais não são alterados e nenhum GC é enviado automaticamente. Para testar o UTC/vMix, envie a edição Ensaio da data escolhida para a fonte JSON do programa. Ela possui seis GCs elegíveis; a edição do dia seguinte contém apenas ESPORTE. Os arquivos de vídeo não são copiados nem gerados. Se usar DTV em outro PC, o caminho do vídeo precisa ser compartilhado e acessível também nele.

Também pode executar `python preencher_testes.py --server http://localhost:8790`. Para escolher a data, acrescente `--day AAAA-MM-DD`. Se ocorrer falha de conexão no meio da criação, os exemplos já criados permanecem no programa TESTE; repetir o gerador cria outro programa separado, sem apagar ou substituir o anterior.

## UTC vMix — URL fixa por programa

Cada programa possui uma URL fixa. Configure a fonte no UTC uma única vez.
No Santtos, abra **UTC vMix · JSON**, escolha a edição desejada e clique em
**Usar esta edição no UTC**. Trocar a edição troca os GCs e mantém a URL.
Apenas consultar ou criar uma edição não muda a publicação atual.

Use JSONPath `$.rows[*]`, Group By `1`. A URL padrão envia título, secundário e
principal; a opção de dois campos mantém o título na lista e envia os dois textos.
Na fonte JSON Data, **Title Mapping deve ficar vazio**; mapeie os campos somente
na lista de GCs. A fonte informa a edição ativa, a quantidade de GCs e as exclusões.

URLs antigas já cadastradas continuam funcionando como atalhos para a fonte do
programa. Renovar a chave invalida as URLs anteriores; use apenas quando necessário.
Veja [a configuração completa](integracoes/UTC-VMIX.md).
