# Kobi — backend

O assistente. Roda **no computador do usuário**, com banco privado (um arquivo SQLite) e API que só escuta em
`127.0.0.1`. Não conhece o Kobi Portal e funciona sem ele.

| Módulo | Situação |
|---|---|
| `core` (configuração do processo) | implementado e testado |
| `storage` (migrações do banco privado) | implementado e testado |
| `api` (aplicação, rota de saúde, linha de comando) | implementado e testado |
| `security`, `monitoring`, `platform`, `memory`, `ai_gateway`, `voice`, `communication`, `projects`, `tools`, `intelligence` | planejados: só o pacote e a responsabilidade |

```text
pip install -e ../foundation -e ".[dev]"
pytest                          testes
kobi --check         valida a configuração, migra o banco (com backup) e informa a saúde
kobi                 inicia a API em http://127.0.0.1:47800
```

| Variável | Padrão | Observação |
|---|---|---|
| `KOBI_ENVIRONMENT` | `development` | `development`, `test`, `staging`, `production` |
| `KOBI_DATA_DIR` | `%LOCALAPPDATA%\Kobi` ou `~/.local/share/kobi` | pasta nova; a do legado nunca é alterada |
| `KOBI_DATABASE_URL` | SQLite em `KOBI_DATA_DIR` | só SQLite local é aceito |
| `KOBI_API_HOST` | `127.0.0.1` | só endereços deste computador são aceitos |
| `KOBI_API_PORT` | `47800` | |
| `KOBI_LOG_LEVEL`, `KOBI_LOG_TO_FILE`, `KOBI_MIGRATE_ON_START` | `INFO`, `true`, `true` | |

## Importar o conhecimento dos projetos anteriores

```text
kobi importar --detectar                 simulação: mostra o que seria importado, sem gravar nada
kobi importar --detectar --aplicar       importa (backup do banco do Kobi antes; os originais só são lidos)
kobi importar --help                     caminho de cada banco de origem e relatório em JSON
```

Módulo `kobi.migration` (AD-27). Conflitos aparecem no console, em "Conhecimento importado".

