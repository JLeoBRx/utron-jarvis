# Kobi IA — fusão do Jarvis e do Safra

Diretriz do autor (03/12/2026): Jarvis e Safra deixam de ser produtos independentes; o **Kobi IA** é o único
produto, aproveitando o melhor dos dois. Os originais e os backups ficam preservados até a migração ser validada.

| Documento | Conteúdo |
|---|---|
| [`AUDITORIA_JARVIS.md`](AUDITORIA_JARVIS.md) | auditoria independente do Jarvis (`ULTRON/`) |
| [`AUDITORIA_SAFRA.md`](AUDITORIA_SAFRA.md) | auditoria independente do Safra (nova geração) |
| [`MATRIZ_DE_MIGRACAO.md`](MATRIZ_DE_MIGRACAO.md) | o que migra, adapta, reconstrói ou descarta; comparação das partes duplicadas; arquitetura do Kobi |
| [`../../backups/2026-12-03-antes-do-kobi/README.md`](../../backups/2026-12-03-antes-do-kobi/README.md) | backup anterior à fusão, teste de restauração e o backup dos dados do seu computador |
| `dados/` | dados brutos da auditoria: esquema real do banco do Jarvis, contagens, resultados dos testes |

## Ordem de execução

| Etapa | O que é | Situação |
|---|---|---|
| 1 | Auditoria dos dois projetos | feita |
| 2 | Matriz de aproveitamento | feita |
| 3 | Backups (repositório: manifesto e restauração conferida; computador: ferramenta pronta) | feita no repositório; **dados do computador: falta rodar no Windows** |
| 4 | Decisão registrada e identidade única (Kobi) na base modular | em andamento |
| 5 | Migração de conhecimento: memória central e histórico único, com origem e conflitos | em andamento |
| 6 | Gerenciador de modelos (Ollama local primeiro, gratuito) | próxima |
| 7 | Memória central completa (memória pessoal, lembretes, recusa de segredos, busca) | próxima |
| 8 | Sistema unificado de ferramentas: executor do Jarvis e habilidades, uma a uma | depois |
| 9 | Voz, agentes, proatividade e análises | depois |
| 10 | Casca do desktop e instalador | depois (decisões AD-07 e AD-17) |
| 11 | Validação no seu Windows; só então Jarvis e Safra deixam de ser os sistemas ativos | depois |

A coluna "Situação" é atualizada a cada entrega; nada é marcado como feito sem teste.
