# REG-12 — revisão técnica das formulações parciais

[Issue #18](https://github.com/DevComputaria/LexFlow/issues/18). Fonte de base:
commit REG-11 `8129ac2fece8fe04e83133f8525bfbf56719f734`, com catálogos e
revision-lock fixados por SHA-256. Esta é uma revisão aditiva de rascunho;
não constitui parecer jurídico, afirmação de conformidade, ou execução de regra.

## Resultados

| | RC16 | RC17 | Total |
|---|---:|---:|---:|
| Fórmulas parciais revisadas | 126 | 33 | 159 |
| Melhorias técnicas | 5 | 2 | 7 |
| Mantidas com justificativa | 121 | 31 | 152 |
| Promoções | 0 | 0 | 0 |

A revisão registra por candidato a decisão, motivo, referências aos dispositivos,
categorias de lacuna, limitações resolvidas e residuais, inclusive quando
nenhuma alteração é segura. O lock agrega por capítulo e categoria. As
categorias são multirrótulos, não quantidades de candidatos distintas.

### RC16

- Art. 4º §6º III: delimitação contratual e classificação **afirmativa** de
  serviço fora da lista, sem inferir que falta de cadastro demonstra exclusão.
- Art. 5º §2º: condições explícitas de conselho existente/inexistente e órgão
  competente; ausência de evidência não escolhe a diretoria.
- Art. 8º V, §2º III e §2º V: composição explícita de cláusulas filhas no
  conteúdo contratual, sem equiparar presença de cláusula ao seu cumprimento.

### RC17

- Arts. 3º e 5º: substituição da negação de autorização por fato explícito de
  ausência de autorização comprovada, necessário no contexto de informação
  incompleta. Exceções e interpretação de termos seguem pendentes.
- As três candidatas do art. 6º vinculadas aos ReviewRecord REG-10
  permanecem byte-identicamente representadas, incluindo suas limitações.
- Art. 8º segue parcial: composição dos incisos e exceções requer revisão humana.

## Artefatos

- `rcNN-review.json`: auditoria dos **159 candidatos parcialmente formalizados**.
  `sourceFragmentIds` refere-se aos capítulos/dispositivos da norma pinada.
- `rcNN-delta.yaml`: 7 fórmulas revisadas, 1 conceito e 7 tipos de fato novos.
  Não substitui o vocabulário nem as bases REG-04/REG-11.
- `revision-lock.json`: identidade dos insumos, digests do catálogo, inventário
  e contagens de disposições/categorias/capítulos.
- `../catalogs/reg12/rcNN-sbvr.yaml`: catálogo derivado, compatível com perfil
  anterior; todas as revisões continuam pending e promoção blocked.

```sh
python scripts/build_reg12_semantics.py
python scripts/build_reg12_semantics.py --check
python -m unittest discover -s tests -v
curl 'http://localhost:3001/api/taxonomia/sbvr?version=reg12'
curl 'http://localhost:3001/api/taxonomia/sbvr/bcb-rc-17/RC17-art-3-caput-base?version=reg12'
```

A API permanece REG-04 por padrão; REG-11 e REG-12 são opt-in. 197/200 fórmulas
tipadas (38 estruturadas draft, 159 parciais), três caputs RC16 sem fórmula,
29 ambiguidades, 32 registros temporais e 220 fragmentos preservados.
A alteração melhora a precisão do recorte, não a completude comprovada.
