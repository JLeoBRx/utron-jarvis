# Kobi IA

Um único produto que reúne os dois projetos anteriores do autor — o assistente de desktop **Jarvis** e a plataforma
**Safra** — aproveitando o melhor de cada um: o Kobi roda no seu computador, com os dados guardados aqui, e prioriza
soluções gratuitas (modelos locais pelo Ollama). Projeto de conclusão de curso técnico em Desenvolvimento de
Sistemas, com conclusão prevista para 2027.

| Pasta | O que é | Situação |
|---|---|---|
| `backend/kobi` | o **Kobi**: o assistente, com API local (só 127.0.0.1) e o banco central | base, banco, API, memória e histórico implementados e testados; modelos, ferramentas e voz em migração a partir do Jarvis |
| `apps/kobi` | a interface principal e o console (React + TypeScript), servidos pelo próprio Kobi | implementada e testada |
| `backend/portal`, `apps/admin` | o **Kobi Portal**: site público e painel administrativo, em servidor próprio e banco próprio | implementado e testado; nunca publicado |
| `backend/foundation`, `packages/` | base comum, design system e componentes | implementados e testados |
| `desktop/` | provas de conceito da casca do desktop | decisão aberta (AD-07) |
| `ULTRON/` | o **Jarvis**, preservado e executável: é o que você usa hoje até o Kobi ser validado | intocado; o Kobi só **lê** os dados dele |
| `backups/` | backup conferido do estado anterior à fusão | ver `backups/2026-12-03-antes-do-kobi/README.md` |

## A fusão

- Auditorias, matriz de aproveitamento e ordem de execução: [`docs/kobi/README.md`](docs/kobi/README.md)
- Decisões: [`docs/decisions/ARCHITECTURE_DECISIONS.md`](docs/decisions/ARCHITECTURE_DECISIONS.md) (AD-26 em diante)
- Índice de toda a documentação: [`docs/README.md`](docs/README.md)

**Antes de tudo, no seu Windows:** rode `scripts\backup\FAZER_BACKUP_ANTES_DO_KOBI.bat` para guardar os dados reais
do Jarvis e do Safra (bancos, conversas, memórias, configurações) fora do projeto.

## Executar em desenvolvimento

Python 3.11 ou mais novo e Node.js 22. Os dois serviços sobem separados, cada um com o seu banco.

```text
pip install -e backend/foundation -e "backend/kobi[dev]" -e "backend/portal[dev]"
npm ci && npm run build                     compila a interface do Kobi e o painel do Portal

kobi --check                                valida a configuração, migra o banco central (com backup) e informa a saúde
kobi                                        interface e API em http://127.0.0.1:47800
kobi importar --detectar                    simula a importação da memória e do histórico do Jarvis (atual e original) e do Safra
kobi importar --detectar --aplicar          importa de verdade (backup antes; os bancos de origem só são lidos)

kobi-portal create-admin --email voce@exemplo.com --name "Seu Nome"   primeira conta do Portal (pede a senha)
kobi-portal                                 site em http://127.0.0.1:47900, painel em /admin/
```

Testes: ver [`docs/README.md`](docs/README.md#como-repetir-o-que-foi-medido-e-testado).

## Estado declarado

Nada do Kobi foi validado no Windows do autor nem publicado na internet; o CI roda em Linux e Windows. Cada
documento distingue o que está planejado, implementado, testado e validado. Jarvis e Safra só deixam de ser os
sistemas ativos depois dessa validação.
