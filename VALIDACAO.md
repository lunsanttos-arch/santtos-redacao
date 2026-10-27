# Validação — Santtos Redação 0.2.0

Data: 21/09/2026. Ambiente de execução: Linux, Python 3.12 e Node.js 24.

## Testes executados

**25 testes de contrato do servidor: aprovados.** Os testes sobem um servidor HTTP real em uma porta temporária e usam um banco SQLite isolado e sessões diferentes.

1. Configuração inicial única e exigência de login.
2. Rejeição de escrita sem o cabeçalho de proteção contra requisições de outra origem.
3. Repórter edita apenas as próprias pautas e não aprova nem remove pautas.
4. Diretor e editor reordenam; produtor e repórter não reordenam.
5. Rejeição de ordens incompletas, duplicadas ou com IDs inexistentes.
6. Dois salvamentos simultâneos com a mesma revisão: um confirma, outro recebe conflito.
7. Preservação de caminhos de rede, acentos e aspas.
8. Ordem das três colunas de GC e proteção contra fórmulas na planilha.
9. Bloqueio de remoção de pauta marcada no ar.
10. Restauração do conteúdo anterior pelo histórico.
11. Separação de conteúdo entre edições.
12. Aprovação opcional impede exportação e marcação no ar de pauta pendente.
13. Entrada inválida não altera revisão nem conteúdo.
14. Dados continuam no banco após reinicialização das tabelas.
15. Criação de contas restrita ao administrador; repórter não cria edição.
16. Redefinir senha revoga sessões do usuário.

**6 verificações da lógica do TP: aprovadas.** Executam o JavaScript real com um DOM simplificado, sem navegador. Não medem renderização nem rolagem real.

- Reordenar mantém a pauta ativa e seu deslocamento em um modelo de layout fixo.
- Editar o trecho ativo preserva o texto anterior até aplicação explícita; aplicar pausa.
- Remover a pauta ativa preserva o trecho até o operador avançar.
- Falha de rede mantém o conteúdo já carregado.
- Mudança na exigência de aprovação é reconhecida mesmo sem mudar a revisão da edição.
- A saída do apresentador recebe documento e posição após solicitar sincronização.

Durante essas verificações, foi corrigida a posição de reinserção temporária de uma pauta retirada durante a leitura. Ela agora usa o índice do próprio documento, sem depender do seletor visual.

Verificados também: sintaxe dos dois arquivos JavaScript e compilação Python. O pacote usa apenas a biblioteca padrão do Python para funcionar.

## Não validado neste ambiente

- Navegação e aparência em navegador real: o ambiente não tinha Chromium e o download atingiu timeout.
- Windows, execução do BAT e regras do Firewall.
- Rolagem suave, preservação exata da posição com fontes reais, mudança de tamanho de tela, desempenho do segundo monitor e espelhamento no equipamento de TP.
- Ensaio prolongado de um programa ao vivo.
- Google Sheets e vMix reais: a integração 0.2.0 foi testada com envio simulado, sem conta Google ou vMix conectados.
- Leitura, duração ou existência dos arquivos de vídeo: o sistema apenas salva caminhos.
- Segurança para exposição pública: o piloto foi preparado para rede interna, sem TLS.

## Ensaio recomendado na emissora

1. Crie uma edição de teste e três pautas com textos diferentes e GCs preenchidos.
2. Abra o espelho em dois computadores, cada pessoa com sua conta.
3. Abra o TP no computador do produtor e a saída no segundo monitor.
4. Durante a leitura da segunda pauta, mova a terceira para a primeira posição. Confira se a leitura permanece na pauta atual.
5. Edite o texto atual no outro computador. Confira o aviso e aplique com a rolagem pausada.
6. Troque para outra edição e confirme que as informações não se misturam.
7. Salve a mesma pauta em duas sessões e confira a mensagem de conflito, sem perda do rascunho aberto.
8. Interrompa o servidor durante o ensaio e confira a continuidade do texto carregado. Reinicie e confirme a recuperação da conexão.
9. Exporte o CSV, importe numa aba de teste e confira A=título, B=secundário, C=principal.
10. Execute BACKUP.bat e mantenha uma cópia fora do computador do servidor.

Para repetir os testes técnicos: `python tests/test_server.py` e, se tiver Node.js, `node tests/test_tp.cjs`. Node.js não é necessário para usar o sistema.

## Regressões da versão 0.1.1

Executados e aprovados quatro testes adicionais: múltiplos vídeos com títulos e sinalizações independentes; rejeição de vídeo sem título/caminho ou com sinalização inválida; leitura pelo perfil DTV e bloqueio de alterações no servidor; compatibilidade com pautas e caminhos da versão anterior. Os seis testes de lógica do TP também foram repetidos e passaram. Permanece a limitação de validação visual descrita acima.

## Versão 0.1.2

Passaram 25 testes do servidor, 4 do componente local e 6 da lógica do TP. Novos cenários: gravação/edição/remoção independente de vídeo preservando o texto; conflito de revisão; escolha de arquivo por solicitação temporária; resposta acessível apenas ao usuário solicitante; uso único e expiração; DTV pode revelar arquivo mas não cadastrar/editar; validação do endereço do servidor; montagem do comando de seleção no Explorador com espaços e acentos; rejeição de caminhos inadequados.

Não foi executado o registro do protocolo no Windows nem uma janela nativa real de seleção/Explorador. A resposta da escolha do arquivo foi simulada no teste HTTP. Os quatro testes do componente verificam validação e argumentos, sem iniciar o Explorador. Não há validação visual no navegador nesta entrega.

Ensaio adicional: instale a integração, selecione um arquivo por Adicionar vídeo, ajuste título/tipo e use Salvar vídeo; feche e reabra a pauta; confira a persistência; clique no título no espelho e confira a seleção no Explorador. Repita em um PC cliente com o perfil DTV e um caminho de rede.

## Correção 0.1.3 — 28/09/2026

Executados: 27 testes HTTP/servidor, 4 do componente Windows (validação de argumentos), 8 da lógica do TP e 2 da tela do apresentador. Todos passaram.

O novo teste HTTP abre o fluxo de eventos autenticado, mantém a mesma conexão aberta, reordena pautas em outra requisição e recebe o aviso de nova revisão nessa conexão. Também foi verificada a rejeição do fluxo sem sessão.

O JavaScript real foi executado com DOM e eventos simulados para conferir: atualização disparada por notificação; primeira pauta muda no topo antes da leitura; pauta atual e deslocamento preservados durante a leitura; repetição da atualização após erro de renderização; apresentador recebe nova ordem sem operador; mensagem do operador com revisão antiga é ignorada.

Limitação: estes testes não são testes visuais em navegador real. Não foi possível reproduzir o ambiente Windows/Chrome da emissora; não se afirma que a causa observada ali foi reproduzida integralmente. Foi corrigida a dependência da tela do apresentador em relação ao operador e reforçada a entrega e recuperação das atualizações. A suavidade e o ponto de leitura com layout real ainda exigem ensaio.

## Versão 0.2.0 — 28/09/2026

Verificados nesta versão: 33 testes HTTP/servidor, 5 testes de entrega Google Sheets, 4 testes de argumentos do componente Windows, 12 cenários de lógica do TP, 2 cenários da tela do apresentador e um teste do Apps Script com planilha simulada. Todos passaram. Sintaxe dos scripts JavaScript e compilação Python também verificadas.

Os cenários novos cobrem permissões de situação e solicitações; transição de No ar para Exibida; retirada de pautas derrubadas dos GCs e do TP; modelos com IDs independentes, escopo por programa e cópia opcional de mídia; sigilo da chave de integração na API; edição publicada fixa; atualização de ordem dos GCs; falha de envio e repetição; proteção contra confirmação de uma publicação antiga; envio manual versus automático; três colunas do Apps Script, limpeza de linhas antigas, rejeição de chave errada e proteção contra fórmulas; protocolo de detecção/projeção com DTV; atualização da fonte pelo slider; seleção de monitor com coordenadas negativas; aviso de pop-up bloqueado.

Os testes usam SQLite/HTTP reais no servidor, DOM simulado nos scripts de tela e envio simulado para Google. A movimentação nativa da janela, detecção real de monitores, permissão do navegador, Apps Script publicado, autenticação Google e atualização do vMix NÃO foram executados neste ambiente Linux. O TP deve ser ensaiado no Windows e no monitor utilizado pela emissora.

Para repetir:

```text
python tests/test_server.py
python tests/test_desktop.py
python tests/test_sheets.py
node tests/test_tp.cjs
node tests/test_tp_presenter.cjs
node tests/test_sheets_script.cjs
```

Ensaio adicional na emissora: solicite uma pauta a um repórter e edite com a conta dele; crie uma edição com modelo fixo e altere-a sem modificar a origem; detecte e selecione o segundo monitor do TP; arraste o slider durante a leitura; configure uma aba de teste do Sheets, publique GCs, inverta duas pautas e derrube uma; confirme as três colunas e a remoção da linha antiga, depois confira o vMix.

## Fluxo de edição, pendências, blocos e medição — 26/10/2026

Aprovados: 50 testes HTTP/SQLite, 6 testes determinísticos de workflow/relógio, 6 testes de Google Sheets com envio simulado, 5 testes da integração desktop e 18 verificações JavaScript (TP, apresentador, sincronização de situação e Apps Script simulado).

O teste em Chromium real usou sessões separadas de administrador, repórter, editor e DTV. Verificados: criação e movimentação entre blocos; pendências opcionais; início, pausa, retomada e persistência da medição ao recarregar; mudança de roteiro durante a edição com preservação do caminho de vídeo ainda não enviado; conferência explícita; nova mudança durante a própria conferência (sem apagar o aviso); entrega de vídeo e etapa Vídeo pronto; restrições do DTV. Layout também conferido em largura de 390px.

Os testes de relógio usam instantes controlados e verificam tempos exatos de pauta, bloco, programa, pausas e atraso previsto. O HTTP verifica permissões, modelos com blocos, adiamento preservando bloco, restauração de conteúdo sem ressuscitar um cronômetro antigo e rejeição de conferência em revisão desatualizada. Pautas legadas recebem os novos padrões sem apagar conteúdo.

A seleção nativa do Windows foi simulada no teste de navegador. Monitores, equipamentos de TP, pastas de rede Windows e conexões reais de Google Sheets/vMix continuam exigindo ensaio na emissora.

Para repetir as verificações novas: `python tests/test_workflow.py` e `node tests/test_tp_status.cjs`, além das suítes anteriores.

## Gerador de pautas de demonstração — 27/10/2026

`python tests/test_demo.py`: 3 testes aprovados contra HTTP/SQLite reais em banco temporário. Verificados: 8 pautas, 3 blocos, cópia no próximo dia, etapa Editando, alerta de alteração, pendências, relógio parado, atribuição ao repórter existente e entrega de vídeo opcional. Repetir o gerador cria programas separados. A edição real usada como sentinela manteve conteúdo e revisão; não foram criados usuários nem configuração/envio de Google Sheets. O perfil repórter é recusado antes de criar dados, e URLs com credenciais ou caminhos adicionais são rejeitadas.

O atalho BAT ainda exige ensaio no Windows; a lógica Python e as chamadas HTTP foram executadas no ambiente Linux.

## UTC vMix JSON Data — 27/10/2026

Integração reconstruída a partir da main: utc_feed.py não estava no repositório.
O workspace local não ficou disponível para verificar arquivos não publicados.

Validação executada em GitHub Actions, workflow Checks:
73 testes Python (53 HTTP/SQLite, 6 workflow, 6 Sheets, 5 desktop, 3 demonstração),
18 cenários JavaScript existentes e sintaxe de app.js, tp.js e workflow.js:
todos aprovados. [Execução](https://github.com/lunsanttos-arch/santtos-redacao/actions/runs/40570873549).

Os três contratos HTTP novos verificam fonte sem sessão com chave de leitura,
restrição da configuração a admin/diretor/produtor, proteção contra escrita de
outra origem, edição inexistente, operação inválida, chave persistente, renovação
e revogação, ausência de vazamento de roteiro/notas, preservação de acentos,
aspas e quebras de linha, ordem e atualização dos GCs, aprovação, exclusão de
derrubadas/adiadas/GCs em branco, isolamento entre edições e leitura sem alterar
a revisão. Resposta: rows com objetos de três campos, sem linha de cabeçalho.

Foi executada também uma simulação do novo diálogo em V8, verificando
configuração exibida, escape do nome da edição, cópia da URL e operações de
renovação/desativação. Não é teste visual em navegador.

O runner recebeu python3-tk para executar o contrato desktop existente; a
seleção nativa do Windows continua simulada. O UTC/vMix real de 23/03/2023 não
foi conectado. Deve-se ensaiar atualização periódica, mapeamento do template,
remoção de linhas e fonte vazia no equipamento antes de operar ao vivo.

## Correção do formato UTC e remoção de Sheets — 27/10/2026

A orientação anterior de usar objetos em rows estava incorreta para o UTC de
23/03/2023. O código público dessa versão chama ToString em cada token JSON e
separa a tabela com |; não mapeia propriedades de objetos por nome. A fonte padrão
agora envia strings título|secundário|principal, com JSONPath $.rows[*] e Group By 1.
A URL alternativa layout=two usa secundário~título|principal: o título é uma tag
visual da lista, enquanto Description e Headline recebem os dois textos.

Aprovados localmente: 54 testes HTTP/SQLite, 6 workflow, 5 desktop e 3 demonstração
(68 testes Python), 17 cenários JavaScript do TP/apresentador/situação, sintaxe dos
três scripts JavaScript e compilação Python. Removidos os testes e o código do
Google Sheets e Apps Script junto da funcionalidade descontinuada. O contrato de
migração verifica que a configuração antiga no banco é preservada e suas rotas
ficam indisponíveis; não existe mais worker que envie dados a planilhas.

O novo contrato verifica 15 GCs de pautas diferentes na mesma edição, inclusive
campos vazios, pendência de vídeo, textos com |, ~ e quebra de linha, ordem,
exclusões, contagem e os dois layouts. O teste de demonstração confirma seis GCs
na data inicial e um na cópia do dia seguinte, sem misturar as fontes.

Em Chromium real com banco temporário: login, abertura da edição, conferência de
12 GCs, ativação, respostas das duas URLs, título de identificação, contagem e
preview, atualização do diálogo, ausência de controles/requisições Sheets e de
erros JavaScript. Layout conferido em 1280px e 390px. O comportamento de tags e
separadores foi conferido contra o código do UTC e simulado em teste; o programa
Windows UTC e o vMix da emissora não foram executados neste ambiente.

Para repetir: python tests/test_server.py, python tests/test_workflow.py,
python tests/test_desktop.py, python tests/test_demo.py, node tests/test_tp.cjs,
node tests/test_tp_presenter.cjs e node tests/test_tp_status.cjs.

## URL fixa por programa — 27/10/2026

Cada programa passa a ter uma chave e uma edição selecionada para o UTC. A ação
Usar esta edição no UTC troca o conteúdo servido sem mudar nenhuma das duas URLs
(layout padrão e dois campos). Abrir/criar outra edição não troca a fonte. A
seleção é explícita no Santtos, sem troca automática pela data do computador.

A migração preserva todas as URLs antigas como atalhos do respectivo programa.
A fonte criada mais recentemente fornece a chave principal e a edição inicial.
Inicializações repetidas não alteram a escolha atual. Desativar/reativar preserva
a URL; renovar chave revoga a principal e os atalhos, sem ressuscitá-los ao reiniciar.

Aprovados: 57 testes HTTP/SQLite, 6 workflow, 5 desktop e 3 demonstração (71 testes
Python), 17 cenários JavaScript e sintaxe/compilação dos arquivos alterados. Novos
contratos verificam mesma URL em datas distintas, persistência após reinicialização,
consulta sem troca da edição, isolamento de programas, programa sem edição,
permissões de publicação, migração de várias URLs antigas e revogação completa.

Em Chromium real: publicar edição com 12 GCs, selecionar edição de outra data,
verificar a mudança de conteúdo e a igualdade exata das URLs nos dois layouts,
consultar novamente a edição anterior e confirmar que a fonte não muda. Sem erros
JavaScript; layout conferido em 1280px e 390px. UTC/vMix Windows reais não foram
executados. As instruções agora destacam que Title Mapping na própria fonte
JSON Data deve ficar vazio; somente a lista de GCs deve enviar os campos ao vMix.
