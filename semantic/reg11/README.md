# REG-11 — revisão de formalização das candidatas sem fórmula

## Resultado

| Medida | RC16 | RC17 | Total |
|---|---:|---:|---:|
| Candidatas sem fórmula no REG-04 | 27 | 1 | 28 |
| Novas fórmulas parciais | 24 | 1 | 25 |
| Candidatas tipadas após REG-11 | 162 | 35 | 197 |
| Structured-draft preservadas | 36 | 2 | 38 |
| Partial após REG-11 | 126 | 33 | 159 |
| Sem fórmula, review-required | 3 | 0 | 3 |
| Ambiguidades abertas | 16 | 13 | 29 |

**197/200 têm árvore tipada, não 197 regras completas.** Todas as
25 novas são parciais e a promoção permanece bloqueada. Os 172
registros tipados da REG-04, 220 fragmentos, 200 candidatos, 117
IDs legados, 32 registros temporais e 29 questões são preservados.
Não há prova de equivalência deôntica nem conformidade OMG plena.

### Piloto RC17 art. 8º
Conduta de firmar vínculo de correspondente/parceria, escopo de oferta
financeira/de pagamento e não sujeição da contraparte à autorização
foram representados. Os incisos I e II têm predicados distintos;
a fórmula depende de uma avaliação humana documentada de seu
enquadramento, sem inventar conjunção/disjunção, nem resolver A-11.
O §2º tem guardas de exceção distintas, dependentes de evidência e
revisão. Ausência de dado não permite conclusão de incidência ou
não incidência. A fórmula não é decisão executável.

### RC16 e os três limites
Os 24 recortes novos abrangem grupos de requisitos contratuais,
diligência, condições de prestação, papéis institucionais, retenção
e competências do BCB. Grupos com domínios heterogêneos foram
formalizados parcialmente quando um recorte demonstrável permitia;
não converter permissão da autoridade em autorização operacional.
Três contextos não recebem fórmula artificial:

- art. 2 caput: obrigação guarda-chuva de observar disposições da RC,
  que depende de todo o conjunto de sujeitos, condições e exceções.
- art. 19 caput: proibição agrupada de papéis com sujeitos distintos;
  filhos permanecem independentes.
- art. 24 caput: competências supervisoras com gatilhos diferentes;
  filhos permanecem separados e condicionais.

`rc16-audit.json` e `rc17-audit.json` documentam decisão por
candidata e dispositivos considerados; limitações também aparecem
nos catálogos. Novas fórmulas não substituem a etapa de revisão das
159 parciais.

## Versão e uso
O perfil de intercâmbio continua `lexflow-sbvr-draft/v1`; REG-11 é
uma **nova revisão de catálogo** aditiva, não alteração do schema.
O catálogo REG-04, entradas, YAML legados e pins do Preview/PROV-O
REG09/10 ficam byte a byte intactos. `revision-lock.json` fixa
baseline, delta, auditoria e catálogo gerado por SHA-256.

```sh
python scripts/build_reg11_semantics.py
python scripts/build_reg11_semantics.py --check
```

API, preservando comportamento anterior por default:

```sh
curl 'http://localhost:3001/api/taxonomia/sbvr?version=reg11'
curl 'http://localhost:3001/api/taxonomia/sbvr/bcb-rc-17/RC17-art-8-caput-base?version=reg11'
```

`version=reg04` ou sem parâmetro devolve o catálogo anterior.
O consumidor PRD deve fixar o merge REG-11 e criar novo overlay
versionado; não substituir os locks do V2 histórico nem sua
trilha de revisão. A smoke local testou a projeção do delta
em sbvr-typed/v2 sem erros; a persistência/validação da projeção
PRD é incremento separado.
