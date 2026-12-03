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
| 4 | Decisão registrada (AD-26, AD-27) e identidade única (Kobi) na base modular | feita: pacotes, comandos, variáveis, interfaces e site renomeados; todas as suítes aprovadas |
| 5 | Migração de conhecimento: memória central e histórico único, com origem e conflitos | feita e testada (`kobi importar`), inclusive o banco do Jarvis original; ensaiada com bancos escritos pelo próprio código do Jarvis e do Jarvis original; **falta rodar com os seus dados reais** |
| 6 | Gerenciador de modelos (Ollama local primeiro, gratuito) | próxima |
| 7 | Memória central completa (memória pessoal, lembretes, recusa de segredos, busca) | próxima |
| 8 | Sistema unificado de ferramentas: executor do Jarvis e habilidades, uma a uma | depois |
| 9 | Voz, agentes, proatividade e análises | depois |
| 10 | Casca do desktop e instalador | depois (decisões AD-07 e AD-17) |
| 11 | Validação no seu Windows; só então Jarvis e Safra deixam de ser os sistemas ativos | depois |

A coluna "Situação" é atualizada a cada entrega; nada é marcado como feito sem teste.

## Migração de conhecimento (`kobi importar`)

| O que vem | Do Jarvis (`ultron.sqlite3`) | Do Jarvis original (`assistant.sqlite3`) | Do Safra |
|---|---|---|---|
| Conversas | pedidos e respostas do histórico de atividades, agrupados por dia, como conversas arquivadas | — (o original não gravava conversas) | conversas e mensagens como estavam |
| Memórias | fatos, episódios, procedimentos, notas, memória pessoal (tarefas, compromissos, ideias… com lembretes), notas de projeto | fatos, memória semântica, notas de sessão | memórias, inclusive as da lixeira |
| Projetos | projetos da memória pessoal e das notas de projeto | — | projetos |
| Preferências | nome e forma de tratamento; cidade, idioma, editor e navegador viram fatos | nome e tratamento; cidade e idioma viram fatos | as 5 preferências |
| Atividades | ações, avisos, lembretes e falhas | — | atividades |
| Guardados sem destino ainda | objetivos, grafo, automações, análises, consumo de modelos, rede, imagens, auditoria, dados do robô removido | automações, episódios e padrões do agente, memória episódica, aprendizado, auditoria, personalidade | configurações, provedores, ferramentas, eventos de log |

O Jarvis já tinha importado do original os fatos, quatro preferências e as automações; o resto só existia lá. O que
os dois têm igual vira uma memória só (com os dois vínculos de procedência). A ordem é Jarvis, Jarvis original,
Safra: numa preferência divergente, o valor do Jarvis atual fica e o do original vira conflito.

Regras: os originais só são lidos (a importação trabalha sobre uma cópia instantânea); cada registro guarda a origem
e o vínculo com o registro de onde veio; importar de novo não duplica (e traz só o que for novo); texto que parece
segredo não entra; valores diferentes para a mesma preferência ou descrição de projeto viram **conflitos**, que você
resolve no console; antes de gravar, o banco do Kobi é copiado. Sem `--aplicar`, tudo é só simulação.

