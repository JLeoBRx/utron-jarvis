"""Gravação no banco central do Kobi: procedência, idempotência, conflitos, recusa de segredos e simulação (AD-27).

Regras:
* cada registro importado ganha um vínculo (``import_links``) com o registro de origem; se o vínculo já existe, o
  registro não é importado de novo;
* preferência com valor diferente do que o Kobi já tem vira **conflito** (o valor atual fica até você escolher); o
  mesmo conflito vindo de mais de uma origem é registrado uma vez só;
* projeto com o mesmo nome em duas origens vira um projeto só; descrições diferentes viram conflito;
* memória igual (mesmo tipo e mesmo texto) a outra já existente não é duplicada: o vínculo aponta para a existente;
* texto que parece segredo não entra; nos registros arquivados, só os trechos que parecem segredo são redigidos;
* em simulação, tudo é calculado dentro de uma transação desfeita no fim — o banco não muda.
"""
from __future__ import annotations

import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from kobi_foundation import errors

from ..memory.preferences import PREFERENCES, _validate as validate_preference
from ..memory.privacy import looks_secret, redact
from ..storage.models import (ActivityEvent, Conversation, ImportBatch, ImportConflict, ImportedRecord, ImportLink, Memory,
                              Message, Preference, Project, utcnow)
from .extract import Extract, MemoryItem, read_jarvis, read_jarvis_original, read_safra
from .sources import ORIGIN_LABELS, ORIGINAL_VERSION, SOURCE_LABELS, SourceInfo, snapshot

READERS = {"jarvis": read_jarvis, "jarvis-original": read_jarvis_original, "safra": read_safra}

MEMORY_KINDS = {"fact", "episode", "procedure", "note", "reminder"}


def _normal(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip().casefold()


class _Writer:
    def __init__(self, db: Session, source: SourceInfo, batch: ImportBatch) -> None:
        self.db, self.origin, self.batch = db, source.origin, batch
        self.report: dict[str, Any] = {
            "origem": source.origin, "fonte": source.kind, "rotulo": source.label, "arquivo": str(source.path),
            "sha256": source.sha256, "versao_do_esquema": source.version,
            "criados": {"conversas": 0, "mensagens": 0, "memorias": 0, "projetos": 0, "preferencias": 0, "atividades": 0,
                        "registros_arquivados": 0},
            "ja_importados": 0, "unidos_a_existentes": 0, "recusados_por_parecer_segredo": 0, "vazios_ignorados": 0,
            "conflitos": 0, "arquivados_por_tabela": {}, "avisos": []}

    # ----------------------------------------------------------- procedência
    def linked(self, table: str, source_id: str) -> ImportLink | None:
        return self.db.scalar(select(ImportLink).where(ImportLink.origin == self.origin, ImportLink.source_table == table,
                                                       ImportLink.source_id == str(source_id)))

    def link(self, table: str, source_id: str, target_table: str, target_id: Any) -> None:
        self.db.add(ImportLink(batch_id=self.batch.id, origin=self.origin, source_table=table, source_id=str(source_id),
                               target_table=target_table, target_id=str(target_id)))
        self.db.flush()

    def conflict(self, kind: str, key: str, current: Any, incoming: Any) -> None:
        self.db.flush()
        same = self.db.scalars(select(ImportConflict).where(ImportConflict.status == "open", ImportConflict.kind == kind,
                                                            ImportConflict.key == key)).all()
        if any(c.incoming_value == incoming for c in same):
            return                                          # a mesma escolha já está esperando por você
        self.db.add(ImportConflict(batch_id=self.batch.id, kind=kind, key=key, current_value=current,
                                   incoming_value=incoming, origin=self.origin))
        self.report["conflitos"] += 1

    def project_id(self, ref: tuple[str, str] | None) -> int | None:
        if not ref:
            return None
        found = self.linked(*ref)
        return int(found.target_id) if found and found.target_table == "projects" else None

    # ----------------------------------------------------------- tipos
    def preferences(self, items) -> None:
        for item in items:
            if self.linked(item.source_table, item.source_id):
                self.report["ja_importados"] += 1
                continue
            if item.key not in PREFERENCES:
                self.report["avisos"].append(f"preferência sem equivalente no Kobi: {item.key}")
                continue
            try:
                value = validate_preference(item.key, item.value)
            except errors.KobiError:
                self.report["avisos"].append(f"preferência com valor inválido para o Kobi: {item.key}")
                continue
            current = self.db.get(Preference, item.key)
            if current is None:
                self.db.add(Preference(key=item.key, value=value, source="import"))
                self.report["criados"]["preferencias"] += 1
            elif current.value != value:
                self.conflict("preferencia", item.key, current.value, value)
            self.link(item.source_table, item.source_id, "preferences", item.key)

    def projects(self, items) -> None:
        for item in items:
            if self.linked(item.source_table, item.source_id):
                self.report["ja_importados"] += 1
                continue
            name = (item.name or "").strip()[:120]
            if not name:
                self.report["vazios_ignorados"] += 1
                continue
            description = "" if looks_secret(item.description) else (item.description or "").strip()[:2000]
            existing = self.db.scalar(select(Project).where(func.lower(Project.name) == name.lower()))
            if existing is not None:
                self.report["unidos_a_existentes"] += 1
                if description and existing.description and _normal(description) != _normal(existing.description):
                    self.conflict("projeto", existing.name, existing.description, description)
                elif description and not existing.description:
                    existing.description = description
                target = existing
            else:
                target = Project(name=name, description=description, origin=self.origin,
                                 status="archived" if item.archived else "active",
                                 archived_at=utcnow() if item.archived else None,
                                 created_at=item.created_at or utcnow(), updated_at=item.created_at or utcnow())
                self.db.add(target)
                self.db.flush()
                self.report["criados"]["projetos"] += 1
            self.link(item.source_table, item.source_id, "projects", target.id)

    def memories(self, items: list[MemoryItem]) -> None:
        for item in items:
            if self.linked(item.source_table, item.source_id):
                self.report["ja_importados"] += 1
                continue
            content = (item.content or "").strip()
            if not content:
                self.report["vazios_ignorados"] += 1
                continue
            if looks_secret(content):
                self.report["recusados_por_parecer_segredo"] += 1
                continue
            kind = item.kind if item.kind in MEMORY_KINDS else "note"
            same = self.db.scalar(select(Memory).where(Memory.kind == kind, Memory.deleted_at.is_(None))
                                  .where(func.lower(Memory.content) == content.lower()))
            if same is not None:
                self.report["unidos_a_existentes"] += 1
                self.link(item.source_table, item.source_id, "memories", same.id)
                continue
            memory = Memory(kind=kind, content=content[:5000], data=redact({**item.data, "origem": self.origin}),
                            project_id=self.project_id(item.project), source="import", importance=item.importance,
                            created_at=item.created_at or utcnow(), updated_at=item.updated_at or item.created_at or utcnow(),
                            deleted_at=item.deleted_at, origin=self.origin)
            self.db.add(memory)
            self.db.flush()
            self.report["criados"]["memorias"] += 1
            self.link(item.source_table, item.source_id, "memories", memory.id)

    def conversations(self, items) -> None:
        for item in items:
            found = self.linked(item.source_table, item.source_id)
            if found is not None:
                conversation = self.db.get(Conversation, int(found.target_id))
            else:
                conversation = Conversation(title=(item.title or "Conversa importada")[:200], origin=self.origin,
                                            project_id=self.project_id(item.project),
                                            started_at=item.started_at or utcnow(),
                                            updated_at=item.updated_at or item.started_at or utcnow(),
                                            archived_at=utcnow() if item.archived else None)
                self.db.add(conversation)
                self.db.flush()
                self.link(item.source_table, item.source_id, "conversations", conversation.id)
                self.report["criados"]["conversas"] += 1
            for message in item.messages:
                if self.linked(message.source_table, message.source_id):
                    self.report["ja_importados"] += 1
                    continue
                content = (message.content or "").strip()
                if not content:
                    self.report["vazios_ignorados"] += 1
                    continue
                if looks_secret(content):
                    self.report["recusados_por_parecer_segredo"] += 1
                    continue
                row = Message(conversation_id=conversation.id, role=message.role if message.role in
                              ("user", "assistant", "system", "tool") else "system", content=content,
                              provenance={**message.provenance, "origem": self.origin, "importado": True},
                              created_at=message.created_at or utcnow())
                self.db.add(row)
                self.db.flush()
                self.link(message.source_table, message.source_id, "messages", row.id)
                self.report["criados"]["mensagens"] += 1

    def activities(self, items) -> None:
        for item in items:
            if self.linked(item.source_table, item.source_id):
                self.report["ja_importados"] += 1
                continue
            title = "Atividade importada (texto redigido)" if looks_secret(item.title) else (item.title or "")[:300]
            event = ActivityEvent(kind=(item.kind or "sistema")[:32], origin=self.origin, title=title or "Atividade importada",
                                  state=(item.state or "")[:16] or "done", detail={"importado": True},
                                  at=item.at or utcnow())
            self.db.add(event)
            self.db.flush()
            self.link(item.source_table, item.source_id, "activity_events", event.id)
            self.report["criados"]["atividades"] += 1

    def archived(self, items) -> None:
        for item in items:
            if self.linked(item.source_table, item.source_id):
                self.report["ja_importados"] += 1
                continue
            record = ImportedRecord(batch_id=self.batch.id, origin=self.origin, source_table=item.source_table,
                                    source_id=item.source_id, payload=redact(item.payload))
            self.db.add(record)
            self.db.flush()
            self.link(item.source_table, item.source_id, "imported_records", record.id)
            self.report["criados"]["registros_arquivados"] += 1
            table = self.report["arquivados_por_tabela"]
            table[item.source_table] = table.get(item.source_table, 0) + 1


def import_source(db: Session, source: SourceInfo, con) -> dict[str, Any]:
    """Importa um banco de origem (já em cópia instantânea) dentro da transação de ``db``. Quem chama confirma ou desfaz."""
    extract: Extract = READERS[source.kind](con)
    batch = ImportBatch(origin=source.origin, source_path=str(source.path), source_sha256=source.sha256,
                        source_version=source.version, status="applied", report={})
    db.add(batch)
    db.flush()
    writer = _Writer(db, source, batch)
    # ordem importa: projetos antes do que aponta para eles
    writer.preferences(extract.preferences)
    writer.projects(extract.projects)
    writer.memories(extract.memories)
    writer.conversations(extract.conversations)
    writer.activities(extract.activities)
    writer.archived(extract.archived)
    batch.report = writer.report
    batch.finished_at = utcnow()
    return writer.report


def run_import(factory, sources: list[tuple[str, Path]], *, dry_run: bool, database: Path | None,
               backups_dir: Path) -> list[dict[str, Any]]:
    """Importa todas as origens numa só transação: tudo ou nada.

    Simulação: calcula tudo e desfaz no fim (o banco do Kobi não muda). Importação real: antes de gravar, faz backup
    conferido do banco do Kobi.
    """
    from contextlib import ExitStack

    from kobi_foundation import backup

    with ExitStack() as stack:
        opened = [stack.enter_context(snapshot(path, expected)) for expected, path in sources]
        if not dry_run and database is not None and database.is_file():
            backup.backup_sqlite(database, backups_dir, reason="antes-da-importacao", prefix="kobi")
        db: Session = factory()
        try:
            reports = [import_source(db, info, con) for info, con in opened]
            for report in reports:
                report["simulacao"] = dry_run
            if dry_run:
                db.rollback()
            else:
                db.commit()
            return reports
        except BaseException:
            db.rollback()
            raise
        finally:
            db.close()


# ----------------------------------------------------------------- consultas e resolução de conflitos
def batches(db: Session) -> list[dict[str, Any]]:
    rows = db.scalars(select(ImportBatch).order_by(ImportBatch.started_at.desc(), ImportBatch.id.desc()))
    return [{"id": b.id, "origin": b.origin,
             "origin_label": SOURCE_LABELS["jarvis-original"] if b.source_version == ORIGINAL_VERSION
             else ORIGIN_LABELS.get(b.origin, b.origin),
             "source_path": b.source_path, "source_sha256": b.source_sha256, "source_version": b.source_version,
             "status": b.status, "report": b.report, "started_at": b.started_at.isoformat(),
             "finished_at": b.finished_at.isoformat() if b.finished_at else None} for b in rows]


def conflicts(db: Session, status: str = "open") -> list[dict[str, Any]]:
    rows = db.scalars(select(ImportConflict).where(ImportConflict.status == status).order_by(ImportConflict.id))
    return [{"id": c.id, "kind": c.kind, "key": c.key, "current_value": c.current_value,
             "incoming_value": c.incoming_value, "origin": c.origin, "origin_label": ORIGIN_LABELS.get(c.origin, c.origin),
             "status": c.status, "resolution": c.resolution, "created_at": c.created_at.isoformat()} for c in rows]


def resolve(db: Session, conflict_id: int, choice: str) -> dict[str, Any]:
    """``keep`` mantém o valor atual; ``incoming`` aplica o valor importado. Fica registrado quem venceu."""
    conflict = db.get(ImportConflict, conflict_id)
    if conflict is None:
        raise errors.NotFound("O conflito não existe.")
    if conflict.status != "open":
        raise errors.Conflict("Este conflito já foi resolvido.")
    if choice not in ("keep", "incoming"):
        raise errors.InvalidInput("Escolha 'keep' (manter o atual) ou 'incoming' (usar o importado).")
    if choice == "incoming":
        if conflict.kind == "preferencia":
            row = db.get(Preference, conflict.key)
            value = validate_preference(conflict.key, conflict.incoming_value)
            if row is None:
                db.add(Preference(key=conflict.key, value=value, source="import"))
            else:
                row.value, row.source, row.updated_at = value, "import", utcnow()
        elif conflict.kind == "projeto":
            project = db.scalar(select(Project).where(func.lower(Project.name) == conflict.key.lower()))
            if project is not None:
                project.description, project.updated_at = str(conflict.incoming_value or ""), utcnow()
    conflict.status, conflict.resolution, conflict.resolved_at = "resolved", choice, datetime.now(timezone.utc)
    db.flush()
    return {"id": conflict.id, "status": conflict.status, "resolution": conflict.resolution}


def archived_summary(db: Session) -> list[dict[str, Any]]:
    rows = db.execute(select(ImportedRecord.origin, ImportedRecord.source_table, func.count())
                      .group_by(ImportedRecord.origin, ImportedRecord.source_table)
                      .order_by(ImportedRecord.origin, ImportedRecord.source_table))
    return [{"origin": o, "origin_label": ORIGIN_LABELS.get(o, o), "table": t, "count": n} for o, t, n in rows]


def default_sources(env: dict[str, str], home: Path) -> dict[str, Path]:
    """Onde os bancos ficam por padrão no Windows (e o equivalente fora dele)."""
    local = Path(env.get("LOCALAPPDATA") or home / "AppData" / "Local")
    return {"jarvis": local / "ULTRON" / "ultron.sqlite3", "jarvis-original": local / "JARVIS" / "assistant.sqlite3",
            "safra": local / "SAFRA" / "safra.sqlite3"}
