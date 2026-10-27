# UTC vMix de 23/03/2023 — JSON Data

1. Atualize o Santtos, reinicie o servidor e pressione Ctrl+F5 no navegador.
2. Entre como administrador, diretor ou produtor. Abra uma edição de TESTE.
3. Clique em **UTC vMix · JSON** e em **Ativar fonte JSON**. Copie a URL.
4. No UTC, adicione uma fonte **JSON Data** com essa URL. Use:
   - JSONPath: `$.rows[*]`
   - Group By: `1`
   - Colunas, nesta ordem: `titulo`, `texto_secundario`, `texto_principal`.
5. Associe as colunas aos campos do título usado no vMix e configure a atualização
   periódica da fonte no UTC. A nomenclatura dos campos do título depende do seu
   template no vMix.
6. Confira acentos, aspas, campos vazios, troca de ordem e remoção de uma pauta.
   Retire todos os GCs e confira também que o UTC limpa a seleção anterior.

Abra o Santtos pelo IP/nome do servidor acessível pelo computador do UTC antes
de copiar a URL. `localhost` só serve quando UTC e Santtos estão no mesmo PC.
A porta padrão é 8790; a rede e o firewall precisam permitir acesso a ela.

Exemplo de resposta:

```json
{"rows":[{"titulo":"ENTREVISTA","texto_secundario":"Porto Alegre","texto_principal":"Nome do entrevistado"}]}
```

Não há linha de cabeçalho dentro de rows. Quando não há GCs elegíveis, a resposta
é `{"rows":[]}`. Os textos JSON são preservados literalmente, sem a proteção
contra fórmulas usada exclusivamente na exportação de planilhas.

A URL fica vinculada à edição escolhida. Abrir outra edição na tela não muda a
fonte. Cada leitura reflete os GCs salvos e sua ordem atual no espelho; não é
necessário publicar no Sheets. Pautas derrubadas, adiadas e sem GC ficam fora.
Se o programa exigir aprovação, pautas não aprovadas ficam fora também.
A leitura não muda revisão, situação, cronômetro, TP ou estado No ar.

A URL contém uma chave que permite ler somente os três campos de GC, sem sessão
de usuário. Ela não concede acesso a roteiro, TP, vídeos ou notas. Trate-a como
uma credencial de leitura na rede interna. **Renovar chave** invalida a URL antiga;
atualize a fonte no UTC. **Desativar fonte** revoga o acesso imediatamente.
As chaves persistem no banco e acompanham seu backup.

CSV e Google Sheets continuam disponíveis com seus fluxos atuais.

## Validação

Os testes HTTP em `python tests/test_server.py` incluem acesso sem sessão,
permissões de configuração, proteção de escrita, persistência, revogação,
isolamento entre edições, aprovação, atualização de conteúdo e ordem, filtros,
campos vazios e preservação literal dos textos.

A validação automatizada roda no GitHub Actions (workflow Checks), incluindo
53 contratos HTTP/SQLite, dos quais três cobrem a fonte UTC, além das suítes
existentes de workflow, Sheets, desktop, demonstração e JavaScript.
A conexão com o UTC/vMix real ainda exige ensaio no equipamento da emissora.
