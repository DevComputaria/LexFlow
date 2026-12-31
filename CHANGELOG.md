# Changelog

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
