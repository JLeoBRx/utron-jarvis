"""Modelo de dados do Assistant (docs/architecture/DATA_MODEL.md). Banco privado e local; datas em UTC.

Origem dos dados (AD-27): conversas, memórias e projetos dizem de onde vieram ("kobi" ou o código do projeto de
origem, definidos em ``kobi.migration.sources``); o vínculo exato com o registro de origem fica em ``import_links``.
Nenhuma tabela guarda segredo: provedores de IA referenciam a credencial pelo NOME dela no cofre do sistema.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, Index, Integer, MetaData, String, Text, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

NAMING = {"ix": "ix_%(table_name)s_%(column_0_N_name)s", "uq": "uq_%(table_name)s_%(column_0_N_name)s",
          "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s", "pk": "pk_%(table_name)s"}
Stamp = DateTime(timezone=True)


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING)


class Setting(Base):
    """Configuração do aplicativo alterável em uso (a do processo vem de variáveis de ambiente)."""
    __tablename__ = "settings"
    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    value: Mapped[Any] = mapped_column(JSON, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(Stamp, nullable=False, default=utcnow)


class Preference(Base):
    """Preferência do usuário, declarada por ele ou aprendida (com a origem registrada)."""
    __tablename__ = "preferences"
    key: Mapped[str] = mapped_column(String(120), primary_key=True)
    value: Mapped[Any] = mapped_column(JSON, nullable=False)
    source: Mapped[str] = mapped_column(String(16), nullable=False, default="user")          # user | learned | import
    updated_at: Mapped[datetime] = mapped_column(Stamp, nullable=False, default=utcnow)


class Project(Base):
    __tablename__ = "projects"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False, unique=True)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="active")         # active | archived
    created_at: Mapped[datetime] = mapped_column(Stamp, nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(Stamp, nullable=False, default=utcnow)
    archived_at: Mapped[datetime | None] = mapped_column(Stamp)
    origin: Mapped[str] = mapped_column(String(16), nullable=False, default="kobi", server_default="kobi")


class AiProvider(Base):
    __tablename__ = "ai_providers"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    kind: Mapped[str] = mapped_column(String(16), nullable=False)                             # local | remote
    base_url: Mapped[str] = mapped_column(String(300), nullable=False, default="")
    default_model: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    priority: Mapped[int] = mapped_column(Integer, nullable=False, default=100)
    allows_private: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)      # pode receber conteúdo privado?
    credential_ref: Mapped[str] = mapped_column(String(120), nullable=False, default="")      # NOME no cofre; nunca o segredo
    created_at: Mapped[datetime] = mapped_column(Stamp, nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(Stamp, nullable=False, default=utcnow)


class Conversation(Base):
    __tablename__ = "conversations"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    project_id: Mapped[int | None] = mapped_column(ForeignKey("projects.id", ondelete="SET NULL"), index=True)
    started_at: Mapped[datetime] = mapped_column(Stamp, nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(Stamp, nullable=False, default=utcnow, index=True)
    archived_at: Mapped[datetime | None] = mapped_column(Stamp)
    origin: Mapped[str] = mapped_column(String(16), nullable=False, default="kobi", server_default="kobi")


class Message(Base):
    __tablename__ = "messages"
    __table_args__ = (Index("ix_messages_conversation_id_created_at", "conversation_id", "created_at"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    conversation_id: Mapped[int] = mapped_column(ForeignKey("conversations.id", ondelete="CASCADE"), nullable=False)
    role: Mapped[str] = mapped_column(String(16), nullable=False)                             # user | assistant | system | tool
    content: Mapped[str] = mapped_column(Text, nullable=False)
    provenance: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)    # de onde veio a resposta
    provider_id: Mapped[int | None] = mapped_column(ForeignKey("ai_providers.id", ondelete="SET NULL"))
    created_at: Mapped[datetime] = mapped_column(Stamp, nullable=False, default=utcnow)


class Memory(Base):
    __tablename__ = "memories"
    __table_args__ = (Index("ix_memories_kind_deleted_at", "kind", "deleted_at"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    kind: Mapped[str] = mapped_column(String(16), nullable=False)        # fact | episode | procedure | note | reminder
    content: Mapped[str] = mapped_column(Text, nullable=False)
    data: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    project_id: Mapped[int | None] = mapped_column(ForeignKey("projects.id", ondelete="SET NULL"), index=True)
    source: Mapped[str] = mapped_column(String(16), nullable=False, default="user")           # user | assistant | import
    importance: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(Stamp, nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(Stamp, nullable=False, default=utcnow)
    deleted_at: Mapped[datetime | None] = mapped_column(Stamp)                                # exclusão lógica (lixeira)
    origin: Mapped[str] = mapped_column(String(16), nullable=False, default="kobi", server_default="kobi")


class Tool(Base):
    __tablename__ = "tools"
    name: Mapped[str] = mapped_column(String(80), primary_key=True)
    category: Mapped[str] = mapped_column(String(40), nullable=False)
    risk: Mapped[str] = mapped_column(String(8), nullable=False, default="none")              # none | low | medium | high
    enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    description: Mapped[str] = mapped_column(String(300), nullable=False, default="")
    updated_at: Mapped[datetime] = mapped_column(Stamp, nullable=False, default=utcnow)


class ToolExecution(Base):
    __tablename__ = "tool_executions"
    __table_args__ = (Index("ix_tool_executions_status_requested_at", "status", "requested_at"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    tool_name: Mapped[str] = mapped_column(ForeignKey("tools.name", ondelete="RESTRICT"), nullable=False, index=True)
    conversation_id: Mapped[int | None] = mapped_column(ForeignKey("conversations.id", ondelete="SET NULL"), index=True)
    arguments: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="pending")
    result: Mapped[dict[str, Any] | None] = mapped_column(JSON)
    error: Mapped[str] = mapped_column(Text, nullable=False, default="")
    verified: Mapped[bool | None] = mapped_column(Boolean)                                    # o efeito foi conferido?
    requested_at: Mapped[datetime] = mapped_column(Stamp, nullable=False, default=utcnow)
    started_at: Mapped[datetime | None] = mapped_column(Stamp)
    finished_at: Mapped[datetime | None] = mapped_column(Stamp)


class ActivityEvent(Base):
    """Histórico de atividades visível ao usuário: pedidos, ações, confirmações, falhas."""
    __tablename__ = "activity_events"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    kind: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    origin: Mapped[str] = mapped_column(String(32), nullable=False, default="")
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    state: Mapped[str] = mapped_column(String(16), nullable=False, default="done")
    detail: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    ref_type: Mapped[str] = mapped_column(String(32), nullable=False, default="")
    ref_id: Mapped[str] = mapped_column(String(64), nullable=False, default="")
    at: Mapped[datetime] = mapped_column(Stamp, nullable=False, default=utcnow, index=True)


class LogEvent(Base):
    """Eventos operacionais consultáveis pelo console (com retenção). O log completo fica em arquivo."""
    __tablename__ = "log_events"
    __table_args__ = (Index("ix_log_events_level_at", "level", "at"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    level: Mapped[str] = mapped_column(String(8), nullable=False)
    component: Mapped[str] = mapped_column(String(64), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    data: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    correlation_id: Mapped[str] = mapped_column(String(32), nullable=False, default="")
    at: Mapped[datetime] = mapped_column(Stamp, nullable=False, default=utcnow)


# ------------------------------------------------------------------ importação de conhecimento (AD-27)
class ImportBatch(Base):
    """Uma importação de um banco de origem: quando, de onde (com o SHA-256 do arquivo) e o relatório."""
    __tablename__ = "import_batches"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    origin: Mapped[str] = mapped_column(String(16), nullable=False)                           # código da origem
    source_path: Mapped[str] = mapped_column(Text, nullable=False)
    source_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    source_version: Mapped[str] = mapped_column(String(32), nullable=False, default="")
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="applied")         # applied | failed
    report: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    started_at: Mapped[datetime] = mapped_column(Stamp, nullable=False, default=utcnow)
    finished_at: Mapped[datetime | None] = mapped_column(Stamp)


class ImportLink(Base):
    """Procedência: este registro do Kobi veio daquele registro da origem. Garante que importar de novo não duplica."""
    __tablename__ = "import_links"
    __table_args__ = (UniqueConstraint("origin", "source_table", "source_id"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    batch_id: Mapped[int] = mapped_column(ForeignKey("import_batches.id", ondelete="CASCADE"), nullable=False, index=True)
    origin: Mapped[str] = mapped_column(String(16), nullable=False)
    source_table: Mapped[str] = mapped_column(String(64), nullable=False)
    source_id: Mapped[str] = mapped_column(String(128), nullable=False)
    target_table: Mapped[str] = mapped_column(String(64), nullable=False)
    target_id: Mapped[str] = mapped_column(String(64), nullable=False)


class ImportConflict(Base):
    """Informação conflitante entre origens: fica registrada até o usuário escolher. Nada é decidido em silêncio."""
    __tablename__ = "import_conflicts"
    __table_args__ = (Index("ix_import_conflicts_status", "status"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    batch_id: Mapped[int] = mapped_column(ForeignKey("import_batches.id", ondelete="CASCADE"), nullable=False)
    kind: Mapped[str] = mapped_column(String(32), nullable=False)                             # preferencia | projeto
    key: Mapped[str] = mapped_column(String(200), nullable=False)
    current_value: Mapped[Any] = mapped_column(JSON, nullable=True)
    incoming_value: Mapped[Any] = mapped_column(JSON, nullable=True)
    origin: Mapped[str] = mapped_column(String(16), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="open")            # open | resolved
    resolution: Mapped[str] = mapped_column(String(32), nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(Stamp, nullable=False, default=utcnow)
    resolved_at: Mapped[datetime | None] = mapped_column(Stamp)


class ImportedRecord(Base):
    """Registro da origem que ainda não tem destino no Kobi (objetivos, grafo, automações…), guardado inteiro e
    consultável — nada se perde enquanto o módulo correspondente não existe."""
    __tablename__ = "imported_records"
    __table_args__ = (Index("ix_imported_records_origin_source_table", "origin", "source_table"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    batch_id: Mapped[int] = mapped_column(ForeignKey("import_batches.id", ondelete="CASCADE"), nullable=False)
    origin: Mapped[str] = mapped_column(String(16), nullable=False)
    source_table: Mapped[str] = mapped_column(String(64), nullable=False)
    source_id: Mapped[str] = mapped_column(String(128), nullable=False)
    payload: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(Stamp, nullable=False, default=utcnow)

