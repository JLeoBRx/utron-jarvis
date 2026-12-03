# Auditoria independente do Safra

| | |
|---|---|
| Data | 03/12/2026 |
| Commit auditado | `c5a3c6e` (ramo `claude/adoring-brahmagupta-vcejpt`) |
| O que é "Safra" | a nova geração, SAFRA 4.0, na raiz do repositório: `backend/`, `apps/`, `packages/`, `desktop/`, `tests/`, `scripts/`, `docs/` — construída de 14/11 a 16/11/2026 (Fases 1 a 3) |
| Método | contagens por script; suítes executadas de novo (`docs/kobi/dados/safra_testes_20261203.txt`); leitura do código |
| Regra | esta auditoria aplica ao Safra o mesmo crivo aplicado ao Jarvis, sem presumir que a versão nova é a melhor |

## 1. Resumo

| Dimensão | Situação |
|---|---|
| Código | ≈ 9.900 linhas de código próprio (Python, TypeScript, CSS, modelos HTML) e ≈ 3.500 de testes |
| Funcionalidades | arquitetura de serviços com API, portal público com CMS e permissões, interface do assistente e console, design system; **o assistente ainda não responde, não fala e não age no computador** |
| Memórias e conversas | banco próprio com conversas, mensagens, memórias com lixeira, projetos e preferências, tudo pela API; sem recuperação para contexto, sem lembretes e sem filtro de segredos |
| APIs | API local do Assistant (22 rotas, só 127.0.0.1, guarda de origem) e API administrativa do Portal (41 rotas, cada uma com permissão conferida) |
| Integrações | nenhuma com modelo de IA, voz ou Windows; PostgreSQL para o Portal |
| Agentes e automações | **não existem**: a tabela de ferramentas e de execuções existe, vazia; o executor está planejado |
| Interface | React + TypeScript: interface do assistente (11 áreas, console), painel administrativo, site público gerado no servidor; design system com 56 ícones próprios e o símbolo com 7 estados |
| Dependências | 32 pacotes Python fixados (`backend/requirements.lock`), 156 pacotes npm na trava, 471 crates Rust (só na prova de conceito); inventário de licenças em `docs/engineering/LICENSE_INVENTORY.md` |
| Qualidade | 347 testes automatizados aprovados hoje, mais 15 etapas de ponta a ponta no navegador; CI em Linux e Windows |

## 2. Código-fonte

| Área | Arquivos | Linhas | O que faz |
|---|---:|---:|---|
| `backend/foundation` | 12 | 872 | base comum: erros com código, logs JSON com correlação, configuração, banco, migrações com backup e dono, restauração, senhas (scrypt), *tokens*, saúde, base web com guarda de `Host` |
| `backend/assistant` | 32 | 1.473 | o assistente: configuração, 13 módulos com situação declarada, banco privado, API local |
| `backend/portal` | 29 + 16 modelos | 3.142 + 724 | site público e CMS: autenticação, permissões, conteúdo com versões, mídia, página inicial, downloads bloqueados, auditoria |
| `apps/assistant` | 25 | 1.883 | interface principal e console |
| `apps/admin` | 23 | 2.010 | painel administrativo |
| `packages/ui` | 12 | 1.486 | componentes compartilhados e o símbolo |
| `packages/design-tokens` | 4 fontes + gerados | 522 | fonte única de cores, tipografia, ícones e símbolo; gera CSS, TypeScript e os arquivos do Portal |
| `desktop/` | 9 | 508 | provas de conceito da casca (Tauri e QtWebEngine) e o instrumento de medição |
| `scripts/` | 5 | 633 | ponta a ponta, inventário de licenças, avisos de licença, tamanho dos pacotes |
| testes | 41 | ≈ 3.470 | Python (3 pacotes e regras do repositório) e TypeScript (3 pacotes) |

## 3. Funcionalidades

| Grupo | O que o Safra faz | Exclusivo do Safra? |
|---|---|---|
| Arquitetura | dois serviços independentes (assistente local e portal), sem nada em comum; isolamento provado por 15 testes | sim |
| API local | conversas, mensagens, projetos, memórias com lixeira, preferências, atividades, estado do sistema e dos módulos, uso de recursos, configuração, estado da IA e das ferramentas | sim |
| Conversa | guarda as mensagens e diz com clareza que não há resposta de IA nesta versão | não responde |
| Interface do assistente | início, conversas (envio, cancelamento, indicador, provedor), histórico com busca, projetos, memória com lixeira, ferramentas, IA, configurações, monitoramento, perfil, console | sim |
| Portal público | 12 páginas, homepage institucional, SEO, mapa do site, 404, sem JavaScript | sim |
| CMS e painel | páginas e notícias com versões, restauração, pré-visualização; mídia validada pelo conteúdo; categorias; página inicial; usuários, papéis e auditoria | sim |
| Segurança web | senhas scrypt (parâmetros conferidos na OWASP), sessões com prazo, CSRF, bloqueio por tentativas, CSP estrita, guarda de origem na API local | sim |
| Dados | migrações versionadas (Alembic) com backup antes de mexer, banco com dono gravado, restauração testada, PostgreSQL no Portal | sim |
| Design system | tokens, fontes livres (OFL), 56 ícones, 18 componentes, símbolo "Sulcos" com 7 estados | sim |
| Desktop | duas provas de conceito medidas no contêiner e no Windows do CI; decisão aberta | sim |

## 4. Memórias e conversas

| Tabela | Conteúdo |
|---|---|
| `conversations`, `messages` | conversas com título, projeto, arquivamento; mensagens com papel e procedência |
| `memories` | fato, episódio, procedimento, nota, lembrete; importância; projeto; exclusão lógica (lixeira) |
| `projects` | nome único, descrição, arquivamento |
| `preferences` | 5 chaves conhecidas, cada uma validada, com a origem do valor |
| `activity_events`, `log_events` | atividades visíveis (sem copiar o conteúdo privado) e eventos operacionais |

O banco fica em `%LOCALAPPDATA%\SAFRA\safra.sqlite3`. O Safra **nunca foi validado no computador do autor**: é
provável que esse banco não exista ou esteja vazio. Lacunas frente ao Jarvis: não recusa segredos ao gravar
memórias, não tem memória pessoal nem lembretes, não recupera memórias para o contexto de uma resposta.

## 5. APIs e integrações

| Item | Situação |
|---|---|
| API local do Assistant | 22 rotas em `/api/v1`, só em 127.0.0.1; pedidos que alteram dados recusados se vierem de outra origem, de outro site ou sem JSON; CSP estrita |
| API administrativa do Portal | 41 rotas em `/admin/api`, cada uma com permissão declarada e testada com cada papel |
| Site público | 7 rotas de páginas, mapa do site e `robots.txt` |
| Modelos de IA | nenhum: o gateway é declarado "não implementado" pela própria API |
| Voz, Windows | nenhum |
| Banco | SQLite no assistente; PostgreSQL 16 (CI) ou SQLite (desenvolvimento) no Portal |

## 6. Agentes e automações

Não existem. O modelo de dados prevê `tools` e `tool_executions` (risco, verificação do efeito), e a interface mostra
"nenhuma ferramenta pode ser executada nesta versão". O executor estava previsto para a Fase 7.

## 7. Banco de dados

| Banco | Tabelas | Migrações |
|---|---|---|
| Assistant | 13: `safra_service`, `app_meta`, `settings`, `preferences`, `projects`, `ai_providers`, `conversations`, `messages`, `memories`, `tools`, `tool_executions`, `activity_events`, `log_events` | Alembic `0001`, `0002`; backup verificado antes de migrar; o banco recusa outro serviço |
| Portal | 16 (contas, papéis, sessões, conteúdo e versões, mídia, downloads, auditoria, configurações públicas) | Alembic `0001`; testado também em PostgreSQL |

## 8. Interface

| Parte | Tecnologia | Avaliação |
|---|---|---|
| Interface do assistente | React 19 + TypeScript, servida pelo próprio assistente | 11 áreas e console; responsiva; acessível (axe-core sem violações nos testes); 288 kB de JS (86 kB comprimido) |
| Painel administrativo | React + TypeScript | funcional; melhorias de navegação e de hierarquia visual da Fase 3 ainda pendentes |
| Site público | HTML gerado no servidor (Jinja2), sem JavaScript | homepage institucional nova |
| Símbolo | SVG + CSS, sem laço contínuo em repouso | conceito "Sulcos" ligado ao nome "safra" |

## 9. Dependências

Python: FastAPI, Pydantic, SQLAlchemy, Alembic, uvicorn, Jinja2, psutil, psycopg (LGPL, só no servidor do Portal).
npm: React, React DOM, Vite, Vitest, Testing Library, axe-core (só testes). Fontes Inter e JetBrains Mono (OFL).
Rust: Tauri e plugins (só na prova de conceito). Nenhuma licença AGPL, SSPL ou "não comercial".

## 10. Testes e qualidade

| Suíte | Resultado em 03/12/2026 |
|---|---|
| Base | 62 aprovados |
| Assistant | 44 aprovados |
| Portal | 163 aprovados, 2 pulados (PostgreSQL; rodam no CI) |
| Isolamento e regras do repositório | 23 aprovados |
| Componentes (`@safra/ui`) | 26 aprovados |
| Painel | 15 aprovados |
| Interface do assistente | 14 aprovados |
| Ponta a ponta do Portal (navegador) | 15 de 15 etapas na última execução (16/11) |
| CI | último commit verificado: `0149c10`, 8 de 8 jobs |

## 11. Segurança

| Ponto | Situação |
|---|---|
| Separação | o portal não alcança o assistente: sem rota, banco, sessão ou credencial em comum (testado) |
| Assistente | só 127.0.0.1; guarda de `Host` contra DNS *rebinding*; guarda de origem; nada de CORS |
| Portal | modelo de ameaças com 19 ameaças, cada uma com teste; sem conta padrão; instaladores bloqueados no código |
| Segredos | nenhum no repositório (regra conferida por teste) |
| Lacunas | sessões locais do assistente previstas para a Fase 4; memória não recusa segredos |

## 12. Pontos fortes e fracos

| Fortes | Fracos |
|---|---|
| arquitetura modular com API, camadas conferidas por teste | não responde, não fala, não age: o "cérebro" ainda não existe |
| interface moderna, acessível e responsiva; design system | nunca rodou no computador do autor |
| migrações com backup, restauração testada, dono do banco | memória mais pobre que a do Jarvis |
| portal com CMS e segurança web completos | Fase 3 incompleta (painel, ponta a ponta do assistente, relatório de desempenho) |

## 13. O que o Safra traz que o Jarvis não tem, e o que falta nele

| O Safra complementa o Jarvis com | O Jarvis complementa o Safra com |
|---|---|
| API, serviços isolados, interface web moderna, portal e CMS, migrações e restauração testadas, logs estruturados, CI em Linux e Windows, inventário de licenças | o assistente de verdade: modelos, voz, memória rica, memória pessoal com lembretes, 102 habilidades, executor com permissões e verificação, análises, percepção, dados acumulados do usuário |

## 14. Limites

Nada foi validado no Windows do autor. O Portal nunca foi publicado. Os números de desempenho da interface ainda
não foram medidos (pendência da Fase 3).
