# UTC vMix de 23/03/2023 — JSON Data

1. Atualize o Santtos, reinicie o servidor e pressione Ctrl+F5 no navegador.
2. Entre como administrador, diretor ou produtor. Abra a edição desejada e clique
   em **UTC vMix · JSON**. Confira **programa, data e quantidade de GCs**.
3. Abra **Conferir GCs enviados** para ver todos os textos. **Pautas fora da fonte**
   explica cada exclusão. Use **Conferir novamente** depois de salvar alterações.
4. Escolha a edição e clique em **Usar esta edição no UTC**. A URL é fixa para
   o programa: configure no UTC uma única vez. Para um template com três campos,
   copie a URL padrão. Nos próximos dias, use o seletor do Santtos para trocar a
   edição que alimenta a fonte, sem trocar a URL no UTC.
5. No UTC, use JSON Data com a URL, JSONPath **`$.rows[*]`**, Group By **`1`**.
   Na lista, marque **Table**, Data Source **JSON Data**, Property **Data**.
6. Nas propriedades do widget **JSON Data**, deixe **Title Mapping vazio**.
   Nas propriedades da **lista de GCs**, crie três linhas de **Title Mapping**, na ordem: campo de título, campo de
   secundário, campo de principal. Os nomes dos campos dependem do template.

**Show Rows** deve exibir uma linha por GC, neste formato:

```text
EDUCAÇÃO|Projeto de leitura|Escola ganha biblioteca renovada
SAÚDE|Atendimento à comunidade|Unidade amplia horários
```

O JSON contém strings, não objetos nem uma linha de cabeçalho:

```json
{"rows":["EDUCAÇÃO|Projeto de leitura|Escola ganha biblioteca renovada","SAÚDE|Atendimento à comunidade|Unidade amplia horários"]}
```

## Seu template tem somente Headline e Description?

No diálogo do Santtos, abra **Meu título do vMix só tem Headline e Description**
e clique em **Copiar URL · 2 campos**. Use essa URL no lugar da padrão. Ela tem
`&layout=two` ao final. Mantenha JSONPath `$.rows[*]` e Group By `1`.

No **Title Mapping**, configure exatamente dois destinos, nessa ordem:

1. **Description.Text**: recebe o secundário.
2. **Headline.Text**: recebe o principal.

A identificação/título aparece na lista do UTC como tag, sem ocupar um dos
campos de texto do vMix. Exemplo recebido por essa fonte:

```text
Projeto de leitura~EDUCAÇÃO|Escola ganha biblioteca renovada
```

Se o título também precisar aparecer no ar como terceiro texto independente,
o template do vMix precisa ter esse terceiro campo; use a fonte padrão.

## Só carregou um GC?

Compare a quantidade em **Conferir GCs enviados** com **Loaded N row(s)** no UTC.
Todos os GCs elegíveis da edição são enviados; não há limite de um GC.
Cada pauta tem um conjunto de título, secundário e principal.
A URL não seleciona o dia automaticamente: a edição ativa é a escolhida no Santtos.
Criar ou consultar uma edição não muda a fonte; clique em **Usar esta edição no UTC**.

- Confirme programa/data/edição da fonte no Santtos. Escolha a edição desejada e
  clique em **Usar esta edição no UTC**. A URL permanece idêntica.
- Na demonstração, a edição Ensaio da data inicial tem **seis GCs**. O intervalo
  não tem GC; a pauta de esporte foi adiada. A edição do dia seguinte contém
  **somente ESPORTE**. São edições diferentes, com quantidades diferentes, que podem alimentar a mesma URL fixa do programa.
- Confira as exclusões: derrubada, próximo dia, aprovação pendente ou GC vazio.
  Pendências de vídeo, roteiro e TP não excluem um GC preenchido.
- Salve os textos, volte a `$.rows[*]` e Group By `1` e atualize a fonte no UTC.
  O JSONPath temporário que selecionava dois campos de objetos não serve mais.

## Rede, textos e acesso

Abra o Santtos pelo IP/nome do servidor acessível pelo computador do UTC antes
de copiar a URL. `localhost` só serve quando UTC e Santtos estão no mesmo PC.
A porta padrão é 8790; a rede e o firewall precisam permitir acesso a ela.

A leitura acompanha os GCs salvos da edição enviada ao UTC, na ordem do espelho.
Escolher uma nova edição altera a fonte do programa mantendo a mesma chave.
Uma fonte ativa sem edição retorna uma lista vazia. Renomear o programa não muda a URL.
Não muda revisão, situação, cronômetro, TP ou No ar. Fonte vazia: `{"rows":[]}`.
Configure a atualização periódica no UTC e ensaie remoção de linhas e fonte vazia
antes de operar ao vivo. A versão de 2023 pode manter dados em cache após erro de
conexão/revogação; desativar a fonte não tira automaticamente do ar um GC já carregado.

O UTC divide as colunas com `|` e usa `~` para tags. Na saída, `|` literal vira `¦`,
`~` é duplicado para preservar o caractere visível e quebras de linha viram espaços.
Esses ajustes não alteram o texto salvo na pauta. Acentos, aspas e sinais de fórmula
são preservados; a proteção contra fórmulas continua exclusiva do CSV.

A URL contém chave de leitura somente dos GCs. **Renovar chave** invalida a antiga;
atualize todas as fontes no UTC. **Desativar fonte** revoga a leitura. Não divulgue
a URL fora da operação. As chaves e a edição selecionada persistem no banco e acompanham o backup.
Desativar e reativar mantém a URL; apenas **Renovar chave** troca o endereço.

Na atualização das fontes antigas por edição, todas as URLs antigas do mesmo
programa continuam como atalhos para a fonte fixa desse programa. A edição
inicial é a da fonte criada mais recentemente. Confira a edição no Santtos e
altere-a se necessário. Não é preciso reconfigurar o UTC. Renovar a chave revoga
também esses atalhos antigos; a migração não os recria na próxima inicialização.

Google Sheets e Apps Script foram removidos; o CSV permanece disponível.

## Referência de compatibilidade

O provedor JSON do UTC de 2023 converte cada token selecionado em string. O
conversor da tabela separa os destinos por `|` e remove tags depois de `~`.
Referências do código público anterior a 23/03/2023:
[JsonDataProvider](https://github.com/elgarf/vMixUTC/blob/7c582f986110aa70062b9402209cc52bac92f2e0/JsonDataProvider/JsonDataProvider.cs),
[StringsToStringConverter](https://github.com/elgarf/vMixUTC/blob/7c582f986110aa70062b9402209cc52bac92f2e0/vMixController/Converters/StringsToStringConverter.cs).

Testes automatizados validam HTTP/SQLite e o formato consumido pelo UTC. A operação
com o programa Windows e o vMix reais ainda exige ensaio na emissora.
