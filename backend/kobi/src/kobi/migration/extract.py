"""Leitura dos bancos de origem para uma forma comum (o que o Kobi sabe gravar). Só leitura; nenhuma regra de escrita.

Cada item carrega a tabela e o identificador de origem: é isso que vira a procedência (``import_links``) e o que
impede duplicar numa segunda importação.
"""
from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

# --------------------------------------------------------------- forma comum
JARVIS_PREFERENCE_MAP = {"profile_name": "nome", "address_me_as": "tratamento"}
JARVIS_PREFERENCE_LABELS = {"city": "Cidade", "language": "Idioma", "preferred_editor": "Editor preferido",
                            "preferred_browser": "Navegador preferido"}
JARVIS_RECORD_KINDS = {"task": "Tarefa", "event": "Compromisso", "study": "Estudo", "project": "Projeto", "idea": "Ideia",
                       "note": "Nota", "person": "Pessoa", "routine": "Rotina", "deadline": "Prazo"}
# tabelas sem destino no Kobi ainda: guardadas inteiras como registros importados
JARVIS_ARCHIVED = ("goals", "graph_nodes", "graph_edges", "automations", "tardis_tasks", "model_usage", "network_devices",
                   "creations", "images", "audit", "sb_relations", "sb_history", "sb_fired", "sb_notifications",
                   "noctario_runs", "noctario_ops", "meta")
SAFRA_ARCHIVED = ("settings", "ai_providers", "tools", "tool_executions", "log_events", "app_meta")
# Jarvis original: estas viram memória e preferência; todas as outras tabelas do arquivo são guardadas inteiras
ORIGINAL_MAPPED = {"memories", "semantic_memory", "session_notes", "preferences"}
ORIGINAL_PREFIX = "original."               # procedência separada da do Jarvis atual (há tabelas de mesmo nome)


@dataclass
class Item:
    source_table: str
    source_id: str


@dataclass
class PreferenceItem(Item):
    key: str
    value: Any


@dataclass
class ProjectItem(Item):
    name: str
    description: str
    created_at: datetime | None = None
    archived: bool = False


@dataclass
class MemoryItem(Item):
    kind: str
    content: str
    data: dict[str, Any] = field(default_factory=dict)
    importance: int = 0
    created_at: datetime | None = None
    updated_at: datetime | None = None
    deleted_at: datetime | None = None
    project: tuple[str, str] | None = None          # (tabela, id) do projeto na origem


@dataclass
class MessageItem(Item):
    role: str
    content: str
    created_at: datetime | None = None
    provenance: dict[str, Any] = field(default_factory=dict)


@dataclass
class ConversationItem(Item):
    title: str
    started_at: datetime | None = None
    updated_at: datetime | None = None
    archived: bool = True
    project: tuple[str, str] | None = None
    messages: list[MessageItem] = field(default_factory=list)


@dataclass
class ActivityItem(Item):
    kind: str
    title: str
    state: str
    at: datetime | None = None


@dataclass
class ArchivedItem(Item):
    payload: dict[str, Any]


@dataclass
class Extract:
    preferences: list[PreferenceItem] = field(default_factory=list)
    projects: list[ProjectItem] = field(default_factory=list)
    memories: list[MemoryItem] = field(default_factory=list)
    conversations: list[ConversationItem] = field(default_factory=list)
    activities: list[ActivityItem] = field(default_factory=list)
    archived: list[ArchivedItem] = field(default_factory=list)


# --------------------------------------------------------------- utilidades
def _epoch(value: Any) -> datetime | None:
    if value in (None, "", 0):
        return None
    try:
        return datetime.fromtimestamp(float(value), tz=timezone.utc)
    except (TypeError, ValueError, OverflowError, OSError):
        return None


def _iso(value: Any) -> datetime | None:
    if not value:
        return None
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    try:
        parsed = datetime.fromisoformat(str(value))
    except ValueError:
        return None
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)


def _json(value: Any) -> Any:
    if isinstance(value, (bytes, bytearray)):
        return value.decode("utf-8", "replace")
    if isinstance(value, str):
        try:
            return json.loads(value)
        except ValueError:
            return value
    return value


class _Row(dict):
    """Linha de origem. Coluna que não existe (versão mais antiga do esquema) vale None em vez de quebrar a leitura."""

    def __missing__(self, key: str) -> None:
        return None


def _rows(con: sqlite3.Connection, table: str, order: str = "rowid") -> list[_Row]:
    if not con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone():
        return []
    columns = {r[1] for r in con.execute(f'PRAGMA table_info("{table}")')}
    order = order if order in columns else "rowid"
    try:
        cursor = con.execute(f'SELECT rowid AS _rowid, * FROM "{table}" ORDER BY {order}')
    except sqlite3.OperationalError:                        # tabela sem rowid
        cursor = con.execute(f'SELECT * FROM "{table}"')
        names = [d[0] for d in cursor.description]
        return [_Row({"_rowid": n, **dict(zip(names, values))}) for n, values in enumerate(cursor, 1)]
    names = [d[0] for d in cursor.description]
    return [_Row(zip(names, values)) for values in cursor]


def _tables(con: sqlite3.Connection) -> list[str]:
    return [r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' "
                                      "ORDER BY name")]


def _fact(subject: Any, fact: Any) -> str:
    subject, fact = str(subject or "").strip(), str(fact or "").strip()
    return fact if not subject or subject.lower() in fact.lower() else f"{subject}: {fact}"


def _archive(con: sqlite3.Connection, tables: tuple[str, ...]) -> list[ArchivedItem]:
    items = []
    for table in tables:
        for row in _rows(con, table):
            payload = {k: _json(row[k]) for k in row.keys() if k != "_rowid"}
            items.append(ArchivedItem(table, str(row["_rowid"]), payload))
    return items


def _importance(value: Any) -> int:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return 0
    return max(0, min(3, round(number * 3 if number <= 1 else number)))


# --------------------------------------------------------------- Jarvis
def read_jarvis(con: sqlite3.Connection) -> Extract:
    out = Extract()
    for row in _rows(con, "preferences"):
        value = _json(row["value"])
        if row["name"] in JARVIS_PREFERENCE_MAP:
            out.preferences.append(PreferenceItem("preferences", row["name"], JARVIS_PREFERENCE_MAP[row["name"]], value))
        else:
            label = JARVIS_PREFERENCE_LABELS.get(row["name"], row["name"])
            out.memories.append(MemoryItem("preferences", row["name"], "fact", f"{label}: {value}",
                                           {"preferencia": row["name"]}, updated_at=_epoch(row["updated_at"])))
    for row in _rows(con, "facts"):
        subject = (row["subject"] or "").strip()
        out.memories.append(MemoryItem("facts", str(row["id"]), "fact", _fact(subject, row["fact"]),
                                       {"assunto": subject, "confianca": row["confidence"], "fonte": row["source"]},
                                       created_at=_epoch(row["created_at"]), updated_at=_epoch(row["updated_at"])))
    for row in _rows(con, "episodes"):
        out.memories.append(MemoryItem("episodes", str(row["id"]), "episode", row["summary"],
                                       {"tipo": row["kind"], "acoes": _json(row["actions"]), "resultado": row["outcome"],
                                        "sucesso": row["success"], "evidencias": _json(row["evidence"])},
                                       importance=_importance(row["importance"]), created_at=_epoch(row["started_at"]),
                                       updated_at=_epoch(row["finished_at"] or row["started_at"])))
    for row in _rows(con, "procedures"):
        content = row["name"] + (f" — quando: {row['trigger']}" if row["trigger"] else "")
        out.memories.append(MemoryItem("procedures", str(row["id"]), "procedure", content,
                                       {"passos": _json(row["steps"]), "sucessos": row["success_count"],
                                        "falhas": row["failure_count"], "ativo": bool(row["enabled"])},
                                       created_at=_epoch(row["created_at"]), updated_at=_epoch(row["last_used"])))
    for row in _rows(con, "session_notes"):
        out.memories.append(MemoryItem("session_notes", str(row["id"]), "note", row["note"],
                                       created_at=_epoch(row["created_at"])))
    reminders: dict[str, list[dict]] = {}
    for row in _rows(con, "sb_reminders"):
        reminders.setdefault(row["record_id"], []).append(
            {"quando": row["at_local"], "fuso": row["tz"], "proximo": (_epoch(row["next_at"]) or "") and _epoch(row["next_at"]).isoformat(),
             "recorrencia": row["recurrence"], "estado": row["status"]})
    for row in _rows(con, "sb_records", order="seq"):
        if row["kind"] == "project":
            out.projects.append(ProjectItem("sb_records", row["id"], row["title"], row["body"] or "",
                                            _epoch(row["created_at"]), archived=row["archived_at"] is not None))
            continue
        due = _epoch(row["due_at"])
        kind = "reminder" if (due or row["recurrence"] or row["id"] in reminders) else "note"
        content = row["title"] + (f"\n\n{row['body']}" if row["body"] else "")
        data = {"tipo_original": row["kind"], "tipo": JARVIS_RECORD_KINDS.get(row["kind"], row["kind"]),
                "estado": row["status"], "prioridade": row["priority"], "prazo_local": row["due_local"],
                "prazo": due.isoformat() if due else None, "recorrencia": row["recurrence"], "etiquetas": _json(row["tags"]),
                "concluido_em": (_epoch(row["completed_at"]) or None) and _epoch(row["completed_at"]).isoformat(),
                "lembretes": reminders.get(row["id"], [])}
        out.memories.append(MemoryItem("sb_records", row["id"], kind, content, data,
                                       importance=max(0, min(3, int(row["priority"] or 2) - 1)),
                                       created_at=_epoch(row["created_at"]), updated_at=_epoch(row["updated_at"]),
                                       deleted_at=_epoch(row["deleted_at"]),
                                       project=("sb_records", row["project_id"]) if row["project_id"] else None))
    for row in _rows(con, "project_notes"):
        name = (row["project"] or "").strip()
        if name:
            out.projects.append(ProjectItem("project_notes:projeto", name.lower(), name, ""))
        out.memories.append(MemoryItem("project_notes", str(row["id"]), "note", row["text"], {"tipo": row["kind"]},
                                       created_at=_epoch(row["created"]),
                                       project=("project_notes:projeto", name.lower()) if name else None))
    days: dict[str, ConversationItem] = {}
    for row in _rows(con, "activity", order="started_at"):
        at = _epoch(row["started_at"])
        if row["kind"] != "pedido":
            out.activities.append(ActivityItem("activity", row["id"], row["kind"], row["title"], row["state"], at))
            continue
        day = (datetime.fromtimestamp(float(row["started_at"])).date().isoformat() if row["started_at"] else "sem-data")
        conversation = days.get(day)
        if conversation is None:
            label = datetime.fromisoformat(day).strftime("%d/%m/%Y") if day != "sem-data" else "sem data"
            conversation = days[day] = ConversationItem("activity:dia", day, f"Conversas de {label}", at, at)
        conversation.updated_at = _epoch(row["finished_at"] or row["updated_at"]) or at
        text = (row["input"] or row["title"] or "").strip()
        if text:
            conversation.messages.append(MessageItem("activity:pedido", row["id"], "user", text, at,
                                                     {"origem": "jarvis", "canal": row["origin"]}))
        # a resposta dita ao usuário: em "result"; quando o pedido falhou, o Jarvis guarda o que disse em "error"
        answer = (row["result"] or (row["error"] if row["state"] == "falhou" else "") or "").strip()
        if answer:
            conversation.messages.append(MessageItem("activity:resposta", row["id"], "assistant", answer,
                                                     _epoch(row["finished_at"] or row["updated_at"]) or at,
                                                     {"origem": "jarvis", "estado": row["state"]}))
    out.conversations = list(days.values())
    out.archived = _archive(con, JARVIS_ARCHIVED)
    return out


# --------------------------------------------------------------- Jarvis original
def read_jarvis_original(con: sqlite3.Connection) -> Extract:
    """O JARVIS original (``assistant.sqlite3``). O Jarvis atual importou dele só os fatos, quatro preferências e as
    automações; aqui vem o resto. Fatos, memória semântica e notas de sessão viram memória; nome e tratamento viram
    preferências; cidade e idioma viram fatos; tudo o mais (automações, episódios do agente, padrões aprendidos,
    aprendizado, auditoria…) é guardado inteiro. O original não gravava conversas: elas ficavam só na memória do
    programa enquanto ele estava aberto."""
    out = Extract()
    for row in _rows(con, "preferences"):
        name, value = str(row["name"] or ""), str(row["value"] or "").strip()      # texto simples, sem JSON
        if name in JARVIS_PREFERENCE_MAP:
            out.preferences.append(PreferenceItem(ORIGINAL_PREFIX + "preferences", name, JARVIS_PREFERENCE_MAP[name], value))
        elif name in JARVIS_PREFERENCE_LABELS:
            out.memories.append(MemoryItem(ORIGINAL_PREFIX + "preferences", name, "fact",
                                           f"{JARVIS_PREFERENCE_LABELS[name]}: {value}", {"preferencia": name}))
        else:                                                                  # personalidade e afins: configuração
            out.archived.append(ArchivedItem(ORIGINAL_PREFIX + "preferences", name, {"name": name, "value": value}))
    for row in _rows(con, "memories"):
        subject, at = (row["subject"] or "").strip(), _iso(row["updated_at"])
        out.memories.append(MemoryItem(ORIGINAL_PREFIX + "memories", subject or f"#{row['_rowid']}", "fact",
                                       _fact(subject, row["fact"]), {"assunto": subject}, created_at=at, updated_at=at))
    for row in _rows(con, "semantic_memory"):
        key, at = (row["key"] or "").strip(), _epoch(row["updated"])
        out.memories.append(MemoryItem(ORIGINAL_PREFIX + "semantic_memory", key or f"#{row['_rowid']}", "fact",
                                       _fact(key, row["value"]), {"assunto": key, "confianca": row["confidence"]},
                                       created_at=at, updated_at=at))
    for row in _rows(con, "session_notes"):
        out.memories.append(MemoryItem(ORIGINAL_PREFIX + "session_notes", str(row["_rowid"]), "note", row["note"] or "",
                                       created_at=_iso(row["created_at"])))
    for item in _archive(con, tuple(t for t in _tables(con) if t not in ORIGINAL_MAPPED)):
        item.source_table = ORIGINAL_PREFIX + item.source_table
        out.archived.append(item)
    return out


# --------------------------------------------------------------- Safra
def read_safra(con: sqlite3.Connection) -> Extract:
    out = Extract()
    for row in _rows(con, "preferences"):
        out.preferences.append(PreferenceItem("preferences", row["key"], row["key"], _json(row["value"])))
    for row in _rows(con, "projects"):
        out.projects.append(ProjectItem("projects", str(row["id"]), row["name"], row["description"] or "",
                                        _iso(row["created_at"]), archived=row["status"] == "archived"))
    for row in _rows(con, "memories"):
        out.memories.append(MemoryItem("memories", str(row["id"]), row["kind"], row["content"], _json(row["data"]) or {},
                                       importance=int(row["importance"] or 0), created_at=_iso(row["created_at"]),
                                       updated_at=_iso(row["updated_at"]), deleted_at=_iso(row["deleted_at"]),
                                       project=("projects", str(row["project_id"])) if row["project_id"] else None))
    messages: dict[int, list[MessageItem]] = {}
    for row in _rows(con, "messages", order="created_at, id"):
        provenance = _json(row["provenance"]) or {}
        messages.setdefault(row["conversation_id"], []).append(
            MessageItem("messages", str(row["id"]), row["role"], row["content"], _iso(row["created_at"]),
                        {**(provenance if isinstance(provenance, dict) else {}), "origem": "safra"}))
    for row in _rows(con, "conversations"):
        out.conversations.append(ConversationItem("conversations", str(row["id"]), row["title"] or "Conversa sem título",
                                                  _iso(row["started_at"]), _iso(row["updated_at"]),
                                                  archived=row["archived_at"] is not None,
                                                  project=("projects", str(row["project_id"])) if row["project_id"] else None,
                                                  messages=messages.get(row["id"], [])))
    for row in _rows(con, "activity_events"):
        out.activities.append(ActivityItem("activity_events", str(row["id"]), row["kind"], row["title"], row["state"],
                                           _iso(row["at"])))
    out.archived = _archive(con, SAFRA_ARCHIVED)
    return out
