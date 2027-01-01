# REG-15 — estrutura composta e matriz residual

[Issue #22](https://github.com/DevComputaria/LexFlow/issues/22). Incremento
aditivo, vinculado a fontes REG-12 e nomenclatura REG-13 no commit
`a1b0c0ec02545cfa660f90d65aea3251524c88a6`.

## Os três caputs

- **RC16 art. 2º caput:** referência normativa ao corpus da resolução,
  condicionada à prestação de BaaS. Não há conjunção artificial de regras
  nem pressuposição de incidência universal.
- **RC16 art. 19 caput:** introduz os dois incisos, ambos proibições distintas;
  conservar atores e papéis de cada ramo.
- **RC16 art. 24 caput:** introduz duas permissões com gatilhos diferentes;
  o parágrafo único é obrigação procedimental de manifestação prévia,
  não outra permissão. Sua ligação é referência de condição procedimental,
  não autorização de atuação.

Todos permanecem `review-required`, `formula: null` e `executable: false`.
Agora possuem representação estrutural explícita com referências a dispositivos,
hashes, modalidades e condições. O inventário contém também as 53 relações
normativas anteriores (29 RC16 e 24 RC17), incluindo o alcance da exceção do
art. 6 RC16, sem inferir uma permissão distinta.

## Matriz residual

159 formulações parciais auditadas (126 RC16, 33 RC17), com nomes canônicos,
IDs legados, localizadores/hashes, escopo, modalidade, condições, temporalidade,
perguntas e limitações originais. Categorias são multirrótulos e não se somam
como regras distintas:

| Categoria (REG-12) | RC16 | RC17 |
|---|---:|---:|
| Escopo | 119 | 23 |
| Interpretação humana | 77 | 24 |
| Evidência | 67 | 31 |
| Expressividade do perfil | 52 | 3 |
| Norma externa | 43 | 2 |
| Composição | 42 | 8 |
| Temporal | 30 | 12 |
| Exceções | 6 | 8 |
| Detalhe técnico | 35 | 3 |
| Vocabulário | 8 | 0 |

Ações sugeridas por workstream orientam engenharia/perfil, escopo e temporal,
fontes externas, evidência operacional e revisão jurídica. Não atribuem
competência formal a pessoas e não resolvem ambiguidades. Um candidato pode
exigir várias ações.

```sh
python scripts/build_reg15_structure.py
python scripts/build_reg15_structure.py --check
python -m unittest discover -s tests -v
```

Os arquivos JSON e o lock são regeneráveis a partir de bytes fixados. O
validador rejeita alterações de fonte, perda de filho, modalidade indevida,
fórmula fabricada, promoção, perda de matriz ou de relações. As 197
formulações tipadas, 38 estruturadas draft, 159 parciais, 3 sem fórmula,
29 questões e 32 marcadores temporais anteriores não mudam.
Gate estrito bloqueado, nenhuma evidência operacional; integração PRD
é por referências, sem editar artifacts que já possuem digest fixado.
