# REG-04 — Vocabulário e formulações semânticas SBVR (rascunho)

[Issue LexFlow #4](https://github.com/DevComputaria/LexFlow/issues/4).
Perfil de intercâmbio `lexflow-sbvr-draft/v1`, inspirado na especificação
[OMG SBVR 1.5](https://www.omg.org/spec/SBVR/1.5). Este é um subconjunto
local, não uma implementação certificada do metamodelo OMG ou intercâmbio
XMI. Não prova equivalência entre o texto normativo e uma formulação,
não executa lógica deôntica e não aprova interpretações legais.

## Cobertura e estados

| Medida | RC 16 | RC 17 |
| --- | ---: | ---: |
| Cláusulas rastreadas | 173 | 47 |
| Candidatos REG-03 projetados em SCD | 165 | 35 |
| Fórmulas tipadas draft | 138 | 34 |
| Structured-draft | 36 | 2 |
| Partial | 102 | 32 |
| Review-required sem árvore lógica | 27 | 1 |
| Conceitos tipados | 31 | 26 |
| Tipos de fato tipados | 191 | 58 |
| Registros temporais | 10 | 22 |
| Ambiguidades abertas | 16 | 13 |

Todos os 200 candidatos têm representação SCD identificável (sujeito,
ação, objeto, condições/exceções e fonte). 172 têm fórmula tipada em
rascunho, mas 134 são recortes parciais e 28 ainda não possuem fórmula.
Os 29 pontos ambíguos permanecem bloqueantes. **Todas as promoções estão
bloqueadas**, inclusive as 38 formulações estruturadas draft. Não se
afirma que as regras estão completas/aprovadas. A RC17 art.8 caput, por
exemplo, não recebe árvore enquanto a composição dos incisos estiver
pendente (A-11). Cláusulas de escopo, definição, efeitos e grupos não
constituem obrigações independentes. Competências discricionárias do BCB
mantêm sua natureza, sem regras de autorização operacional.

## Vocabulário, fatos e formulações

`inputs/rcNN-model.yaml` contém conceitos tipados (designação e definição),
tipos de fato com leitura e papéis nomeados e tipados, fórmulas curadas e
metadados temporais. O catálogo deriva-se das 220 cláusulas fixadas na
REG-03 (digest do catálogo e pins Navigator), projeta todos os candidatos
e conserva as leituras de fato dos documentos SBVR originais (10/13),
conceitos e definições legados, inclusive variantes não reconciliadas.
Designações lexicais candidatas e tipos de fato lexicais não são tratados
como conceitos definidos ou formulações lógicas.

A árvore tipada contém quantificadores ordenados `forall` e `exists`
sobre variáveis com conceito, e `assertion` com fatos e bindings
papel→variável, `all`, `any`, `not`, `implies`. `when` e `unless`
são guardas de aplicabilidade e exceção, não regras autônomas. A modalidade
externa (`obligation|prohibition|permission`) é preservada da REG-03,
não confundida com necessidade lógica. Uma condição negativa exige evidência
de negação, não ausência de dados; a falta de evidência não confirma
uma obrigação, proibição ou permissão. Se a condição ou exceção não puder
ser representada com segurança, a fórmula deve ser parcial ou ausente.

O perfil valida escopo de variáveis, tipos de cada papel, consistência
estrutural, referências, cobertura e bloqueios. Não faz inferência
automática, prova de satisfatibilidade deôntica nem cálculo jurídico dos
prazos. A ordem dos quantificadores é uma proposta em revisão: o adaptador
de REG-05 deve validar o subconjunto suportado, rejeitar variáveis livres
ou expressões desconhecidas e conservar as limitações (sem rebaixar
silenciosamente `partial` para aprovada).

## Prazos

`temporal` separa relação (mínimo/máximo/prazo/periodicidade/extensão/
vigência), duração ISO 8601, evento inicial ou referência, data explícita
quando houver e fragmento de evidência. Por exemplo: 30 dias antes da
interrupção e possível extensão de 30 dias, retenção de 5 anos a partir
da extinção e 10 anos de cada aplicação, 90 dias da vigência não se
confundem com 90 dias após efetivação. Datas calculadas não são afirmadas
sem revisão jurídica. Metadados temporais anteriores também são preservados.

## Compatibilidade dos 117 YAML legados

Os blocos SCD `condition` e `demand` passam a conter projeções textuais
específicas, referencias de candidatos, revisão pendente e marcação
`contextOnly` quando não há demanda deôntica autônoma compatível.
O placeholder `cumprimento_da_regra` deixa de ser usado em demandas.
O restante do arquivo é protegido por hash canônico do commit REG-03;
nenhuma declaração, referência normativa, modalidade de origem ou
texto original é modificado. Os antigos pins PRD continuam válidos no
commit histórico. A atualização do consumidor ocorrerá em REG-06.
Não executar scripts históricos de geração de YAML de modo a substituir
as projeções REG-04; o gate de consistência detecta alterações.

## Consultar

Depois de iniciar MCP Server:

```sh
curl http://localhost:3001/api/taxonomia/sbvr
curl http://localhost:3001/api/taxonomia/sbvr/bcb-rc-16
curl http://localhost:3001/api/taxonomia/sbvr/bcb-rc-16/RC16-art-4-par-2-base
```

As respostas são somente leitura e incluem a fonte fixada, fórmula quando
disponível e ambiguidades associadas. O transporte MCP SSE é pendência
REG-08; esse endpoint REST não implica correção do transporte.

## Regenerar e verificar

```sh
python -m pip install -r requirements-normative.txt
python scripts/build_sbvr_semantics.py
python scripts/build_sbvr_semantics.py --check
(cd preview-ui && npm run data)
python -m unittest discover -s tests -v
(cd mcp-server && npm run build && npm test)
```

Os manifests `catalogs/rcNN-sbvr.yaml` seguem
`sbvr-profile.schema.json`. A geração é determinística e o gate
Regulatory fidelity é somente leitura. Não amplia gatilhos de publicação
de imagens GHCR.
