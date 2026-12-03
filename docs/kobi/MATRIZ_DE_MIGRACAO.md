# Matriz de aproveitamento: Jarvis + Safra → Kobi IA

Data: 03/12/2026. Base: `AUDITORIA_JARVIS.md` e `AUDITORIA_SAFRA.md` (mesmo commit, `c5a3c6e`).

**Classificação**

| Situação | Significado |
|---|---|
| **Migrar diretamente** | o código entra no Kobi como está; muda só o nome |
| **Adaptar** | o código entra reescrito dentro dos módulos do Kobi, levando os testes de origem como especificação |
| **Reconstruir** | refeito do zero; o original fica como referência |
| **Descartar** | não entra no Kobi; continua preservado no backup e no histórico do Git |

## 1. Matriz principal

| Componente | Origem | Situação | Destino no Kobi | Por quê |
|---|---|---|---|---|
| Memória | Jarvis + Safra | **Adaptar** | `kobi.memory` — memória central única | a estrutura vem do Safra (migrações, API, lixeira, projetos); a riqueza vem do Jarvis (tipos de memória, memória pessoal, lembretes, recusa de segredos, recuperação). Os dados dos dois são importados com a origem marcada |
| Interface | Safra (a do Jarvis sai) | **Migrar diretamente** a do Safra; **Descartar** a do Jarvis | `apps/kobi` + `packages/ui` | a interface Qt e 3D do Jarvis contraria a diretriz (sem 3D, sem humanoide) e está presa ao núcleo; a do Safra é web, acessível e falada pela API. A paridade de funções da interface do Jarvis continua listada no inventário |
| APIs | Safra (o Jarvis não tem API local) | **Migrar diretamente** a API local e a administrativa; **Reconstruir** o acesso remoto depois | `kobi.api`, `kobi_portal.api` | só o Safra tem API com contrato, guarda de origem e testes por rota; o gateway remoto do Jarvis nunca foi publicado e fica como referência |
| Agentes | Jarvis | **Adaptar** | `kobi.tools` (executor único) e `kobi.intelligence` (intenção, planejamento, proatividade, análises) | o Safra não tem agentes; o executor do Jarvis, com permissões, confirmação, verificação e recuperação, é o melhor ativo de segurança dos dois projetos |
| Banco de dados | Jarvis + Safra | **Adaptar** | um banco central do Kobi (`kobi.sqlite3`), com as migrações do Safra; o Portal mantém banco próprio | um só banco para o assistente (nada de bancos paralelos). O do Portal continua separado porque é outro servidor e guarda só conteúdo público (AD-02, mantida). Ver comparação em §3.1 |
| Automações | Jarvis | **Adaptar** | `kobi.tools` (automações por frase, procedimentos) e `kobi.memory` (lembretes) | só o Jarvis tem automações; entram depois do executor, para que toda automação passe por ele |

## 2. Matriz completa

### 2.1 Núcleo e dados

| Componente | Origem | Situação | Destino |
|---|---|---|---|
| Base comum (erros, logs JSON, configuração, banco, migrações, backup e restauração, senhas, saúde, guarda de `Host`) | Safra | Migrar diretamente | `kobi_foundation` |
| Configuração do processo | Safra (variáveis) e Jarvis (`settings.json`, 119 chaves) | Adaptar | `kobi.core` para o processo; preferências no banco; chaves úteis do Jarvis (modelo, voz, ativação) importadas, as demais listadas no relatório de importação |
| Migrações | Safra (Alembic, dono do banco, backup antes) e Jarvis (à mão, v1–v7) | Adaptar | `kobi.storage` com Alembic; o esquema do Jarvis vira fonte de importação |
| Backup do banco | Safra (API de backup do SQLite, conferência, restauração testada) e Jarvis (cópias diárias) | Adaptar | base do Safra + política diária do Jarvis |
| Conversas e histórico | Safra (conversas e mensagens) e Jarvis (atividades do tipo "pedido") | Adaptar | **histórico único**: conversas do Kobi; o Jarvis importado como conversas arquivadas por dia, com a origem marcada |
| Projetos | Safra (projetos) e Jarvis (`project_notes`, registros pessoais do tipo projeto) | Adaptar | `kobi.projects`; mesmo nome nos dois vira um projeto só, e diferenças de descrição viram conflito para você resolver |
| Preferências e perfil | Safra (5 chaves validadas) e Jarvis (nome, tratamento, cidade, idioma, editor, navegador) | Adaptar | preferências do Kobi; valores diferentes para a mesma chave viram conflito, nunca sobrescrita silenciosa |
| Memórias (fatos, episódios, procedimentos, notas) | Jarvis e Safra | Adaptar | `kobi.memory` |
| Banco do JARVIS original (`assistant.sqlite3`), importado só em parte pelo Jarvis | Jarvis (original) | Adaptar | `kobi.migration`: fatos, memória semântica, notas de sessão e preferências viram memória; o resto é guardado inteiro |
| Memória pessoal e lembretes | Jarvis | Adaptar | `kobi.memory`, com agendador |
| Recusa de segredos na memória | Jarvis | Migrar diretamente | `kobi.memory` e o importador |
| Recuperação de memória para o contexto | Jarvis (45 % de acerto por paráfrase) | Reconstruir | busca de texto completo agora; busca semântica local e gratuita depois |
| Grafo de conceitos, objetivos | Jarvis | Adaptar (depois) | dados preservados no banco do Kobi desde já (registros importados) |

### 2.2 Inteligência, ferramentas e voz

| Componente | Origem | Situação | Destino |
|---|---|---|---|
| Gerenciador de modelos | Jarvis (Ollama, OpenAI opcional, roteador por finalidade, perfis, consumo, consentimento, limite de gasto) e Safra (tabela de provedores, estado declarado) | Adaptar | `kobi.ai_gateway`: **Ollama local primeiro (gratuito)**; provedores remotos só com consentimento e para conteúdo não privado |
| Intenção por regras em português | Jarvis | Adaptar | `kobi.intelligence` |
| Raciocínio, planejamento, proatividade | Jarvis | Adaptar (depois) | `kobi.intelligence` |
| Análises de projeto (motor com nome de terceiros) | Jarvis | Adaptar, sem o tema | `kobi.intelligence` (análises) |
| Executor único, permissões, autorização, verificação, recuperação | Jarvis | Adaptar | `kobi.tools` + `kobi.security` |
| 102 habilidades | Jarvis | Adaptar, uma a uma, com teste no Windows | `kobi.tools` |
| Automações por frase e procedimentos | Jarvis | Adaptar | `kobi.tools` |
| Plugins do usuário | Jarvis | Reconstruir, com isolamento | `kobi.tools` (extensões) |
| Voz: Vosk, Piper, SAPI, prosódia, diagnóstico em 8 etapas | Jarvis | Adaptar | `kobi.voice`; a palavra "Kobi" precisa de nova calibração (a ativação por nomes novos foi fraca no Jarvis) |
| Modelos de voz versionados (≈ 315 MB) | Jarvis | Migrar diretamente, por caminho configurado | `kobi.voice`; saem do Git numa fase posterior |
| Percepção (janelas, processos, tela, OCR) | Jarvis | Reconstruir, por eventos | `kobi.platform` (depois) |
| Inventário da rede local | Jarvis | Adaptar (depois) | `kobi.platform` |
| Imaginação e geração de imagens (Stable Diffusion local) | Jarvis | Adaptar como opcional (depois) | `kobi.intelligence` |
| Persona com nome de personagem | Jarvis | Descartar | — (o tom e a forma de tratamento ficam nas preferências) |
| Modo privacidade | Jarvis | Adaptar | `kobi.security` |

### 2.3 Interfaces, serviços e entrega

| Componente | Origem | Situação | Destino |
|---|---|---|---|
| Interface web do assistente e console | Safra | Migrar diretamente | `apps/kobi` |
| Design system (tokens, fontes, 56 ícones, 18 componentes) | Safra | Migrar diretamente | `packages/ui`, `packages/design-tokens` |
| Símbolo "Sulcos" | Safra | Migrar diretamente, **com decisão aberta** | o conceito nasceu do nome "safra"; ver §5 |
| Interface Qt, avatar 2D e 3D, cena three.js, telas temáticas | Jarvis | Descartar | — |
| Portal público, CMS, painel administrativo | Safra | Migrar diretamente | `kobi_portal` + `apps/admin`: o site público do Kobi |
| Autenticação web, papéis, auditoria | Safra | Migrar diretamente | `kobi_portal`; base das sessões locais do assistente |
| Acesso remoto (gateway, agente, pareamento por código) | Jarvis | Reconstruir (fase de publicação) | `kobi.api` + `kobi.security`; desligado por padrão |
| Site da "ORBE" | Jarvis | Descartar | — |
| Casca do desktop | Safra (provas de conceito) e Jarvis (janela Qt, bandeja) | Adaptar depois da decisão AD-07 | `desktop/` |
| Instalação e pacote | Jarvis (`.bat`, ZIP verificado contra caminhos maliciosos) e Safra (inventário de licenças, publicação bloqueada) | Adaptar | instalador do Kobi (fase de publicação) |
| Credenciais | Jarvis (cofre do Windows, serviço "JARVIS") | Adaptar | o Kobi lê do cofre e regrava sob o próprio nome quando precisar; nunca em arquivo |
| Testes | Jarvis (475) e Safra (347) | Adaptar | os do Safra seguem; os do Jarvis viram a especificação de cada módulo portado |
| CI | Jarvis (`jarvis-validation.yml`) e Safra (`safra-ci.yml`) | Adaptar | um CI do Kobi em Linux e Windows; o do Jarvis continua enquanto o legado existir |
| Documentação | ambos | Adaptar | `docs/` do Kobi; documentos históricos preservados como estão |
| Robô Noctário | Jarvis (já removido do produto) | Descartar | dados preservados no banco do Kobi como registros importados |

**Fora do escopo:** o ramo `claude/youthful-cerf-o5ql0g` ("Central de Estudos") é outro produto, criado por outra
sessão a partir de `main`. Não é Jarvis nem Safra: não foi auditado, não foi misturado e não foi alterado.

## 3. Implementações duplicadas: comparação e escolha

Critérios: qualidade (clareza, testes), desempenho, segurança, manutenção.

### 3.1 Banco e migrações

| Critério | Jarvis | Safra | Escolha |
|---|---|---|---|
| Qualidade | migrações à mão, 27 tabelas, uma conexão com *lock* | Alembic, modelos tipados, teste que compara migração e modelo | **Safra** |
| Desempenho | adequado (WAL) | adequado (WAL) | empate |
| Segurança | sem dono do banco | dono gravado, recusa banco de outro serviço, backup antes de migrar, restauração testada | **Safra** |
| Manutenção | difícil de evoluir | migrações com retorno | **Safra** |

### 3.2 Memória

| Critério | Jarvis | Safra | Escolha |
|---|---|---|---|
| Qualidade | rica (8 tipos, memória pessoal, lembretes, grafo), 34 testes | simples (5 tipos, lixeira, projetos), testada pela API | **semântica do Jarvis sobre a estrutura do Safra** |
| Desempenho | busca de texto completo; recuperação por paráfrase fraca (45 %) | sem recuperação | Jarvis, a melhorar |
| Segurança | recusa segredos ao gravar | não recusa | **Jarvis** |
| Manutenção | ciclo `memory` ↔ `graph` | camadas conferidas por teste | **Safra** |

### 3.3 Histórico de conversas

| Critério | Jarvis | Safra | Escolha |
|---|---|---|---|
| Modelo | pedidos e respostas dentro do histórico de atividades | conversas e mensagens como entidades, com busca e arquivamento | **Safra** |
| Privacidade | redige segredos no histórico | o histórico de atividades não copia o conteúdo | ambos; o Kobi aplica os dois |

### 3.4 Acesso a modelos

| Critério | Jarvis | Safra | Escolha |
|---|---|---|---|
| Funcionalidade | Ollama + OpenAI, roteamento, consentimento, limite de gasto, consumo | só o estado | **Jarvis** |
| Contrato | clientes próprios sobre `urllib`, sem contrato único | contrato previsto, tabela de provedores sem segredo | **contrato do Safra com a lógica do Jarvis** |
| Custo | local e gratuito por padrão | — | **Ollama primeiro** |

### 3.5 Saúde, métricas e logs

| Critério | Jarvis | Safra | Escolha |
|---|---|---|---|
| Logs | texto | JSON com correlação e mascaramento de segredos | **Safra** |
| Saúde e recursos | internos, sem exportação | pela API, no console | **Safra**, com as métricas do Jarvis |

### 3.6 Interface

| Critério | Jarvis | Safra | Escolha |
|---|---|---|---|
| Qualidade | Qt preso ao núcleo, 14.647 linhas | web pela API, testada com axe-core | **Safra** |
| Desempenho | cena 3D a 5,3 quadros/s por software; 24 temporizadores | sem laço em repouso; 86 kB de JS comprimido | **Safra** |
| Diretriz | 3D e humanoide (proibidos desde 03/11) | 2D/2.5D | **Safra** |

### 3.7 Configuração e backup

| Critério | Jarvis | Safra | Escolha |
|---|---|---|---|
| Configuração | 119 chaves num arquivo, validadas, com migração de versões antigas | processo por variáveis + preferências no banco | **Safra**, importando as chaves úteis do Jarvis |
| Backup | cópia diária | cópia conferida, que nunca sobrescreve, com restauração testada | **Safra**, com a frequência diária do Jarvis |

### 3.8 Testes

| Critério | Jarvis | Safra | Escolha |
|---|---|---|---|
| Quantidade e cobertura | 475, foco em regra de negócio | 347 + ponta a ponta, foco em API, segurança e interface | **os dois**: os do Jarvis acompanham cada módulo portado |

## 4. Arquitetura do Kobi

```
                       COMPUTADOR DO USUÁRIO                                   INTERNET
 ┌───────────────────────────────────────────────────────────────┐   ┌──────────────────────────┐
 │  apps/kobi — interface principal e console (React)            │   │ kobi_portal — site e CMS │
 │        │ API local (127.0.0.1)                                │   │  banco próprio, só       │
 │  kobi — o assistente                                          │   │  conteúdo público        │
 │   core · storage · security · monitoring · platform           │   │  sem ligação com o       │
 │   memory (memória central + histórico único)                  │   │  assistente              │
 │   ai_gateway (gerenciador de modelos: Ollama primeiro)        │   └──────────────────────────┘
 │   tools (executor único + habilidades + automações)           │
 │   intelligence (intenção, agentes, análises) · voice          │
 │   projects · communication · migration (importação) · api     │
 │        │                                                      │
 │  kobi.sqlite3 — banco central único                           │
 │        ▲ leitura apenas                                       │
 │  dados do Jarvis (ultron.sqlite3) · dados do Safra (safra.sqlite3) │
 └───────────────────────────────────────────────────────────────┘
```

`kobi_foundation` é a base comum dos dois serviços. O Jarvis (`ULTRON/`) continua intacto e executável até a
validação do Kobi; o Kobi só **lê** os dados dele.

## 5. Decisões abertas

| Decisão | Situação padrão adotada | Quem decide |
|---|---|---|
| O Portal continua como site público do Kobi? | sim, como módulo separado (AD-02 mantida) | você |
| Símbolo: manter "Sulcos" (nascido do nome "safra") ou novo estudo para "Kobi"? | mantido provisoriamente, abstrato e original | você |
| Palavra de ativação "Kobi" | prevista; exige medir a taxa de acerto antes de ativar por voz | medição + você |
| Casca do desktop (AD-07) | aberta | medição no seu Windows |
| Licença (AD-17), por causa da voz GPL-3.0 | aberta; publicação de instaladores bloqueada | você |
| Provedores remotos pagos | desligados por padrão: o Kobi prioriza o gratuito (Ollama local) | você |
| Verificar a marca "Kobi" antes de publicar | pendente | você |
