# REG-03 — Catálogo de classificação normativa

Issue [LexFlow #3](https://github.com/DevComputaria/LexFlow/issues/3).
Depende do texto corrigido em REG-01 e da proveniência versionada no
BACEN Navigator REG-02. Este catálogo é **rascunho revisável**, não uma
interpretação jurídica aprovada, prova de atomicidade ou conformidade OMG
SBVR. A formalização de vocabulário, fatos, quantificadores e operadores
continua na REG-04/05.

## Escopo

| Medida | RC 16 | RC 17 |
| --- | ---: | ---: |
| Capítulos | 8 | 7 |
| Artigos | 25 | 14 |
| Cláusulas textuais classificadas | 173 | 47 |
| IDs SBVR legados relacionados | 81 | 36 |
| Domínios temáticos | 23 | 11 |
| Candidatos de regra / escopo deôntico | 165 | 35 |
| Decomposições específicas (já incluídas nos candidatos) | 24 | 7 |
| Questões legadas | 10 | 9 |
| Novas questões candidatas | 6 | 4 |

Os 200 candidatos incluem 150 candidatos de folha, 34 candidatos compostos
e 16 escopos de grupo: **não são 200 regras atômicas validadas**. Os 31
componentes decompondo cláusulas específicas têm ligação ao candidato pai;
não contar os dois como obrigações adicionais independentes. Um fragmento
pode conter várias proposições e precisa de revisão de atomicidade. Definições,
escopo, efeitos, exceções e condições são preservados como cláusulas, não
convertidos artificialmente em obrigações. Os 117 YAML SBVR e textos
originais permanecem intactos.

## Estrutura do catálogo

- `inputs/rcNN-clauses.psv`: anotações editoriais explícitas por fragmento
  (sujeito, ação, objeto, condição textual, tipo e domínio). Domínio de
  artigo e domínio específico são eixos separados da modalidade.
- `inputs/rcNN-source-lock.json`: revisão exata e SHA do manifesto Navigator,
  identidade/revisão do snapshot, locators, pai, capítulo e SHA de cada
  fragmento; crosswalk histórico do PRD as Code PR #8 para os 117 IDs.
- `inputs/rcNN-relations.psv`: relações interpretativas explicitamente
  revisáveis (exceção, dependência, extensão, condição etc.).
- `inputs/rcNN-atoms.psv`: separações específicas de cláusulas compostas
  (incluindo distinção entre incluir uma cláusula contratual e sua vedação
  interna, SCR, propriedades de segurança, domínio e plano de adequação).
- `inputs/rcNN-ambiguities.psv`: perguntas, duas alternativas para avaliação
  (não aprovadas), impacto e referências adicionais.
- `catalogs/rcNN-normative-catalog.yaml`: saída YAML determinística, validada
  pelo schema `catalog.schema.json`.

### Classificação e semântica

`clauses` contém a unidade textual e sua estrutura. `ruleCandidates`
contém proposições de trabalho com modalidade, sujeito, ação, objeto,
condições/exceções referenciadas e escopo; os campos são rascunho, não
predicados formais. `sourceModalities` conserva o rótulo legado, que pode
diferir de uma definição ou cláusula de escopo. `modalScope` marca o
caput introdutório sem lhe atribuir uma obrigação independente.
`surfaceConnectiveAfter` preserva conectivo de superfície quando presente,
sem inferir operador lógico. `relations` preserva a relação analisada,
sempre pendente de revisão. Exemplos: exceção do art. 6 da RC16 abrange
somente II–V; art. 3 §1 da RC17 tem condições separadas; art. 8 caput da
RC17 tem composição pendente A-11. A vedação contratual do art. 8 XI/XIV/XV
RC16 é candidata embutida na obrigação de inclusão contratual, não uma
obrigação autônoma adicional.

### Ambiguidades

As 19 questões de origem foram preservadas com ocorrências, descrição e
IDs legados; 10 candidatas adicionais foram registradas. Todas possuem
referência, pergunta, alternativas de avaliação, impacto e papel de
revisão (Compliance/Jurídico e Produto). O revisor individual permanece
nulo até designação. A resolução é nula e a revisão está bloqueante;
nenhuma alternativa se torna automaticamente norma ou critério de aprovação.

## Consultar via REST

Após iniciar MCP Server localmente, use os endpoints somente leitura:

```sh
curl http://localhost:3001/api/taxonomia/normativa
curl http://localhost:3001/api/taxonomia/normativa/bcb-rc-16
curl http://localhost:3001/api/taxonomia/normativa/bcb-rc-16/art-8-inc-XIV
curl http://localhost:3001/api/taxonomia/normativa/bcb-rc-17/art-8-inc-I
```

O último segmento é o locator do Navigator. A resposta inclui a fonte
fixada e as condições, candidatos, ambiguidades e relações do fragmento.
Catálogos desconhecidos retornam 404; indisponibilidade retorna 503. Os
endpoints e YAML existentes de regras não são alterados. Não foi adicionado
um novo mecanismo de aprovação ou decisão. O transporte MCP SSE continua
como pendência independente REG-08, não é validado por esse endpoint.

## Regenerar e testar

```sh
python -m pip install -r requirements-normative.txt
python scripts/build_normative_catalog.py
python scripts/build_normative_catalog.py --check
python -m unittest discover -s tests -v
(cd mcp-server && npm ci && npm run build && npm test)
```

Para rever os pins, usar os clones Git com as revisões disponíveis:

```sh
python scripts/build_normative_catalog.py --check \
  --navigator ../bacen-navigator --prd ../prd-as-code
```

A verificação remota não é necessária para CI offline: o lock inclui os
digests esperados, e o texto LexFlow é verificado contra todos. O comando
opcional verifica também metadados e manifesto exatos do commit Navigator
e crosswalk histórico do PRD. Nova revisão da fonte exige revisão explícita
do lock e das anotações. O gate identifica cobertura, alteração de hash,
relações inválidas, perda de perguntas e promoção indevida. Não comprova
interpretação da lei ou atomicidade semântica; continuar REG-04/05.
