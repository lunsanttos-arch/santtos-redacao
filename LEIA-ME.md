# Santtos Redação 0.1.3 — piloto local

Primeira versão funcional para ensaio de redação e TP. Não foi validada no Windows e no equipamento de TP da emissora; faça um ensaio completo antes de usar no ar.

## Iniciar no Windows

1. Tenha Python 3.11 ou superior instalado. Não há pacotes adicionais para instalar.
2. Extraia **a pasta inteira** do ZIP para uma pasta permanente, por exemplo `C:\SanttosRedacao`. Não execute de dentro do ZIP.
3. Abra `INICIAR.bat`. O navegador abrirá em `http://localhost:8790`.
4. Crie a conta de administrador no próprio computador servidor. Não existe senha padrão.
5. No botão **Equipe**, cadastre as demais pessoas e seus perfis.
6. Mantenha o terminal do servidor aberto. Fechá-lo interrompe as conexões. Para encerrar, pressione Ctrl+C.

Nos demais computadores da mesma rede, abra `http://IP-DO-SERVIDOR:8790`. Consulte o IPv4 do servidor com `ipconfig`. Se necessário, permita Python no Firewall do Windows apenas na rede privada da emissora. Use o endereço de rede, e não localhost, nos outros computadores. Este piloto usa HTTP na rede interna; não exponha a porta à internet. A configuração inicial do administrador só é permitida no próprio servidor.

## Preparar um programa

Os programas Jornal da Manhã, Ronda Popular, Raio X, Bom Dia Gurizada e Xeque-Mate são criados na primeira configuração, sem pautas de exemplo. É possível adicionar programas.

Selecione o programa → **Nova edição** → escolha data e nome. Duas edições na mesma data podem ter nomes diferentes. Programas e edições ficam separados, inclusive se usados ao mesmo tempo.

Em **Nova pauta**, preencha retranca, responsável, duração, TP e GC; no painel Vídeos da pauta, adicione cada vídeo com título, caminho e sinalização própria. A duração usa `mm:ss`; 90 minutos são `90:00`. O tempo é informado manualmente; esta versão não mede a duração do vídeo nem o tempo real no ar.

ILUSTRA, VT, BOLETIM e VV são sinalizações de cada vídeo. Uma pauta pode ter vários vídeos com sinalizações diferentes. Cada cartão do painel contém título, sinalização e caminho, além de Salvar vídeo, Copiar caminho e Remover vídeo. O espelho mostra os títulos e as sinalizações para o operador. Vinhetas, comerciais e chamadas também podem ser sinalizados por vídeo. Intervalos e outros itens sem vídeo podem ser criados como pautas com título e texto próprios. Não há comando de câmera ou corte.

Cada pauta tem um conjunto de GC: título/identificação, texto secundário e texto principal. Os dois últimos compõem a prévia de duas linhas. A prévia é ilustrativa; não reproduz o template gráfico do vMix.

Os vídeos ficam nas pastas existentes. Prefira caminhos compartilhados, como `\\SERVIDOR\Videos\Ronda\materia.mp4`. Um caminho `C:\...` de um repórter não identifica o mesmo arquivo nos demais computadores. Não há upload, verificação de existência, player, cópia automática nem carregamento no vMix nesta versão.

## Equipe e permissões

| Perfil | Pautas | Reordenar | No ar / horário | Aprovar | Contas |
|---|---|---|---|---|---|
| Repórter | Cria e edita as próprias | Não | Não | Não | Não |
| Produtor | Cria, edita e remove todas | Não | Sim | Sim | Não |
| Editor | Cria, edita e remove todas | Sim | Sim | Sim | Não |
| Diretor | Cria, edita e remove todas | Sim | Sim | Sim | Não |
| DTV | Consulta todas as pautas e vídeos | Não | Não | Não | Não |
| Administrador | Tudo | Sim | Sim | Sim | Sim |

Todos os usuários autenticados podem ler os programas e abrir o TP. O produtor é o operador previsto, mas o acesso ao TP não é restrito ao perfil produtor. As permissões são globais; restrição de equipe por programa ainda não está implementada. O campo responsável é informativo: alterar o nome não transfere a propriedade da pauta.

A aprovação vem **desligada**, respeitando o fluxo atual. Em **Configurar programa**, pode-se ativá-la. Nesse caso, apenas pautas aprovadas entram no TP e na exportação de GCs ou podem ser marcadas no ar. Uma alteração feita por repórter retira a aprovação. Editor, diretor, produtor e administrador podem aprovar. Este piloto não tem fluxo separado de solicitação/atribuição de pautas.

## Reordenar e trabalhar em equipe

Editor e diretor arrastam pela alça à esquerda ou usam as setas. TP, GC e caminhos continuam vinculados à pauta. Os horários previstos são recalculados a partir do início da edição e das durações informadas.

A tela consulta o servidor a cada 1,5 segundo. O TP recebe avisos contínuos do servidor sobre alterações e mantém uma consulta a cada segundo como contingência. Não é edição colaborativa letra a letra. Se alguém salvar outra alteração na edição enquanto seu formulário estiver aberto, seu texto permanece na tela e o salvamento é bloqueado para evitar sobreposição. Copie seu rascunho, feche, recarregue, confira a versão atual e reaplique as alterações.

**Histórico** registra a versão anterior a cada alteração da edição, autor e horário. As últimas 100 operações são exibidas. Editor, diretor e administrador podem restaurar. Restauração é bloqueada enquanto há uma pauta marcada no ar. A marcação **No ar** é manual, não dispara vMix, vídeo ou GC e não controla a rolagem do TP.

## Operar o TP

1. Na edição, clique em **Abrir TP**.
2. O produtor controla iniciar/pausar, velocidade, fonte, seleção de pauta e anterior/próxima.
3. Clique em **Tela do apresentador**. Arraste a janela para o monitor do TP. Dê dois cliques nessa janela para tela cheia.
4. Marque espelhar H ou V no controle, conforme o monitor/vidro. O espelhamento afeta a tela do apresentador; o produtor continua lendo normalmente.
5. Espaço inicia/pausa quando o foco não está em um botão ou campo; ↑ e ↓ mudam a velocidade. O mouse pode reposicionar o texto.

A saída do apresentador acompanha o operador **no mesmo navegador e computador**. Não há controle remoto entre computadores nem integração com pedal/controlador dedicada nesta versão. Cada janela de operador tem sua própria saída, sem misturar edições simultâneas.

O TP apresenta o texto das pautas continuamente na ordem do espelho. A pauta que cruza o marcador de leitura é preservada ao atualizar a ordem. Se esse texto for editado, removido ou perder aprovação, o operador recebe aviso e o trecho atual permanece até aplicar a alteração ou avançar. **Aplicar alteração** pausa a rolagem; confira a posição antes de continuar. Alterações em pautas futuras entram automaticamente. Pauta sem texto mostra um aviso, inclusive intervalos e vinhetas.

Se o servidor cair, o texto já carregado continua rolando e aparece aviso de desconexão. Não feche nem recarregue a página: esta contingência funciona apenas na página já aberta, não é um modo offline permanente. Minimize a possibilidade de suspensão do computador, de abas inativas e de economia de energia durante o ensaio. Valide a suavidade no monitor real.

## Exportar GCs

**Exportar GCs** baixa um CSV UTF-8, com cabeçalho, na ordem do espelho:

| Coluna | Cabeçalho | Uso |
|---|---|---|
| A / 1 | titulo | Título / identificação |
| B / 2 | texto_secundario | Texto secundário |
| C / 3 | texto_principal | Texto principal |

Pautas com GC totalmente vazio são omitidas. Se a aprovação estiver ativada, pautas pendentes também são omitidas. Textos que poderiam virar fórmulas recebem apóstrofo de proteção na exportação.

Importe o CSV numa aba de teste do Google Sheets e confira o mapeamento do vMix. O cabeçalho pode precisar ser retirado conforme sua configuração. **Ainda não há sincronização automática com Google Sheets**, status de envio, API do vMix ou acionamento de mídia. Esses recursos exigem uma próxima etapa com a planilha real e a configuração do estúdio.

## Dados e backup

Os dados ficam em `data/redacao.sqlite3`, ao lado do servidor, e persistem após fechar o programa. Não apague a pasta `data` ao atualizar. O sistema cria a pasta quando inicia.

Execute `BACKUP.bat` para gerar uma cópia consistente em `backups`, mesmo com o servidor funcionando. Copie os backups para outro disco. Eles contêm textos da redação e contas; controle seu acesso.

Para restaurar: pare o servidor, preserve uma cópia da pasta `data` atual, substitua `redacao.sqlite3` pelo backup escolhido e retire eventuais arquivos `redacao.sqlite3-wal` e `redacao.sqlite3-shm` antigos **somente com o servidor parado**. Reinicie. Todos os dados da edição atual posteriores ao backup serão substituídos.

## Próximas etapas propostas

- Ensaio com um espelho real, usando a movimentação de pautas durante a leitura.
- Mapear a planilha real e implementar sincronização autenticada com Google Sheets.
- Templates de GC por programa e campos exigidos por cada template.
- Regras mais detalhadas de equipe, atribuição de pautas e edição durante o ao vivo.
- Empacotamento Windows sem dependência de uma instalação separada de Python, após validar o piloto.

O pacote inclui o código e testes do servidor (`python tests/test_server.py`). Consulte `VALIDACAO.md` para o que foi verificado e os limites da validação.

## Atualização da versão 0.1.0

1. Execute BACKUP.bat na instalação atual e pare o servidor.
2. Extraia o pacote novo em outra pasta.
3. Copie a pasta `data` da instalação anterior para dentro da pasta nova, com o servidor parado. Mantenha a instalação anterior como reserva.
4. Execute INICIAR.bat na pasta nova. As contas, edições e pautas continuam disponíveis. Não é necessário cadastrar o administrador novamente.

Os caminhos antigos são convertidos em registros de vídeo quando a pauta é carregada. O nome do arquivo vira o título inicial e a antiga sinalização da pauta é usada nos vídeos já cadastrados. Confira e ajuste os títulos e sinalizações individuais. O TP agora mostra somente a retranca da pauta, sem o rótulo de um vídeo.

Para cadastrar DTV: entre como administrador → Equipe → Novo usuário → perfil **DTV · consulta às pautas e vídeos**. O DTV pode consultar todas as edições, textos, GCs e vídeos, e copiar os caminhos. O sistema continua sem reprodução ou transferência de arquivos: o computador do DTV precisa ter acesso às pastas compartilhadas para abrir os vídeos no Explorador ou no vMix.

## Novidades 0.1.2 — arquivos do Windows e Salvar vídeo

Em cada computador que vai selecionar vídeos ou abrir suas pastas:

1. Extraia o pacote numa pasta permanente. Tenha Python com Tkinter instalado (normalmente incluído no instalador padrão do Python para Windows).
2. Execute **INSTALAR-INTEGRACAO-WINDOWS.bat**. Não exige administrador: registra o protocolo `santtos-redacao` apenas para o usuário atual do Windows.
3. Continue usando o navegador no endereço do servidor da redação. Nos clientes, não é necessário iniciar outro servidor.
4. Ao clicar em **Adicionar vídeo**, permita a abertura de Santtos Redação no aviso do navegador. No primeiro uso, o componente pede autorização para se conectar ao endereço do servidor exibido. Em seguida abre o seletor nativo de arquivos.
5. Escolha o vídeo. O caminho completo e o nome entram no painel. Ajuste o título e a sinalização e clique em **Salvar vídeo**.

**Salvar vídeo** persiste aquele vídeo imediatamente, sem fechar a pauta e sem exigir Salvar pauta depois. Numa pauta nova, a primeira gravação cria também a pauta com os textos preenchidos. Em pauta existente, alterações nos demais textos continuam usando **Salvar pauta**. O rótulo no cartão informa se o vídeo está salvo. Remover vídeo apaga apenas o cadastro; nunca apaga o arquivo original.

O título de cada vídeo no espelho agora é clicável. Ao clicar, o componente abre o **Explorador de Arquivos com o vídeo selecionado**. O perfil DTV também pode usar essa ação. Se o arquivo não existir ou não estiver acessível naquele computador, aparece uma mensagem de erro.

Esta integração é para Windows (Explorador), não inclui instalação no Finder/macOS. Não abre o arquivo para reprodução. Usa solicitações temporárias e de uso único entre o navegador, o servidor e o componente local. Não mantém um serviço extra ouvindo portas no computador cliente.

Use caminhos compartilhados (`\\SERVIDOR\Videos\...`) para os arquivos que toda a equipe precisa acessar. Se selecionar um vídeo em `C:\...` de um repórter, esse caminho será local daquele computador e pode não existir no PC do DTV. O cadastro não copia o vídeo para a rede.

Se o seletor não abrir, verifique a instalação no PC atual e o aviso de abertura de aplicativo externo do navegador. Você ainda pode usar **Informar caminho manualmente**. Uma seleção expira em cinco minutos; se demorar mais, tente novamente.

Mantenha a pasta do componente no mesmo lugar após instalar. Ao mover/atualizar a pasta, execute novamente INSTALAR-INTEGRACAO-WINDOWS.bat. Para atualizar o servidor a partir de 0.1.0 ou 0.1.1, faça backup, pare-o e copie sua pasta `data` para a nova instalação. As tabelas adicionais são criadas automaticamente sem apagar cadastros.

A abertura real das janelas no Windows ainda precisa de ensaio no computador da emissora; o componente foi verificado por testes de protocolo e montagem de comandos neste ambiente Linux.

## Correção 0.1.3 — ordem do TP com a aba aberta

O servidor envia notificações de mudança da edição em uma conexão contínua. Tanto a janela do operador quanto a do apresentador escutam essas mudanças. Há também aviso imediato entre as abas do mesmo navegador e consulta periódica como contingência. As requisições de atualização expiram em oito segundos se travarem e podem ser tentadas novamente; uma falha de renderização não marca a revisão como já exibida.

Antes de iniciar a leitura, com a rolagem no topo, o TP acompanha a nova primeira pauta. Durante a leitura ou após deslocar o texto, a pauta atual e sua posição são preservadas enquanto a ordem ao redor dela muda. A proteção contra edição do texto em leitura permanece: essa alteração continua exigindo Aplicar alteração; reordenar não exige esse botão.

Para atualizar: faça backup e pare o servidor antigo. Extraia esta versão, copie para ela sua pasta `data` com o servidor parado e inicie pelo INICIAR.bat. Atualize as abas do espelho e do operador com Ctrl+F5 uma única vez. Feche a saída antiga do apresentador e abra-a novamente pelo botão Tela do apresentador, pois seu novo endereço identifica também a edição. Depois desta atualização inicial, não é necessário reabrir o TP para alterar a ordem.

Se usar a integração com o Explorador e mudar a pasta do aplicativo, execute novamente INSTALAR-INTEGRACAO-WINDOWS.bat.

Ensaio: deixe o TP aberto no topo, mova a terceira pauta para a primeira posição e confira a nova sequência. Depois, inicie a leitura e reordene uma pauta futura: a leitura atual deve continuar no mesmo ponto. Repita com a janela do apresentador visível e a do operador em outra aba.
