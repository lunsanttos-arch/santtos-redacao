# Validação — Santtos Redação 0.1.3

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
- Google Sheets e vMix reais: integração automática ainda não implementada.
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
