# Changelog

## REG-25A — revisão técnica RC16 e RC17

- Recibos imutáveis, importação de 27 propostas, export JSON e grafo PROV-O; sem promoção jurídica.
- Verificação de schema, fontes, alternativas, escopo, digests e testes negativos.


## Não publicado — REG-01 (31/12/2026)

Referência: [LexFlow #2](https://github.com/DevComputaria/LexFlow/issues/2),
[roadmap #1](https://github.com/DevComputaria/LexFlow/issues/1).

### Corrigido
- RC 16: retirada de assinatura, exposição de motivos e publicação do caput do art. 25. Metadados finais mantidos separados. Ementa/observação preservam grafia da transcrição.
- RC 17: regeneração da estrutura a partir do original com acentos, marcadores, pontuação e todos os oito conectivos finais antes omitidos (arts. 1, 3, 7, 8, 9 e 10), sem inferir interpretação da conjunção.
- Geradores portáveis, executáveis de qualquer diretório, compartilhando parser e formato plano anterior. Modo `--check` não modifica arquivos.
- Atualização do dataset gerado do Preview UI; correção das contagens do README: 39 artigos, 220 fragmentos e 117 regras.

### Verificação
- Parser rejeita inventário alterado, IDs duplicados, fragmentos órfãos, metadados ausentes e dispositivos rotulados após assinatura.
- Regressão dos 220 textos e dos IDs estáveis anteriores; perda de conectivo, arquivo gerado desatualizado, fragmento ausente e identidade de snapshot incorreta detectados.
- Comparação independente com respostas da API pública do BCB em 31/12/2026: 173/173 e 47/47 textos rotulados correspondentes, sem normalizar pontuação, acentos ou conectivos.
- Dataset estático validado contra os JSON fonte e os 117 IDs YAML. Workflow de fidelidade offline, somente leitura no GitHub; build e testes do MCP Server e Preview UI executados localmente.

### Resultados e limitações de teste
- 9 testes de fidelidade Python, 54 testes MCP e 12 testes Preview UI passaram; builds de produção e typecheck UI aprovados. API REST em execução retornou estruturas JSON exatas e 81/36 regras.
- Teste real do handshake MCP SSE falhou com HTTP 400 (`stream is not readable`), inclusive em reprodução isolada no commit base anterior à REG-01. O código MCP não foi modificado; problema separado [REG-08 / LexFlow #5](https://github.com/DevComputaria/LexFlow/issues/5). Não afirmar que o transporte MCP está validado.

### Compatibilidade e limites
- Nenhum YAML SBVR ou Markdown de texto original modificado. Os 117 IDs de regra e 220 locators permanecem estáveis; os textos/hashes RC17 e art. 25 RC16 mudam intencionalmente.
- PRD as Code deve continuar usando os commits já fixados até REG-06; refixar revisões após novos incrementos, não alterar hashes históricos.
- Nenhum parecer jurídico, revisão de modalidades, formalização semântica, aprovação de ambiguidades ou alteração no BACEN Navigator neste incremento. REG-02 a REG-07 permanecem no backlog.

## Não publicado — REG-03 (31/12/2026)

Referência: [LexFlow #3](https://github.com/DevComputaria/LexFlow/issues/3).

- Catálogo YAML `lexflow-normative-catalog/v1`: 220 cláusulas de 39 artigos
  e 15 capítulos, com classificação de dispositivo, domínio/tema, sujeito,
  ação, objeto, condição, modalidade distinta do rótulo legado, fonte e
  hierarquia de fragmentos. 117 IDs de regra legados preservados.
- 200 candidatos de regra/escopo deôntico, incluindo 31 componentes de
  decomposição específica. Grupos e compostos permanecem revisáveis;
  candidatos de folha não equivalem a atomicidade provada. Relações
  explícitas de exceção, condição e escopo, conectivos literais sem inferência.
- 19 ambiguidades legadas preservadas, mais 10 candidatas de revisão;
  alternativas, impacto, referências e papel de revisão. Todas pendentes,
  sem conclusão jurídica ou revisor individual designado.
- Locks fixados à REG-02 Navigator e crosswalk histórico PRD PR #8.
  Confrontados 220 hashes, metadados e hierarquia com o manifesto fixado;
  verificados manifestos publicados no Pages e ambos os snapshots.
- REST somente leitura para listar catálogos e consultar cláusulas/candidatos/
  ambiguidades, com validação de IDs e catálogo ausente. Schema e gate CI
  offline, build/consulta REST e testes de mutação.
- Nenhuma alteração nos 117 YAML legados, texto original ou pins PRD.
  Formalização SBVR, evolução do perfil PRD e transporte MCP SSE seguem
  em REG-04/05/08 respectivamente. Não há declaração de conformidade.

## Não publicado — REG-04 (31/12/2026)

Referência: [LexFlow #4](https://github.com/DevComputaria/LexFlow/issues/4).

- Perfil local de intercâmbio `lexflow-sbvr-draft/v1` (não certificação OMG),
  vocabulário tipado e papéis de fatos: 57 conceitos e 249 tipos tipados por
  resolução; definições/leituras de origem preservadas.
- Projeção SCD dos 200 candidatos, 172 fórmulas tipadas draft (38 estruturadas,
  134 parciais), 28 sem árvore e 32 marcadores temporais. Todas pendentes e
  bloqueadas para promoção, com 29 ambiguidades intactas.
- Quantificação, predicados tipados, bindings, condicionantes e exceções;
  validação sintática/estrutural e de revisão, não inferência de conformidade.
- Demandas/condições SCD nos 117 YAML substituem placeholders genéricos por
  projeções específicas com referências, contexto não deôntico e revisão.
  Hash de todos os campos não projetados preservado; Preview UI atualizado.
- REST somente leitura para modelo/candidato; compõe a taxonomia existente.
  Arquivos e schema versionados, teste de mutação e gate de fidelidade
  read-only. Workflow GHCR anterior inalterado.
- Fonte LexFlow/Navigator e pin PRD históricos não reescritos. REG-05/06
  irão consumir o perfil e projetar o modelo. REG-08 trata transporte MCP.

## Não publicado — REG-08 (31/12/2026)

Referência: [LexFlow #5](https://github.com/DevComputaria/LexFlow/issues/5).

- Corrigido handshake HTTP POST do MCP SSE usando o corpo JSON já
  consumido pelo Express no terceiro argumento do SDK. O SDK 1.29.0
  continua responsável pela validação JSON-RPC.
- Instância de Server/Transport por conexão GET; roteamento explícito
  pelo sessionId anunciado no SSE; remoção das sessões ao desconectar,
  inclusive erro de inicialização. ID ausente/duplicado retorna 400,
  desconhecido/encerrado retorna 404; requisições não ficam pendentes.
- Testes HTTP de integração reais com Client e SSEClientTransport do
  SDK, incluindo listagem, chamada RC16/17 (81/36 regras), clientes
  simultâneos, desconexão/reconexão e mensagens inválidas. Regressão REST
  com os dois documentos, 117 regras e catálogos normativo/SBVR.
- Workflow Regulatory fidelity (somente leitura) executa build,
  typecheck e suíte MCP completa no Node 22 como gate não tolerante
  a falhas. Nenhuma mudança de gatilho, permissões ou publicação no
  workflow MCP CI/CD, configuração CORS/porta, autenticação ou exposição.
- SSE continua transporte legado suportado pelo SDK; migração a
  Streamable HTTP e autenticação/autorização não fazem parte deste PR.
  O sessionId serve para roteamento, não autenticação. Nenhuma mudança
  de conteúdo regulatório ou aprovação jurídica.
- Reproduzido novamente o HTTP 400 no código pré-REG-08 e confirmado
  handshake, quatro ferramentas e 117 regras no entry point compilado
  corrigido (Node 24). Validação local: 80 testes MCP (5 integração SSE),
  12 Preview UI e 28 Python; builds/typecheck e geradores --check verdes.
  Validação Node 22 também executada pelo gate de CI.

## Não publicado — REG-09 (31/12/2026)

- Piloto de revisão do art. 6º da RC 17 na Preview UI: três candidatas
  parciais, duas questões bloqueantes, três requisitos, três casos
  declarados de decisão somente do requisito funcional e nenhuma
  evidência operacional; fontes fixadas e verificadas entre os três repos.
- Export PROV-O JSON-LD para a cadeia de derivação documentada, atividade
  de materialização e SoftwareAgent do exportador. Identidade por
  revisão/hash, não atribuição jurídica ou registro de execução fictício.
- Geração reproduzível, âncora offline, validação da estrutura RDF com
  RDFlib e mutações do bundle/linhagem, testes de UI e build. Documentação
  do contrato e próximos passos de Activities/Agents/SHACL; nenhuma
  alteração nas fontes regulatórias ou no gate de aprovação.

## Não publicado — REG-10 (31/12/2026)

- Versionados os dois comentários públicos de revisão RC17 art. 6
  (issues #12 e #13), com corpo exato e SHA-256, ID de autor GitHub,
  URL, timestamp, revisões e recibos imutáveis. Separação entre conta,
  submissão assistida, competência do revisor e eventual parecer formal.
- Grafo PROV-O adicional: 268 triplas, 35 entidades, três atividades
  (uma materialização REG-09 e duas submissões observadas). Export JSON
  e JSON-LD, Preview com respostas e estado de revisão. Nenhum código
  normativo/PRD promovido, 29 ambiguidades permanecem pendentes.
- Verificação de fonte oficial para consistência da minuta técnica;
  quatro conclusões condicionais, duas inconclusivas. Gate estrito
  bloqueado e zero evidência operacional. Testes de recibo/linhagem,
  mutações, RDF parse, UI e build; documentação do versionamento.

## Não publicado — REG-11 (31/12/2026)

- Revisão aditiva dos 28 candidatos sem fórmula REG-04: 25 novas
  fórmulas parciais (RC16 24, RC17 1); 197/200 candidatas tipadas,
  38 estruturadas draft e 159 parciais. Três caputs RC16 preservados
  como review-required com limitações específicas. Auditoria individual
  e locks versionados; nenhuma promoção jurídica.
- Piloto RC17 art. 8º preserva A-11 e avaliação humana da composição
  dos incisos, com exceções §2 documentadas. Não infere ausência de
  autorização, decisão do BCB ou autorização de operação.
- Catálogos REG-04, 172 fórmulas existentes, textos, 29 questões, 117
  IDs e temporal intactos; API opt-in `version=reg11`, versão antiga
  continua default. Testes de mutação e fidelidade, schema e smoke
  de projeção PRD; 38 Python, 86 execuções MCP (43 fonte + compilado),
  34 Preview UI aprovados localmente. Gate strict permanece bloqueado.

## Não publicado — REG-12

- Auditoria versionada das 159 formulações parciais REG-11 (126 RC16, 33 RC17);
  7 melhorias de condições, escopo e composição, 152 retenções justificadas,
  1 conceito e 7 tipos de fato novos. Nenhuma promoção para estruturada completa
  ou aprovação jurídica; 29 perguntas abertas, 32 temporais, 3 caputs sem fórmula.
- Revisão aditiva de catálogos, pins e revisão de origem, verificador de cobertura
  da auditoria, testes negativos, API opt-in `version=reg12`. REG-04 e REG-11
  preservados; alvos ReviewRecord art. 6 RC17 não modificados.

## Não publicado — REG-13A

- Convenção de nomenclatura regulatória por ato, dispositivo, artefato e
  finalidade, com chave estável, glossário e índice de aliases RC16/RC17.
  Códigos REG-11/12 são metadados de entrega e não identificadores normativos.
  Inventário de 1457 entidades lógicas, inclusive vocabulário derivado,
  revisões, auditorias e catálogos. IDs, paths, hashes e catálogos históricos
  preservados. Lock de fonte, verificador determinístico e testes de unicidade.

## Não publicado — REG-15

- Estrutura aditiva de três caputs RC16 (referência de corpus, ramos
  proibitivos, permissões e requisito procedimental distinto), sem
  fórmula lógica inventada. Preserva 53 relações normativas de origem.
- Matriz residual das 159 fórmulas parciais, por dispositivo, nomes
  canônicos, categorias, workstreams, limitações, questões e ações de
  revisão registradas; pins e testes negativos. Nenhuma promoção,
  aprovação jurídica ou evidência operacional; catálogos anteriores imutáveis.
