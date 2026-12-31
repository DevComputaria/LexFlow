# REG-10 — versionamento de revisões reais RC 17/2025 art. 6º

O piloto registra a **submissão observada**, não aprova a interpretação
jurídica. A leitura técnica da [RC 17/2025 oficial](https://www.bcb.gov.br/estabilidadefinanceira/exibenormativo?numero=17&tipo=Resolu%C3%A7%C3%A3o+Conjunta)
foi conferida em 31/12/2026: o art. 6º estabelece a obrigação de domínio
próprio no escopo indicado; o art. 7º, parágrafo único, e o art. 8º têm
hipóteses próprias. Não encontrado, na consulta dirigida ao BCB, critério
expresso específico que solucione titularidade de terceiro, redirecionamento
ou tolerância transitória. A classificação condicional/inconclusiva é
coerente como **minuta técnica conservadora**, não decisão do regulador.

## Registros

- [Issue #12 / comentário 8262365187](https://github.com/DevComputaria/LexFlow/issues/12#issuecomment-8262365187):
  recomendação técnica A/A, papel declarado Engenharia/Arquitetura.
- [Issue #13 / comentário 8262589564](https://github.com/DevComputaria/LexFlow/issues/13#issuecomment-8262589564):
  minuta assistida para Jurídico/Compliance, 4 condicionais e 2 inconclusivas.

`receipts/` contém os dois registros de comentários públicos efetivamente
obtidos pela API/conector GitHub, preservando corpo exato (string UTF-8),
ID de questão e comentário, login e ID numérico da conta, URL, datas de
criação/edição e SHA-256. Não inclui e-mail de conta, credenciais,
metadados privados de sessão ou dados pessoais de clientes. O hash do
recibo JSON completo é ancorado no gerador, independentemente do hash
do corpo. A captura foi realizada após a submissão autorizada e a
releitura do comentário. Não é uma assinatura GitHub nem comprovação
de competência formal.

O nome do arquivo contém o ID do comentário e o SHA-256 do corpo.
Não sobrescrever, editar retrospectivamente ou atualizar a âncora
histórica. Nova resposta/edição deve produzir novo recibo, ter novo
hash e uma revisão de consumidor explícita; a edição de comentário prévio
é rejeitada neste piloto até existir mapeamento de revisão. Respostas
inconclusivas não são descartadas.

## Gerar e validar

```sh
cd preview-ui
node scripts/build-review-records.cjs --generate
node scripts/build-review-records.cjs --check
npm run review:check
npm test
npm run build
```

Arquivos públicos/consumíveis:

- `preview-ui/public/provenance/rc17-art6-reviews.json`: registro v1
  com duas respostas, revisão/digest PRD fixados, origem de cada
  comentário, formulário validado, status e ausência de evidência.
- `preview-ui/public/provenance/rc17-art6-reviews.jsonld`: grafo
  adicional que preserva o grafo REG-09 e incorpora os comentários,
  submissões, agentes associados e respostas a cada pergunta.
- `preview-ui/src/data/review-rc17-art6-records.json`: bundle da UI.

O grafo inclui a conta GitHub observada como `prov:Agent` (não prova
identidade civil ou credencial profissional), a assistente como
`prov:SoftwareAgent` no envio autorizado, a submissão do comentário
como `prov:Activity` com data de conclusão registrada pelo GitHub,
e o comentário/registro/itens derivados como `prov:Entity`.
Não infere que a hora de submissão é a de realização de um parecer
jurídico. `prov:actedOnBehalfOf` representa a mediação autorizada da
publicação; não delegação de competência legal. Fonte e revisão
continuam fixadas.

### Estados independentes

| Camada | Estado |
|---|---|
| Identidade da conta que submeteu | observada em GitHub |
| Publicação | assistida e autorizada, não atribuição jurídica |
| Engenharia | recomendação A/A registrada |
| Jurídico/Compliance | minuta pendente de validação de competência e mérito |
| A03.1 / A03.3 / A04.2 / A04.3 | condicional |
| A03.2 / A04.1 | inconclusivo |
| Evidências operacionais | não coletadas |
| Aprovação regulatória | não concedida |
| Gate estrito | bloqueado |

Os controles propostos (DNS, PKI, autenticação de e-mail, inventário,
contrato, monitoramento) são hipóteses de engenharia adequadas à
investigação, não requisitos novos atribuídos ao texto da norma.
A interpretação jurídica dos limites, a competência do revisor e
conformidade operacional necessitam validação independente. A API,
os catálogos normativo/SBVR históricos, as 29 questões abertas e
o lock PRD v2 não foram alterados. Consumidores podem ingerir o JSON
versionado por revisão/digest; não converter automaticamente um comentário
em `reviewed` ou `active`.
