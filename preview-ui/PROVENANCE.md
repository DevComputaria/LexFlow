# REG-09 — Revisão e PROV-O, piloto RC 17/2025, art. 6º

Na Preview UI, selecione a regra legada `bcb-rc-17-r12` e a aba
**Revisão**. A aba preserva as três visões legadas e mostra o fragmento
Navigator fixado, candidatas e questões do LexFlow/PRD, os requisitos,
seus casos de decisão declarados e a ausência de evidência operacional.
Apenas este recorte está coberto. Baixe o grafo **PROV-O (JSON-LD)**. O mesmo grafo está versionado em
`public/provenance/rc17-art6.jsonld` para consumo direto por ferramentas RDF.

## Modelo

Referência: [W3C PROV-O, Recommendation](https://www.w3.org/TR/prov-o/).
O RDF usa os IRIs da ontologia (namespace `http://www.w3.org/ns/prov#`);
os predicados locais `lex:` são metadados de domínio, não termos W3C.

| Construção | Dados disponíveis |
|---|---|
| prov:Entity | Snapshot/manifesto Navigator; catálogo normativo e semântico; fragmento, candidata, regra/questão/requisito PRD, decisão e Gherkin, caso declarado, pacote de revisão |
| prov:wasDerivedFrom | Derivação demonstrada pelos hashes e crosswalk de origem; não equivalência jurídica |
| prov:Activity / prov:used / prov:wasGeneratedBy | Materialização determinística do pacote a partir dos artefatos fixados |
| prov:SoftwareAgent / prov:wasAssociatedWith | Exportador do pacote; não revisor jurídico |
| prov:atLocation | URL de blob GitHub fixada, não HEAD móvel |

Os identificadores de entidades incluem commit/hash ou ID do candidato
com revisão. A atividade de exportação tem identidade determinística
do pacote (descrição da materialização, não um log de cada invocação);
não são atribuídos tempos históricos inventados. As decisões e os
cenários são entidades declarativas, não atividades de execução do
serviço. A ausência de evidência não é falha nem aprovação legal.

## Regerar e conferir

No diretório `preview-ui`, com os três repos clonados (os commits
necessários devem existir nos objetos Git):

```sh
npm ci
node scripts/build-review-pilot.cjs --generate ../../bacen-navigator ../../prd-as-code
node scripts/build-review-pilot.cjs --check ../../bacen-navigator ../../prd-as-code
npm run review:check
npm test
npm run build
```

O comando generate lê os blobs nos commits fixados, valida hashes
externos e a correspondência do texto/hash dos fragmentos, mapeia
artefatos PRD e casos para o recorte. O comando check regenera e compara
quando recebe os dois repos. Sem repos externos, verifica a âncora
revisada do bundle, referências, invariantes e os hashes dos catálogos
LexFlow presentes. Mudança do input exige uma nova projeção/âncora
revisada em PR; nunca redefinir a âncora automaticamente em CI.
O build/deploy é offline. Teste Python RDFlib analisa JSON-LD como RDF
e verifica tipos básicos dos endpoints PROV-O; não é validação de toda
a semântica PROV ou conformidade jurídica.

## Caminho para proveniência de ponta a ponta

1. Definir namespace/identificadores estáveis para cada ato, snapshot,
   fragmento, candidato, requisito, decisão e evidência; versionar
   conteúdo SHA-256 e preservar histórico.
2. Instrumentar captura, extração, normalização, importação, revisão,
   execução de testes e coleta de evidência como eventos reais com
   `prov:Activity`, entradas `prov:used`, saídas `prov:wasGeneratedBy`,
   data de início/fim conhecida e commit/digest do produtor.
3. Registrar responsáveis autorizados (Pessoa, Organização ou
   SoftwareAgent) e associação/atribuição **somente quando observadas**;
   revisão aprovada ou rejeitada deve gerar entidade de decisão de revisão
   versionada, vinculada à pergunta, justificativa e evidência.
4. Relacionar evidências reais ao requisito/regra e resultado de teste
   com execução, identificador de runner, digest, commit e integridade.
   O contrato de submissão PRD REG-07 é um ponto de integração.
5. Adicionar validação SHACL de domínio e consultas SPARQL de linhagem,
   temporalidade, lacunas, impacto e evidências; validar PROV Constraints
   conforme o perfil adotado. Esses passos permanecem backlog, não
   estão implementados integralmente neste piloto.

Nunca converter uma classificação prévia de domínio em prova de
titularidade. Os três casos declarados só cobrem diretamente
REQ-RC17-R12. As restrições de e-mail e hiperlink não têm caso direto;
duas questões bloqueantes continuam abertas, três candidatas parciais
e nenhuma evidência operacional coletada.
