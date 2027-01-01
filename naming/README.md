# Nomenclatura regulatória e glossário

REG-13A / [issue #20](https://github.com/DevComputaria/LexFlow/issues/20).
**REG-12 é uma entrega de engenharia; RC 16/2025 e RC 17/2025 são atos distintos.**
A identidade de um artefato não deve depender do número da entrega.

## Convenção v1

```text
<jurisdicao>-<emissores>-<tipo>-<ano>-<numero>--<escopo>--<artefato>--<finalidade>--<chave>
```

Exemplo conceitual: `br-bcb-cmn-rc-2025-016--art-005-par-002--candidato--aprovar-politicas-e-estruturas--<chave>`.

- `br-bcb-cmn-rc-2025-016`: ato inequívoco; o mesmo número de outro ano ou outro emissor não colide.
- `art-005-par-002`: dispositivo; conserva caput, inciso, alínea, item quando existirem. `geral` para escopo transversal; `multidispositivo` para mais de um fragmento, com lista exata em `fragmentRefs`.
- `candidato`, `regra`, `requisito`, `termo`, `fato`, `questao`, `decisao`, `cenario`, `caso-teste`, `revisao`, `evidencia` etc.: tipo controlado em `glossary.json`.
- `finalidade`: verbo/objeto ou título semântico, não mera numeração de projeto.
- Chave estável: os 12 primeiros hexadecimais SHA-256 de `namespace + LF + originalId`. A chave não substitui a identidade do ato, nem indica conformidade.

IDs e arquivos existentes são aliases de compatibilidade. Não se renomeia um artefato pinado nem se altera seu digest: isso invalidaria links, rastreabilidade, provenance e ReviewRecord. O índice vincula nome canônico, namespace, ID anterior, finalidade, dispositivos e entregas. A chave e o nome publicado são congelados; mudança editorial posterior requer reutilizar o nome ou migração explícita de aliases, não regenerar automaticamente um nome novo. Novos artefatos (por exemplo casos de teste) usam a convenção desde a origem.

`deliveryRefs` identifica separadamente a etapa: o mesmo candidato pode ter REG-11 (formalização) e REG-12 (revisão), sem mudar a identidade normativa. Cada entrega possui uma entrada por resolução com o escopo de dispositivos afetados. O glossário não limita o padrão à RC: tipos registrados incluem resolução, instrução normativa, circular, lei, decreto e portaria.

## Inventário verificável

- `glossary.json`: contrato de máquina, vocabulário e algoritmos.
- `rc16-name-index.json`, `rc17-name-index.json`: nomes/aliases para dispositivos, candidatos, regras, ambiguidades, conceitos, fatos, vocabulário lexical/legado, catálogos e auditorias/entregas REG-11/12. O índice é um derivado, não uma nova versão jurídica.
- `naming-lock.json`: hashes, contagens e commit da origem.

```sh
python scripts/build_regulatory_names.py
python scripts/build_regulatory_names.py --check
python -m unittest discover -s tests -v
```

Consumidores PRD as Code devem fixar este contrato por commit e digest. A projeção PRD deriva nomes para requisitos, decisões, cenários e casos de teste usando o mesmo algoritmo e as referências normativas verificadas; a rastreabilidade deve separar teste de estrutura, decisão modelada e evidência operacional.
