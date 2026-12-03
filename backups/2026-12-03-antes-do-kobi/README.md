# Backup antes da fusão no Kobi — 03/12/2026

Esta pasta fica **fora das pastas de trabalho do Kobi** (`backend/`, `apps/`, `packages/`, `desktop/`) e registra o
estado exato do Jarvis e do Safra antes de qualquer alteração da fusão.

## 1. O que está preservado e onde

| Parte | Onde está | Conferência |
|---|---|---|
| Código, documentação e configuração versionados do **Jarvis** (`ULTRON/`, `JARVIS_FINAL.zip`, `SEGURANCA_BACKUP/`, `README-SEGURANCA.md`, CI do Jarvis) | commit `c5a3c6e3132b698d4405aa291e498dbcc4f92810` do Git | 539 arquivos, 330,0 MB — SHA-256 de cada um em `MANIFESTO.csv` |
| Código, documentação e configuração versionados do **Safra** (`backend/`, `apps/`, `packages/`, `desktop/`, `docs/`, `scripts/`, `tests/`, CI do Safra, travas) | mesmo commit | 291 arquivos, 1,6 MB |
| Arquivos da raiz (`README.md`, `CHANGELOG.md`, `.gitignore`) | mesmo commit | 3 arquivos |
| Código do **JARVIS original** (pasta `JARVIS/`, removida deste ramo no commit `d77db35` e intacta no ramo `main`) | commit `53e5a312ee454a6a1910b61c32ce301b3e38db15` do Git (ramo `main`) | 281 arquivos, 321,7 MB — SHA-256 em `MANIFESTO-JARVIS-ORIGINAL.csv` (acrescentado depois, ainda em 03/12/2026) |
| **Dados reais** do Jarvis e do Safra (bancos, conversas, memórias, lembretes, configurações, imagens, *logs*) | **só no seu computador** — este repositório nunca recebeu esses dados, e não deve receber | ver §3 |
| Credenciais (chave da OpenAI e *token* do agente, no Gerenciador de Credenciais do Windows, serviço do Jarvis) | **onde já estão**: a fusão não lê, não move e não apaga | o backup local lista só os nomes |

O manifesto não duplica os arquivos dentro do Git: o legado tem 315 MB de modelos de voz, e o GitHub recusa
arquivos acima de 100 MB. O conteúdo está no próprio Git, no commit acima, e o manifesto permite provar que uma
restauração é idêntica byte a byte.

## 2. Teste de restauração (feito em 03/12/2026)

Cada projeto foi reconstruído do Git numa pasta nova e conferido contra o manifesto:

| Projeto | Restaurados | Iguais ao manifesto | Ausentes | Diferentes |
|---|---:|---:|---:|---:|
| Jarvis | 539 | 539 | 0 | 0 |
| Safra | 291 | 291 | 0 | 0 |
| Raiz | 3 | 3 | 0 | 0 |
| JARVIS original (`main`) | 281 | 281 | 0 | 0 |

Também conferido: o *checkout* atual bate com o manifesto (539 de 539 no Jarvis, com os `.bat` em CRLF, como o
`.gitattributes` manda), e uma alteração proposital num arquivo restaurado foi detectada.

```text
python scripts/backup/manifesto.py restaurar --commit c5a3c6e --projeto jarvis --para PASTA_NOVA
python scripts/backup/manifesto.py verificar --manifesto backups/2026-12-03-antes-do-kobi/MANIFESTO.csv --pasta PASTA_NOVA --projeto jarvis
```

Restaurar só uma parte, direto pelo Git: `git checkout c5a3c6e -- ULTRON/` (ou qualquer caminho). O JARVIS original:
`python scripts/backup/manifesto.py restaurar --commit 53e5a31 --para PASTA_NOVA`, conferido com
`MANIFESTO-JARVIS-ORIGINAL.csv`.

## 3. Dados do seu computador — **falta você rodar**

Nenhum computador seu estava conectado a esta sessão, então o backup dos dados reais não pôde ser feito daqui. A
ferramenta está pronta e foi ensaiada com pastas simuladas (12 testes, um deles só no Windows):

1. Feche o Jarvis.
2. Na pasta do repositório, rode `scripts\backup\FAZER_BACKUP_ANTES_DO_KOBI.bat`
   (ou `py -3 scripts\backup\backup_local.py criar --projeto .`).
3. O backup vai para `%USERPROFILE%\Backups\Kobi\antes-da-fusao-AAAAMMDD-HHMMSS`, fora do projeto e das pastas de
   dados, e é conferido logo em seguida. A ferramenta recusa um destino dentro de uma origem.

| O que entra | Como |
|---|---|
| `%LOCALAPPDATA%\ULTRON` (banco `ultron.sqlite3`, backups, `settings.json`, autorizações, modelo do mundo, imagens, exportações, plugins, *logs*) | bancos pela API de backup do SQLite (cópia consistente), com `integrity_check` e contagem de linhas por tabela |
| `%LOCALAPPDATA%\JARVIS` (banco do assistente original) | idem |
| `Imagens\JARVIS` (capturas de tela) | cópia com SHA-256 |
| `%LOCALAPPDATA%\SAFRA` e `%LOCALAPPDATA%\SAFRA-Portal` | idem |
| a pasta local do repositório, com `.git` (histórico e alterações ainda não enviadas) | cópia com SHA-256, sem ambientes virtuais nem caches |
| arquivos que parecem conter credencial | **só criptografados com o DPAPI do Windows** (abre apenas com o seu usuário, no seu Windows); nunca em texto claro |

Conferir depois: `py -3 scripts\backup\backup_local.py verificar PASTA_DO_BACKUP`. Restaurar numa pasta nova (nunca
sobre os originais): `... restaurar PASTA_DO_BACKUP --para PASTA_NOVA`.

Limite honesto: o DPAPI e o inventário do Windows (`cmdkey`, Registro) só existem no Windows. O DPAPI de verdade é
testado no Windows do CI (criptografa, nenhuma credencial em claro, conferência e restauração idênticas); fora do
Windows, com um protetor simulado. O inventário do Windows não tem teste automático: o backup registra o que achar.

## 4. Proteção adicional sugerida

Você já criou antes um ramo de segurança (`safety/backup-before-phase-7-8-20261029`). O equivalente agora seria
um ramo `safety/backup-antes-do-kobi-20261203` apontando para `c5a3c6e`. Esta sessão não cria ramos remotos sem a
sua autorização; com ela, é um único comando:

```text
git push origin c5a3c6e3132b698d4405aa291e498dbcc4f92810:refs/heads/safety/backup-antes-do-kobi-20261203
```

## 5. Regra

Nem o Jarvis (`ULTRON/`), nem os dados locais, nem este backup são apagados até a migração ser validada no seu
computador.
