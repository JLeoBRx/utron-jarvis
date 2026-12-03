# Auditoria independente do Jarvis

| | |
|---|---|
| Data | 03/12/2026 |
| Commit auditado | `c5a3c6e` (ramo `claude/adoring-brahmagupta-vcejpt`) — o código do Jarvis não muda desde `470359f` (14/11/2026) |
| O que é "Jarvis" | tudo em `ULTRON/`: o aplicativo de desktop chamado JARVIS, depois JARVIS ULTIMATE e, desde 12/11/2026, apresentado como SAFRA 3.0. Os nomes internos continuam `ultron`/`jarvis` |
| Método | contagens por script sobre o código; esquema do banco extraído executando as próprias migrações do Jarvis num banco vazio; suíte de testes do Jarvis executada de novo; leitura do código onde o número não basta |
| Fonte complementar | `docs/architecture/LEGACY_AUDIT.md` (Fase 1) e `docs/engineering/FEATURE_INVENTORY.md` (108 funcionalidades) — números conferidos de novo abaixo |
| Regra | nada em `ULTRON/` foi alterado; nenhum dado real de usuário foi lido (os dados reais ficam no computador do autor) |

Esta auditoria não parte do princípio de que o Jarvis é o legado a ser descartado: avalia o que ele faz bem, o que faz
mal e o que só ele faz.

## 1. Resumo

| Dimensão | Situação |
|---|---|
| Código | 206 módulos Python, 46.364 linhas no pacote `ultron/`; mais 804 linhas do gateway remoto, 2.497 de ferramentas, 10.632 de testes e 7.912 de HTML, JS e CSS próprios |
| Funcionalidades | assistente completo de desktop: conversa por texto e voz, memória rica, memória pessoal com lembretes, 102 habilidades no Windows, executor com permissões, modelos locais e remotos, análises de projeto, percepção do computador, acesso remoto desenhado |
| Memórias e conversas | um banco SQLite (`%LOCALAPPDATA%\ULTRON\ultron.sqlite3`), 27 tabelas; **não há tabela de conversas**: pedidos e respostas ficam no histórico de atividades |
| APIs | **não tem API local**; tem um gateway remoto (aiohttp, 12 rotas) e um agente WebSocket, nunca implantados |
| Integrações | Ollama (local, padrão `qwen2.5:3b`), OpenAI (opcional, desligada por padrão), Stable Diffusion local (opcional), Windows (cofre, Registro, UI Automation, áudio) |
| Agentes e automações | executor único com permissões, autorização, verificação e recuperação; automações por frase; procedimentos aprendidos; lembretes recorrentes; sugestões proativas; motor de análises |
| Interface | Qt (PySide6) com 35 módulos e 14.647 linhas, cena 3D (three.js) e site remoto; identidade com personagens e temas de terceiros |
| Dependências | 19 pacotes Python obrigatórios (8 só no Windows), 1 opcional; modelos Vosk e Piper versionados (≈ 315 MB) |
| Qualidade | 475 testes aprovados hoje (§10); um processo só; sem logs estruturados nem API |

## 2. Código-fonte

| Pacote | Arquivos | Linhas | O que faz |
|---|---:|---:|---|
| `hud` | 35 | 14.647 | interface Qt, avatar 2D e 3D, telas temáticas, persona |
| `skills` | 22 | 4.560 | as 102 habilidades (20 grupos) |
| `core` | 9 | 3.312 | barramento de eventos, estado, ciclo de vida, histórico de atividades, orquestração (`neural_core.py`, 1.112 linhas) |
| `voice` | 12 | 3.265 | captura, reconhecimento, palavra de ativação, síntese, prosódia, diagnóstico, calibração |
| `secondbrain` | 9 | 2.663 | memória pessoal: registros, lembretes, notificações, busca, datas em português |
| `perception` | 15 | 1.828 | sensores de janela, processos, tela, OCR, dispositivos |
| `network` | 8 | 1.777 | inventário passivo da rede local |
| `cognition` | 9 | 1.759 | intenção por regras, raciocínio, planejamento, procedência, objetivos |
| `models` | 6 | 1.536 | clientes Ollama e OpenAI, perfis, roteamento, consumo, consentimento |
| `tardis` | 10 | 1.527 | motor de análises determinísticas e notas de projeto (nome e tema de terceiros) |
| `memory` | 12 | 1.523 | banco, migrações v1–v7, memórias semântica, episódica, procedural e de preferências, recuperação, backup, importação do JARVIS original |
| raiz | 5 | 1.209 | linha de comando, console, diagnóstico, inicialização |
| `agent` | 6 | 1.089 | executor, permissões, autonomia, verificação, recuperação |
| `imagination` | 8 | 1.071 | cenários e geração de imagens |
| `platform` | 9 | 860 | Windows: credenciais, instância única, início automático, caminhos |
| `config` | 4 | 688 | 119 configurações validadas, perfis, caminhos |
| `audio` | 3 | 551 | sons da interface |
| `personality` | 7 | 437 | identidade, tom, persona alternativa |
| `remote` | 2 | 404 | agente de saída para o gateway |
| `graph` | 3 | 372 | grafo de conceitos |
| `plugins` | 3 | 363 | carregamento de plugins do usuário |
| `privacy` | 3 | 262 | modo privacidade |
| `health` | 2 | 225 | saúde dos componentes |
| `proactive` | 2 | 218 | sugestões (sugere, não age) |
| `world` | 2 | 218 | modelo do mundo |

Fora do pacote: `gateway/` (6 arquivos, 804 linhas, mais o site estático), `tools/` (17 arquivos, 2.497 linhas:
medição, geração de documentos, montagem do pacote de entrega com verificação contra caminhos maliciosos no ZIP),
`tests/` (43 arquivos, 10.632 linhas), `plugins/` (2 exemplos), 24 documentos históricos e três gerações de
scripts `.bat` (JARVIS, ULTRON, SAFRA).

## 3. Funcionalidades

O inventário completo, item por item, com o estado de cada um, está em `docs/engineering/FEATURE_INVENTORY.md`.
Agrupado:

| Grupo | O que o Jarvis faz | Exclusivo do Jarvis? |
|---|---|---|
| Conversa | texto e voz, respostas com procedência, esclarecimento quando o pedido é ambíguo | sim (o Safra guarda mensagens, mas não responde) |
| Voz | ativação por palavra ("safra", "jarvis" e variantes) e por tecla; Vosk; Piper com SAPI de reserva; prosódia; diagnóstico em 8 etapas; calibração | sim |
| Memória | fatos, preferências, episódios, procedimentos, notas de sessão, grafo de conceitos, objetivos; recusa de segredos ao gravar | sim, na riqueza |
| Memória pessoal | tarefas, compromissos, estudos, projetos, ideias, notas, pessoas, rotinas e prazos; lembretes com recorrência, antecedência, adiamento; notificações; busca de texto completo; datas em português ("amanhã às 9") | sim |
| Ações no computador | 102 habilidades: aplicativos, navegador, arquivos (sempre pela Lixeira), sistema, áudio, janelas, dispositivos, rede, visão, Registro, desenvolvimento, automações, diagnóstico | sim |
| Segurança das ações | executor único: risco por habilidade, autorização (com prazo), confirmação, verificação do efeito, recuperação | sim |
| Modelos | Ollama local por padrão; OpenAI só com consentimento e limite de gasto; roteamento por finalidade; registro de consumo | sim |
| Análises | motor de tarefas determinísticas e notas de projeto | sim |
| Percepção | janela ativa, processos, tela, OCR, dispositivos, rede local — por sondagem periódica | sim |
| Proatividade e imaginação | sugestões, cenários, geração de imagens | sim |
| Acesso remoto | gateway com pareamento por código, anti-CSRF e limite de tentativas; agente de saída | sim, mas nunca implantado |
| Interface | Qt 2D, cena 3D, telas temáticas, bandeja, janela compacta | — |
| Entrega | instalação por `.bat`, pacote ZIP verificado | — |

## 4. Memórias e conversas

| Onde | Conteúdo |
|---|---|
| `facts`, `preferences`, `episodes`, `procedures`, `session_notes` | memória semântica, preferências (só chaves permitidas: nome, tratamento, cidade, idioma, editor, navegador…), episódios com resultado, procedimentos com contagem de sucesso, notas |
| `sb_records`, `sb_relations`, `sb_history`, `sb_reminders`, `sb_fired`, `sb_notifications` | memória pessoal com histórico de cada mudança e lembretes |
| `goals`, `graph_nodes`, `graph_edges` | objetivos e grafo de conceitos |
| `activity` | **o histórico de conversa**: cada pedido (`kind = "pedido"`) com a entrada do usuário (`input`) e a resposta que o encerrou (`result`); ações ligadas ao pedido por `parent` |
| `audit` | auditoria das ações |

Privacidade: textos que parecem segredo (senha, *token*, chave, CPF, cartão, código de verificação) são recusados
na memória e redigidos no histórico; o histórico tem retenção configurável. O Jarvis já importou uma vez o banco do
JARVIS original (`%LOCALAPPDATA%\JARVIS\assistant.sqlite3`) e marca isso na tabela `meta`
(`legacy_jarvis_imported`).

**Correção (03/12/2026, depois da primeira versão desta auditoria):** essa importação trouxe do original só os fatos,
quatro preferências e as automações. Ficaram só no `assistant.sqlite3` as notas de sessão, a memória semântica e a
episódica, os episódios e padrões aprendidos do agente, o aprendizado (episódios, estratégias, retorno) e a auditoria
— 12 tabelas ao todo, conferidas com o código do ramo `main`. O original não grava conversas: elas ficavam só na
memória do programa. Por isso o Kobi lê também o banco original (`kobi importar --jarvis-original`, ou `--detectar`).

## 5. APIs e integrações

| Item | Situação |
|---|---|
| API local para interfaces | **não existe**: a interface Qt chama objetos internos diretamente; a cena 3D usa uma ponte JavaScript |
| Gateway remoto (aiohttp) | 12 rotas: página, arquivos, saúde, sessão, pareamento por código, saída, cadastro do agente, dois WebSockets; banco próprio com 4 tabelas (`agent`, `devices`, `pairings`, `audit`); **nunca implantado** |
| Ollama | `http://127.0.0.1:11434`; modelos padrão `qwen2.5:3b` (conversa) e `qwen2.5vl:3b` (visão); erros classificados para a recuperação |
| OpenAI | provedor opcional (`allow_external_models = false` por padrão), com consentimento e limite de gasto; chave no Gerenciador de Credenciais do Windows |
| Stable Diffusion | `127.0.0.1:7860`, opcional, não verificado |
| Windows | Gerenciador de Credenciais, Registro (início automático), UI Automation, áudio, bandeja |
| Rede | testes de conectividade; inventário passivo |

## 6. Agentes e automações

| Componente | Como funciona |
|---|---|
| Executor único (`agent/execution.py`) | toda ação passa por ele: valida, consulta permissões, pede confirmação conforme o risco, executa com prazo, verifica o efeito, registra |
| Permissões e autorização | por categoria de habilidade; autorizações permanentes com prazo (arquivo `autorizacoes_permanentes.json`) |
| Autonomia e recuperação | perfis de autonomia; recuperação classificada por tipo de erro |
| Automações | tabela `automations`: frase-gatilho → habilidade com argumentos |
| Procedimentos | tabela `procedures`: passos aprendidos, com contagem de sucesso e falha |
| Lembretes | agendador da memória pessoal, com recorrência e notificações |
| Proatividade | sugere, não age |
| Análises | motor de tarefas (`tardis_tasks`) com analisadores determinísticos |
| Plugins | código Python do usuário em `%LOCALAPPDATA%\ULTRON\plugins` |

## 7. Banco de dados

SQLite em WAL, uma conexão protegida por *lock*, migrações escritas à mão (v1 a v7). Esquema extraído executando
as migrações do próprio Jarvis num banco vazio: **27 tabelas e 21 índices**.

| Grupo | Tabelas |
|---|---|
| Memória | `facts`, `preferences`, `episodes`, `procedures`, `session_notes`, `goals`, `graph_nodes`, `graph_edges` |
| Memória pessoal | `sb_records`, `sb_relations`, `sb_history`, `sb_reminders`, `sb_fired`, `sb_notifications` |
| Histórico | `activity`, `audit` |
| Automação e análises | `automations`, `tardis_tasks`, `project_notes` |
| Modelos | `model_usage` |
| Rede | `network_devices` |
| Imaginação | `creations`, `images` |
| Robô removido | `noctario_runs`, `noctario_ops` (o módulo saiu do produto; os dados continuam no banco do usuário) |
| Controle | `meta`, `schema_version` |

Outros arquivos de dados: `settings.json` (119 chaves) e cópias, `autorizacoes_permanentes.json`,
`world_model.json`, `backups\` (cópias diárias), `images\`, `exports\`, `plugins\`, `logs\`. Credenciais:
Gerenciador de Credenciais do Windows, serviço "JARVIS".

## 8. Interface

| Parte | Tecnologia | Avaliação |
|---|---|---|
| Janela principal | Qt Widgets (PySide6 6.8) | presa ao núcleo: importa 11 pacotes e chama objetos internos |
| Cena 3D | HTML/JS com three.js r170 em QtWebEngine | rende 5,3 quadros/s por software no contêiner |
| Avatar | rosto 3D e 2D, boca sincronizada | contraria a diretriz de 03/11 (sem humanoide, sem 3D) |
| Temas | personagens e nomes de obras de terceiros | contraria a diretriz de identidade própria |
| Site remoto | página estática servida pelo gateway | substituível |

## 9. Dependências

Obrigatórias: `numpy`, `psutil`, `tzdata` (Windows), `PySide6-Essentials` e `PySide6-Addons` 6.8, `vosk`,
`sounddevice`, `piper-tts`, `pyttsx3`, `pywin32`, `keyring`, `websockets`, `segno`, `mss`, `Pillow`, `pyautogui`,
`send2trash`, `pywinauto`, `pycaw`, `comtypes`. Opcional: `pytesseract`.

| Ponto de atenção | Detalhe |
|---|---|
| Licença GPL-3.0 | `piper-tts` declara GPL-3.0-or-later: distribuir o Kobi com ele exige decidir a licença (AD-17) |
| Modelos versionados | Vosk português (dois modelos) e voz Piper `pt_BR-faber-medium`: ≈ 315 MB dentro do Git |
| Só Windows | 8 dependências; parte das habilidades só se verifica no Windows |

## 10. Testes e qualidade

| Item | Valor |
|---|---|
| Suíte | `TEST_JARVIS.py` (unittest com executor próprio), 43 arquivos de teste |
| Execução nesta auditoria | 03/12/2026, commit `c5a3c6e`: **475 aprovados, 0 falhas, 1 pulado**, 195,0 s (`docs/kobi/dados/jarvis_testes_20261203.txt`) |
| O que os testes não cobrem | Windows real, microfone, alto-falante, GPU, modelo de linguagem real, uso prolongado |
| Pontos fracos medidos | ativação por voz "Safra" em 2–4 % das frases sintéticas ("Jarvis", 17–18 %); recuperação de memória por paráfrase 45 %; tudo carrega na abertura; sensores por sondagem; um processo só |

## 11. Segurança

| Ponto | Situação |
|---|---|
| Segredos | nenhum no código versionado (a chave da OpenAI fica no cofre do Windows); a memória recusa segredos |
| Ações | executor único com permissões e verificação — o melhor ativo de segurança dos dois projetos |
| Rede | nada escuta na rede por padrão; o gateway remoto existe mas nunca foi publicado |
| Riscos | identidade de terceiros; um processo só (falha da interface derruba o núcleo); banco de um escritor só |

## 12. Pontos fortes e fracos

| Fortes | Fracos |
|---|---|
| lógica de negócio madura e testada: executor, permissões, memória, memória pessoal, intenção em português, voz diagnosticável | monólito sem API; interface presa ao núcleo |
| funciona offline e de graça com Ollama | identidade e temas de terceiros; avatar 3D contrário à diretriz |
| dados do usuário acumulados (memórias, lembretes, histórico) | sem conversas como entidade; ativação por voz fraca para nomes novos |
| recusa de segredos e redação no histórico | migrações à mão, sem dono do banco nem teste de restauração |

## 13. Limites

Nada foi executado no Windows. O conteúdo real do banco do autor é desconhecido: a importação para o Kobi é
desenhada a partir do esquema real (extraído das migrações) e ensaiada com bancos de exemplo.
