# REG-25 — propostas de revisão RC16 e RC17

Importação offline de duas submissões reais, publicadas mediante
autorização expressa: [RC16 #24](https://github.com/DevComputaria/LexFlow/issues/24#issuecomment-8273821320)
(16 respostas) e [RC17 #25](https://github.com/DevComputaria/LexFlow/issues/25#issuecomment-8287712126)
(11 respostas). A03/A04 continuam no piloto REG-10 e não são duplicadas.
Os recibos preservam bytes UTF-8 do comentário, conta GitHub observada,
URL, datas e SHA-256; não incluem dados de clientes ou credenciais.
A identidade de conta, papel e conflito autodeclarados não verificam
delegação, competência profissional ou independência.

`pins.json` ancora os recibos, os catálogos normativos e o lock REG-24,
além do digest de cada OpenQuestion e das referências diretas da issue.
O importador valida a cobertura, alternativas e fragmentos no catálogo.
A verificação dos digests canônicos das perguntas e das referências
diretas contra a projeção PRD é responsabilidade do consumidor.
Nenhuma relação ausente é inferida no importador.

```sh
python -m pip install -r requirements-normative.txt
python scripts/build_regulatory_reviews.py --check
python -m unittest discover -s tests -p test_regulatory_reviews.py -v
```

Para materializar saídas ausentes a partir dos pins revisados,
`--generate` usa criação exclusiva, nunca sobrescreve arquivo existente.
Novos comentários ou edições exigem novos recibos e revisão explícita
do manifesto/consumidor; versões desconhecidas são rejeitadas. Não
substituir histórico. O formato novo é
`lexflow-regulatory-review-response/v1`, distinto dos formulários do piloto.
O export `preview-ui/public/provenance/reg25-regulatory-reviews.json`
é consumível por PRD. O JSON-LD homônimo modela conta, agente de
software, submissão, recibo, catálogo, projeção e resposta por questão.
A data observada é de publicação, não a de um parecer jurídico.
O grafo não infere identidade civil nem validação formal.

As 27 respostas são recomendações de Engenharia/Arquitetura. A10/A11
da RC17 continuam sujeitas a validação jurídica da composição; A08/A13
mantêm eventos e obrigações distintos apesar de uma linha do tempo
consolidada. Requisitos propostos de evidência não são evidências reais.
O gate estrito permanece bloqueado; perguntas, BusinessRule, Requirement
e formalizações históricas não são alterados.
