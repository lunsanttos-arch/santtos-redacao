# Santtos Redação 0.2.0 — piloto local

Primeira versão funcional para ensaio de redação e TP. Não foi validada no Windows e no equipamento de TP da emissora; faça um ensaio completo antes de usar no ar.

## Iniciar no Windows

1. Tenha Python 3.11 ou superior instalado. Não há pacotes adicionais para instalar.
2. Para instalar pelo Git, siga o README.md. Use uma pasta permanente, por exemplo `C:\SanttosRedacao`. Se instalar a partir de ZIP, extraia a pasta inteira antes de executar.
3. Abra `INICIAR.bat`. O navegador abrirá em `http://localhost:8790`.
4. Crie a conta de administrador no próprio computador servidor. Não existe senha padrão.
5. No botão **Equipe**, cadastre as demais pessoas e seus perfis.
6. Mantenha o terminal do servidor aberto. Fechá-lo interrompe as conexões. Para encerrar, pressione Ctrl+C.

Nos demais computadores da mesma rede, abra `http://IP-DO-SERVIDOR:8790`. Consulte o IPv4 do servidor com `ipconfig`. Se necessário, permita Python no Firewall do Windows apenas na rede privada da emissora. Use o endereço de rede, e não localhost, nos outros computadores. Este piloto usa HTTP na rede interna; não exponha a porta à internet. A configuração inicial do administrador só é permitida no próprio servidor.

## Fluxo do editor de vídeo

O perfil Editor entra somente no quadro dos editores. Ao abrir um cartão, consulta o roteiro e a pasta dos materiais sem alterá-los. Logo abaixo, seleciona o vídeo pronto na pasta dos materiais pelo botão **Abrir pasta e selecionar vídeo pronto** ou informa o caminho compartilhado, e confirma em **Enviar caminho do vídeo pronto**. O sistema salva o caminho, sem enviar ou copiar o arquivo. Na seção Adicionar vídeo, selecione o arquivo e confirme o envio do caminho. O campo é limpo após salvar para permitir adicionar outro vídeo; os caminhos enviados ficam listados abaixo. O editor não altera a pauta, aprovação, situação ou ordem do espelho.

## Preparar um programa

Os programas Jornal da Manhã, Ronda Popular, Raio X, Bom Dia Gurizada e Xeque-Mate são criados na primeira configuração, sem pautas de exemplo. É possível adicionar programas.

Selecione o programa → **Nova edição** → escolha data e nome. Duas edições na mesma data podem ter nomes diferentes. Programas e edições ficam separados, inclusive se usados ao mesmo tempo.

Em **Nova pauta**, preencha retranca, responsável, duração, TP e GC; informe a pasta dos materiais e o roteiro. Depois de criada a pauta, o editor adiciona os vídeos prontos com título, caminho e sinalização própria. A duração usa `mm:ss`; 90 minutos são `90:00`. O tempo é informado manualmente; a duração do arquivo de vídeo não é medida automaticamente. O painel Tempo ao vivo mede o realizado por programa, pauta e bloco quando a produção inicia o cronômetro.

ILUSTRA, VT, BOLETIM e VV são sinalizações de cada vídeo. Uma pauta pode ter vários vídeos com sinalizações diferentes. Cada cartão do painel contém título, sinalização e caminho, além de Salvar vídeo, Copiar caminho e Remover vídeo. O espelho mostra os títulos e as sinalizações para o operador. Vinhetas, comerciais e chamadas também podem ser sinalizados por vídeo. Intervalos e outros itens sem vídeo podem ser criados como pautas com título e texto próprios. Não há comando de câmera ou corte.

Cada pauta tem um conjunto de GC: título/identificação, texto secundário e texto principal. Os dois últimos compõem a prévia de duas linhas. A prévia é ilustrativa; não reproduz o template gráfico do vMix.

Os vídeos ficam nas pastas existentes. Prefira caminhos compartilhados, como `\\SERVIDOR\Videos\Ronda\materia.mp4`. Um caminho `C:\...` de um repórter não identifica o mesmo arquivo nos demais computadores. Não há upload, verificação de existência, player, cópia automática nem carregamento no vMix nesta versão.

## Equipe e permissões

| Perfil | Pautas | Reordenar | No ar / horário | Aprovar | Contas |
|---|---|---|---|---|---|
| Repórter | Cria e edita as próprias | Não | Não | Não | Não |
| Produtor | Cria, edita e remove todas | Não | Sim | Sim | Não |
| Editor | Consulta roteiro e pasta; cadastra vídeos finais | Não | Não | Não | Não |
| Diretor | Cria, edita e remove todas | Sim | Sim | Sim | Não |
| DTV | Consulta somente vídeos prontos e texto do TP | Não | Não | Não | Não |
| Administrador | Tudo | Sim | Sim | Sim | Sim |

Todos os usuários autenticados podem ler os programas e abrir o TP. O produtor é o operador previsto, mas o acesso ao TP não é restrito ao perfil produtor. As permissões são globais; restrição de equipe por programa ainda não está implementada. O campo responsável é informativo: alterar o nome não transfere a propriedade da pauta.

A aprovação vem **desligada**, respeitando o fluxo atual. Em **Configurar programa**, pode-se ativá-la. Nesse caso, apenas pautas aprovadas entram no TP e na exportação de GCs ou podem ser marcadas no ar. Uma alteração feita por repórter retira a aprovação. Diretor, produtor e administrador podem aprovar. Use **Solicitar pauta** para criar uma pauta atribuída à conta do responsável, com prazo e orientações. Produtor, diretor e administrador podem solicitar. O responsável pode editar essa pauta; os demais repórteres apenas consultam. **Minhas pautas** filtra a edição pelas pautas atribuídas à sua conta.

## Reordenar e trabalhar em equipe

Diretor e administrador arrastam pela alça à esquerda ou usam as setas. TP, GC e caminhos continuam vinculados à pauta. Os horários previstos são recalculados a partir do início da edição e das durações informadas.

A tela consulta o servidor a cada 1,5 segundo. O TP recebe avisos contínuos do servidor sobre alterações e mantém uma consulta a cada segundo como contingência. Não é edição colaborativa letra a letra. Se alguém salvar outra alteração na edição enquanto seu formulário estiver aberto, seu texto permanece na tela e o salvamento é bloqueado para evitar sobreposição. Copie seu rascunho, feche, recarregue, confira a versão atual e reaplique as alterações.

**Histórico** registra a versão anterior a cada alteração da edição, autor e horário. As últimas 100 operações são exibidas. Diretor e administrador podem restaurar. Restauração é bloqueada enquanto há uma pauta marcada no ar. O TP marca automaticamente a pauta no marcador de leitura como **No ar**. Ao avançar, a anterior passa a **Exibida**. Ao chegar ao final da última pauta (ou clicar em próxima quando ela é a última), ela também passa a Exibida. A tela projetada acompanha o operador sem repetir os envios. Essa marcação não dispara vMix, vídeo ou GC. Os controles manuais do espelho continuam disponíveis para produção e direção.

## Operar o TP

1. Na edição, clique em **Abrir TP**.
2. O produtor controla iniciar/pausar, velocidade, fonte, seleção de pauta e anterior/próxima. O tamanho da fonte é um slider de 24 a 100 px e atualiza a saída do apresentador enquanto é arrastado.
3. Clique em **Detectar monitores**, escolha o monitor no seletor e clique em **Projetar TP**. Permita pop-ups e, se solicitado, acesso aos monitores. A janela é posicionada no monitor escolhido; dê dois cliques nela para tela cheia. Se o navegador não oferecer detecção de telas (caso comum ao acessar por IP em HTTP), o sistema usa a integração do Windows instalada no computador do produtor.
4. Marque espelhar H ou V no controle, conforme o monitor/vidro. O espelhamento afeta a tela do apresentador; o produtor continua lendo normalmente.
5. Espaço inicia/pausa quando o foco não está em um botão ou campo; ↑ e ↓ mudam a velocidade. O mouse pode reposicionar o texto.

A saída do apresentador acompanha o operador **no mesmo navegador e computador**. Não há controle remoto entre computadores nem integração com pedal/controlador dedicada nesta versão. Cada janela de operador tem sua própria saída, sem misturar edições simultâneas.

O TP apresenta o texto das pautas continuamente na ordem do espelho. A pauta que cruza o marcador de leitura é preservada ao atualizar a ordem. Se esse texto for editado, removido, derrubado ou perder aprovação, o operador recebe aviso e o trecho atual permanece até aplicar a alteração ou avançar. **Aplicar alteração** pausa a rolagem; confira a posição antes de continuar. Alterações em pautas futuras entram automaticamente. Pauta sem texto mostra um aviso, inclusive intervalos e vinhetas.

Se o servidor cair, o texto já carregado continua rolando e aparece aviso de desconexão. Não feche nem recarregue a página: esta contingência funciona apenas na página já aberta, não é um modo offline permanente. Minimize a possibilidade de suspensão do computador, de abas inativas e de economia de energia durante o ensaio. Valide a suavidade no monitor real.

## Exportar GCs

**Exportar GCs** baixa um CSV UTF-8, com cabeçalho, na ordem do espelho:

| Coluna | Cabeçalho | Uso |
|---|---|---|
| A / 1 | titulo | Título / identificação |
| B / 2 | texto_secundario | Texto secundário |
| C / 3 | texto_principal | Texto principal |

Pautas derrubadas ou com GC totalmente vazio são omitidas. Se a aprovação estiver ativada, pautas pendentes também são omitidas. Textos que poderiam virar fórmulas recebem apóstrofo de proteção na exportação.

Para integração direta, abra **UTC vMix · JSON** na edição desejada como administrador, diretor ou produtor. Confira programa, data e quantidade de GCs; a janela mostra todos os textos e o motivo de cada exclusão. Escolha a edição e clique em **Usar esta edição no UTC**. Copie a URL fixa do programa para configurar o UTC uma única vez. Nos próximos dias, troque somente a edição nessa janela do Santtos. No UTC de 23/03/2023 use JSON Data, JSONPath `$.rows[*]`, Group By `1` e Table marcado.

A URL padrão entrega cada GC como `título|secundário|principal`: são três destinos em Title Mapping, nessa ordem. Se seu template tiver apenas Headline e Description, use **Copiar URL · 2 campos**: o título fica como identificação da lista e os textos são enviados primeiro a Description.Text (secundário) e depois a Headline.Text (principal). No widget fonte **JSON Data**, deixe **Title Mapping vazio** para não sobrescrever a seleção da lista. A fonte só atualiza textos; colocar o GC no ar continua sob controle do operador no UTC/vMix.

A fonte e a URL são vinculadas ao programa. Todos os GCs elegíveis da edição escolhida são incluídos. Abrir outra edição no navegador não troca a fonte: use **Usar esta edição no UTC** para efetivar a mudança, sem alterar a URL. Na demonstração, a edição Ensaio da data inicial possui seis GCs; a edição do dia seguinte contém apenas ESPORTE. Use a conferência de GCs para verificar a fonte correta.

Google Sheets, Apps Script, publicação e sincronização automática com planilhas foram removidos. A atualização não apaga os GCs, as pautas nem configurações antigas já existentes no banco; essas configurações não são mais usadas. O CSV permanece disponível. Veja [o passo a passo do UTC](integracoes/UTC-VMIX.md).

## Dados e backup

Os dados ficam em `data/redacao.sqlite3`, ao lado do servidor, e persistem após fechar o programa. Não apague a pasta `data` ao atualizar. O sistema cria a pasta quando inicia.

Execute `BACKUP.bat` para gerar uma cópia consistente em `backups`, mesmo com o servidor funcionando. Copie os backups para outro disco. Eles contêm textos da redação e contas; controle seu acesso.

Para restaurar: pare o servidor, preserve uma cópia da pasta `data` atual, substitua `redacao.sqlite3` pelo backup escolhido e retire eventuais arquivos `redacao.sqlite3-wal` e `redacao.sqlite3-shm` antigos **somente com o servidor parado**. Reinicie. Todos os dados da edição atual posteriores ao backup serão substituídos.

## Próximas etapas propostas

- Ensaio com um espelho real, usando a movimentação de pautas durante a leitura.
- Ensaiar a fonte JSON com o UTC/vMix e os títulos reais da emissora.
- Templates de GC por programa e campos exigidos por cada template.
- Regras de equipe por programa e edição durante o ao vivo.
- Empacotamento Windows sem dependência de uma instalação separada de Python, após validar o piloto.

O pacote inclui o código e testes do servidor (`python tests/test_server.py`). Consulte `VALIDACAO.md` para o que foi verificado e os limites da validação.

## Atualização da versão 0.1.0

1. Execute BACKUP.bat na instalação atual e pare o servidor.
2. Extraia o pacote novo em outra pasta.
3. Copie a pasta `data` da instalação anterior para dentro da pasta nova, com o servidor parado. Mantenha a instalação anterior como reserva.
4. Execute INICIAR.bat na pasta nova. As contas, edições e pautas continuam disponíveis. Não é necessário cadastrar o administrador novamente.

Os caminhos antigos são convertidos em registros de vídeo quando a pauta é carregada. O nome do arquivo vira o título inicial e a antiga sinalização da pauta é usada nos vídeos já cadastrados. Confira e ajuste os títulos e sinalizações individuais. O TP agora mostra somente a retranca da pauta, sem o rótulo de um vídeo.

Para cadastrar DTV: entre como administrador → Equipe → Novo usuário → perfil **DTV · vídeos prontos e texto do TP**. O DTV pode operar o TP, que atualiza automaticamente No ar e Exibida sem permitir editar o conteúdo da pauta. O DTV escolhe programa e edição e vê somente os vídeos prontos e o texto do TP, com botão para abrir o TP e mostrar cada vídeo no Windows. Roteiro, pasta dos materiais, GCs, observações e histórico não são disponibilizados a esse perfil. O sistema continua sem reprodução ou transferência de arquivos: o computador do DTV precisa ter acesso às pastas compartilhadas para abrir os vídeos no Explorador ou no vMix.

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

## Situação, solicitações e pautas fixas — 0.2.0

O seletor **Situação** fica em cada linha do espelho. Produtor, diretor e administrador podem usar todos os estados. O repórter responsável pode alternar entre Em produção, Falta vídeo e Pronta enquanto a pauta estiver nessa fase. DTV continua com acesso de consulta.

- **Próximo dia** duplica a pauta para o dia seguinte à data da edição, no mesmo programa e com o mesmo nome de edição. Se a edição não existir, ela é criada com o modelo padrão do programa, quando houver. A original permanece identificada como Próximo dia e sai do TP, dos GCs e do tempo previsto de hoje. A cópia tem outro ID, preserva conteúdo, responsável e caminhos, começa Em produção e sem aprovação. Marcar a mesma pauta novamente não cria cópias adicionais. As cópias são independentes; retornar a original à produção não remove a cópia.
- **No ar** mantém apenas uma pauta marcada. A anterior passa a Exibida. Encerrar no ar também marca a pauta como Exibida.
- **Derrubada** mantém a pauta cadastrada, mas retira sua duração do total previsto e a exclui do TP e dos GCs. Se ela estiver em leitura, o trecho atual permanece protegido até o operador aplicar a alteração ou avançar. Para voltar ao ar, retorne primeiro a pauta a outro estado.
- Os estados são operacionais e manuais. Pronta não confirma acesso ao arquivo do vídeo nem substitui a aprovação opcional.

Em **Solicitar pauta**, preencha retranca, responsável, prazo e orientações. O pedido entra diretamente no espelho, atribuído à conta escolhida. A origem e o prazo aparecem ao abrir a pauta. Não há envio de notificações externas.

Para criar pautas fixas:

1. Monte as pautas recorrentes da edição (abertura, chamada, intervalo, encerramento etc.).
2. Abra cada uma, marque **Pauta fixa** e salve.
3. Abra **Modelos / pautas fixas**, dê um nome ao modelo e salve. Por padrão, entram apenas as pautas fixas; é possível incluir todas. Os caminhos dos vídeos só são copiados se marcar essa opção.
4. Marque o modelo como padrão para aparecer selecionado nas próximas edições do programa.
5. Em **Nova edição**, escolha o modelo ou Sem modelo.

As pautas criadas a partir de modelos recebem IDs novos, sem marcação no ar, sem aprovação e com situação Em produção. Seus textos, GCs, durações e responsáveis são copiados. Editar uma edição não altera as outras nem o modelo. Salvar um modelo com o mesmo nome o substitui para as próximas edições.

A atualização cria as tabelas novas automaticamente e preserva as pautas existentes. Na primeira leitura, pautas antigas recebem Em produção; a pauta marcada no ar mantém No ar.

Verificação adicional do TP: `node tests/test_tp_status.cjs` cobre marcação automática, conclusão da última pauta, repetição após conflito de revisão e ausência de envios pela tela projetada.

## Edição de vídeo e alertas de alterações

No cartão e no espelho, a etapa do vídeo aparece separada da situação editorial da pauta: **Aguardando material**, **Editando** ou **Vídeo pronto**. O editor escolhe a etapa na tela do cartão e clica em **Salvar etapa**. Enviar um vídeo conclui a etapa como Vídeo pronto quando não há uma alteração pendente de conferência.

Quando o conteúdo da pauta (roteiro, pasta, texto, responsável ou duração) muda após o início da edição, editor e produção veem o aviso. A tela do editor atualiza o roteiro para consulta e preserva o caminho de vídeo que ele ainda está preenchendo. O editor deve ler e clicar em **Conferi a alteração do roteiro/material**; depois pode concluir a edição. Uma nova alteração exige nova conferência. Se a etapa já era Vídeo pronto, ela volta a Editando. Alterar apenas a situação No ar/Exibida não dispara esse aviso.

## Pendências antes do programa

O painel de pendências e os cartões mostram falta de roteiro, pasta dos materiais, vídeo pronto e texto de TP, além de edição incompleta ou pauta alterada. Abra o painel para ver as pautas e clicar no título. Na pauta, desmarque **Esta pauta exige vídeo** e/ou **Esta pauta exige texto de TP** para intervalos ou itens que não usam esses conteúdos. A dispensa de vídeo também dispensa roteiro e pasta de material nessa lista. Pautas exibidas, derrubadas ou adiadas não entram nas pendências do programa atual. Os avisos orientam a conferência; não impedem a operação do TP.

## Blocos do espelho

Direção e administração usam **Adicionar bloco** e o seletor de bloco em cada pauta para separar abertura, matérias, intervalos e encerramento. Os cabeçalhos mostram o previsto e o realizado de cada bloco. É possível renomear, ordenar e remover blocos vazios; antes de remover um bloco ocupado, mova suas pautas. Dentro de cada bloco, as alças e setas continuam organizando a sequência. O TP segue essa ordem. Os modelos preservam a estrutura dos blocos; as pautas antigas recebem Bloco 1 automaticamente, sem perda de conteúdo.

## Tempo ao vivo

Produção, direção e administração controlam **Iniciar programa**, **Pausar cronômetro**, **Retomar** e **Encerrar medição**. Inicie na entrada real do programa; apenas abrir o TP não inicia a medição. As mudanças No ar/Exibida do TP passam a dividir o tempo realizado entre as pautas e seus blocos. O painel compara realizado e previsto, mostra o tempo disponível até o limite da edição e estima quanto o fechamento ficará acima ou abaixo do previsto.

Pausas não entram na contagem. O tempo é calculado e guardado no servidor; recarregar o navegador não reinicia a medição. Reiniciar medição apaga somente os tempos daquela edição, exige pausa/encerramento e confirmação. Encerrar medição para a contagem; a situação da pauta continua seguindo o TP. Restaurar conteúdo do histórico preserva a medição atual. Novas edições/modelos não herdam o cronômetro de outro programa.

Verificações adicionais: `python tests/test_workflow.py` (relógio determinístico, etapas, pendências e blocos).
