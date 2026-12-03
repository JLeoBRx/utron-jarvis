"""Migração de conhecimento (AD-27): Jarvis e Safra para o banco central do Kobi, com origem, sem duplicar,
com conflitos registrados e sem tocar nos originais.

Os bancos de ensaio do Jarvis usam o esquema real (jarvis_esquema_v7.sql, gerado pelas migrações do próprio Jarvis);
o do Safra é criado pelas migrações 0001 e 0002 com o nome de dono que o Safra usava.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from kobi.api.app import create_app
from kobi.migration import cli as import_cli
from kobi.migration.service import run_import
from kobi.migration.sources import SourceError, snapshot
from kobi.storage import MIGRATIONS
from kobi.storage.db import make_session_factory
from kobi.storage.models import (ActivityEvent, Conversation, ImportBatch, ImportConflict, ImportedRecord, ImportLink, Memory,
                                 Message, Preference, Project)
from kobi_foundation import backup, migrations
from kobi_foundation.database import make_engine, sqlite_path

SCHEMA = (Path(__file__).parent / "jarvis_esquema_v7.sql").read_text(encoding="utf-8")
DAY1 = time.mktime((2026, 11, 12, 9, 0, 0, 0, 0, -1))
DAY2 = time.mktime((2026, 11, 13, 20, 30, 0, 0, 0, -1))


def make_jarvis(path: Path) -> Path:
    con = sqlite3.connect(path)
    con.executescript(SCHEMA)
    con.executemany("INSERT INTO schema_version(version) VALUES (?)", [(v,) for v in range(1, 8)])
    t = DAY1
    con.executemany("INSERT INTO facts(id, subject, fact, source, confidence, created_at, updated_at, access_count) VALUES (?,?,?,?,?,?,?,0)", [
        (1, "usuário", "O usuário mora em Recife", "user", 0.9, t, t),
        (2, "banco", "minha senha do banco é 1234", "user", 0.9, t, t),
        (3, "café", "Prefere café sem açúcar", "user", 0.8, t, t)])
    con.executemany("INSERT INTO preferences(name, value, updated_at) VALUES (?,?,?)", [
        ("profile_name", json.dumps("Ana Clara"), t), ("address_me_as", json.dumps("Ana"), t), ("city", json.dumps("Recife"), t)])
    con.execute("INSERT INTO episodes(id, kind, summary, actions, outcome, success, evidence, context, started_at, finished_at, importance) "
                "VALUES (1, 'tarefa', 'Organizou os arquivos do TCC', '[]', 'concluído', 1, '[]', '{}', ?, ?, 0.66)", (t, t + 60))
    con.execute("INSERT INTO procedures(id, name, trigger, steps, source, success_count, failure_count, enabled, created_at) "
                "VALUES (1, 'Backup semanal', 'toda sexta', '[\"copiar a pasta\"]', 'user', 3, 0, 1, ?)", (t,))
    con.execute("INSERT INTO session_notes(id, note, created_at) VALUES (1, 'Revisar o capítulo 2', ?)", (t,))
    base = "(seq, id, kind, title, body, status, priority, due_local, due_at, all_day, end_local, tz, recurrence, project_id, tags, origin, origin_detail, confirmed, confidence, data, search_text, created_at, updated_at, deleted_at)"
    con.executemany(f"INSERT INTO sb_records{base} VALUES (?,?,?,?,?,'open',?,?,?,0,'','America/Sao_Paulo','',?,'[]','user','',1,1.0,'{{}}','',?,?,?)", [
        (1, "p1", "project", "TCC 2027", "Trabalho de conclusão", 2, "", None, None, t, t, None),
        (2, "r1", "task", "Entregar o capítulo 1", "", 3, "2026-12-10 09:00", DAY2 + 86400 * 20, "p1", t, t, None),
        (3, "r2", "idea", "Tema alternativo", "usar visão computacional", 2, "", None, None, t, t, t + 5)])
    con.execute("INSERT INTO sb_reminders(id, record_id, at_local, tz, next_at, leads, recurrence, status, repeats, created_at, updated_at, pinned) "
                "VALUES ('rem1', 'r1', '2026-12-10 09:00', 'America/Sao_Paulo', ?, '[]', '', 'active', 0, ?, ?, 0)", (DAY2 + 86400 * 20, t, t))
    con.execute("INSERT INTO project_notes(id, project, kind, text, data, created, source) VALUES (1, 'Casa', 'decisao', 'Trocar o chuveiro', '{}', ?, 'user')", (t,))
    activity = "(id, kind, origin, title, input, state, result, error, parent, ref, detail, started_at, updated_at, finished_at)"
    con.executemany(f"INSERT INTO activity{activity} VALUES (?,?,?,?,?,?,?,?,'','','{{}}',?,?,?)", [
        ("a1", "pedido", "voz", "que horas são?", "que horas são?", "concluido", "São 9h.", "", DAY1, DAY1 + 2, DAY1 + 2),
        ("a2", "pedido", "texto", "abre o bloco de notas", "abre o bloco de notas", "concluido", "Abri o Bloco de Notas.", "", DAY1 + 60, DAY1 + 62, DAY1 + 62),
        ("a3", "acao", "agente", "Abrir aplicativo: notepad", "", "verificado", "", "", DAY1 + 61, DAY1 + 62, DAY1 + 62),
        ("a4", "pedido", "texto", "resuma meu dia", "resuma meu dia", "falhou", "", "O modelo local não respondeu.", DAY2, DAY2 + 1, DAY2 + 1),
        ("a6", "pedido", "texto", "e o clima?", "e o clima?", "cancelado", "", "", DAY2 + 5, DAY2 + 6, DAY2 + 6)])
    con.execute("INSERT INTO goals(id, description, priority, status, confidence, risk, source, created_at, updated_at, tasks, dependencies, evidence, result, history) "
                "VALUES ('g1', 'Terminar o TCC', 1, 'ativo', 0.7, 'baixo', 'user', ?, ?, '[]', '[]', '[]', '', '[]')", (t, t))
    con.execute("INSERT INTO automations(name, trigger_text, tool_name, arguments, enabled) VALUES ('relatorio', 'gera o relatório', 'web.open_url', ?, 1)",
                (json.dumps({"url": "https://exemplo.test", "token": "abcdef123456"}),))
    con.execute("INSERT INTO noctario_runs(id, started, finished, duration_s, result, source, params, crossings, losses, samples, summary) "
                "VALUES (1, ?, ?, 12.5, 'ok', 'teste', '{}', 3, 0, 100, '{}')", (t, t + 12))
    con.commit()
    con.close()
    return path


def make_safra(folder: Path) -> Path:
    path = folder / "safra.sqlite3"
    engine = make_engine("sqlite:///" + path.as_posix())
    migrations.upgrade(engine, MIGRATIONS, backups_dir=folder / "b", target="0002")
    engine.dispose()
    con = sqlite3.connect(path)
    con.execute("ALTER TABLE kobi_service RENAME TO safra_service")
    con.execute("INSERT INTO preferences(key, value, source) VALUES ('nome', '\"Ana\"', 'user')")
    con.execute("INSERT INTO projects(id, name, description) VALUES (7, 'TCC 2027', 'Trabalho final do curso')")
    con.execute("INSERT INTO conversations(id, title, project_id) VALUES (3, 'Planejar a semana', 7)")
    con.executemany("INSERT INTO messages(conversation_id, role, content, provenance) VALUES (3, ?, ?, '{}')",
                    [("user", "Quais entregas vencem nesta semana?"), ("user", "E na próxima?")])
    con.execute("INSERT INTO memories(kind, content, data, source, importance) VALUES ('fact', 'O usuário mora em Recife', '{}', 'user', 0)")
    con.execute("INSERT INTO memories(kind, content, data, source, importance, project_id) VALUES ('note', 'Pedir revisão ao orientador', '{}', 'user', 1, 7)")
    con.execute("INSERT INTO activity_events(kind, origin, title, state, detail, ref_type, ref_id) VALUES ('projeto', 'interface', 'Projeto criado: TCC 2027', 'done', '{}', '', '')")
    con.commit()
    con.close()
    return path


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


@pytest.fixture
def kobi(settings):
    engine = make_engine(settings.database_url)
    migrations.upgrade(engine, MIGRATIONS, backups_dir=settings.backups_dir)
    yield engine, make_session_factory(engine), settings
    engine.dispose()


@pytest.fixture
def sources(tmp_path):
    folder = tmp_path / "origens"
    folder.mkdir()
    return [("jarvis", make_jarvis(folder / "ultron.sqlite3")), ("safra", make_safra(folder))]


def run(kobi, sources, dry_run):
    engine, factory, settings = kobi
    return run_import(factory, sources, dry_run=dry_run, database=sqlite_path(settings.database_url),
                      backups_dir=settings.backups_dir)


def count(factory, model) -> int:
    with factory() as db:
        return db.scalar(select(func.count()).select_from(model))


def test_simulation_reports_everything_and_writes_nothing(kobi, sources):
    engine, factory, settings = kobi
    reports = run(kobi, sources, dry_run=True)
    jarvis, safra = reports
    assert jarvis["simulacao"] and jarvis["origem"] == "jarvis" and jarvis["versao_do_esquema"] == "7"
    assert jarvis["criados"]["conversas"] == 2 and jarvis["criados"]["mensagens"] == 7
    assert jarvis["recusados_por_parecer_segredo"] == 1 and safra["conflitos"] == 2
    for model in (Conversation, Memory, Project, Preference, ImportBatch, ImportLink, ImportedRecord):
        assert count(factory, model) == 0, model.__name__
    assert backup.list_backups(settings.backups_dir, prefix="kobi") == []


def test_import_brings_both_histories_with_origin_and_provenance(kobi, sources):
    engine, factory, settings = kobi
    jarvis, safra = run(kobi, sources, dry_run=False)
    assert jarvis["criados"] == {"conversas": 2, "mensagens": 7, "memorias": 9, "projetos": 2, "preferencias": 2,
                                 "atividades": 1, "registros_arquivados": 3}
    assert safra["criados"]["conversas"] == 1 and safra["criados"]["mensagens"] == 2
    assert safra["unidos_a_existentes"] == 2                       # o projeto de mesmo nome e a memória igual
    with factory() as db:
        days = db.scalars(select(Conversation).where(Conversation.origin == "jarvis").order_by(Conversation.started_at)).all()
        assert [c.title for c in days] == ["Conversas de 12/11/2026", "Conversas de 13/11/2026"]
        assert all(c.archived_at is not None for c in days)
        first = db.scalars(select(Message).where(Message.conversation_id == days[0].id).order_by(Message.created_at, Message.id)).all()
        assert [(m.role, m.content) for m in first] == [("user", "que horas são?"), ("assistant", "São 9h."),
                                                        ("user", "abre o bloco de notas"), ("assistant", "Abri o Bloco de Notas.")]
        assert first[1].provenance["origem"] == "jarvis" and first[1].provenance["importado"] is True
        # o pedido que falhou traz o que o Jarvis de fato disse; o cancelado não ganha resposta inventada
        second = db.scalars(select(Message).where(Message.conversation_id == days[1].id).order_by(Message.created_at, Message.id)).all()
        assert [(m.role, m.content) for m in second] == [("user", "resuma meu dia"), ("assistant", "O modelo local não respondeu."),
                                                         ("user", "e o clima?")]
        assert second[1].provenance["estado"] == "falhou"
        safra_conv = db.scalar(select(Conversation).where(Conversation.origin == "safra"))
        tcc = db.scalar(select(Project).where(Project.name == "TCC 2027"))
        assert safra_conv.project_id == tcc.id and tcc.origin == "jarvis"
        assert db.scalar(select(func.count()).select_from(Project)) == 2              # TCC 2027 (unido) e Casa
        task = db.scalar(select(Memory).where(Memory.content == "Entregar o capítulo 1"))
        assert task.kind == "reminder" and task.project_id == tcc.id and task.data["lembretes"][0]["quando"] == "2026-12-10 09:00"
        idea = db.scalar(select(Memory).where(Memory.content.like("Tema alternativo%")))
        assert idea.deleted_at is not None                                              # estava na lixeira: continua lá
        assert db.scalar(select(Memory).where(Memory.content == "Cidade: Recife")).kind == "fact"
        assert db.scalar(select(func.count()).select_from(Memory).where(Memory.content.like("%senha%"))) == 0
        house = db.scalar(select(Project).where(Project.name == "Casa"))
        assert db.scalar(select(Memory).where(Memory.content == "Trocar o chuveiro")).project_id == house.id
        prefs = {p.key: (p.value, p.source) for p in db.scalars(select(Preference))}
        assert prefs == {"nome": ("Ana Clara", "import"), "tratamento": ("Ana", "import")}
        conflicts = {(c.kind, c.key): (c.current_value, c.incoming_value) for c in db.scalars(select(ImportConflict))}
        assert conflicts == {("preferencia", "nome"): ("Ana Clara", "Ana"),
                             ("projeto", "TCC 2027"): ("Trabalho de conclusão", "Trabalho final do curso")}
        archived = {r.source_table: r.payload for r in db.scalars(select(ImportedRecord))}
        assert set(archived) == {"goals", "automations", "noctario_runs"}
        assert json.loads(json.dumps(archived["automations"]))["arguments"]["token"] == "[redigido]"
        assert db.scalar(select(ActivityEvent).where(ActivityEvent.origin == "jarvis")).title == "Abrir aplicativo: notepad"


def test_import_twice_never_duplicates(kobi, sources):
    engine, factory, settings = kobi
    run(kobi, sources, dry_run=False)
    before = {m.__name__: count(factory, m) for m in (Conversation, Message, Memory, Project, ImportedRecord, ActivityEvent)}
    jarvis, safra = run(kobi, sources, dry_run=False)
    assert all(n == 0 for n in jarvis["criados"].values()) and all(n == 0 for n in safra["criados"].values())
    assert jarvis["ja_importados"] > 0 and safra["ja_importados"] > 0
    assert before == {m.__name__: count(factory, m) for m in (Conversation, Message, Memory, Project, ImportedRecord, ActivityEvent)}


def test_new_jarvis_activity_is_appended_on_a_later_import(kobi, sources):
    engine, factory, settings = kobi
    run(kobi, sources, dry_run=False)
    con = sqlite3.connect(sources[0][1])
    con.execute("INSERT INTO activity(id, kind, origin, title, input, state, result, error, parent, ref, detail, started_at, updated_at, finished_at) "
                "VALUES ('a5', 'pedido', 'texto', 'e amanhã?', 'e amanhã?', 'concluido', 'Amanhã tem aula.', '', '', '', '{}', ?, ?, ?)",
                (DAY2 + 600, DAY2 + 601, DAY2 + 601))
    con.commit()
    con.close()
    jarvis, _ = run(kobi, sources, dry_run=False)
    assert jarvis["criados"]["conversas"] == 0 and jarvis["criados"]["mensagens"] == 2


def test_the_original_databases_are_never_changed(kobi, sources):
    before = {origin: sha(path) for origin, path in sources}
    run(kobi, sources, dry_run=True)
    run(kobi, sources, dry_run=False)
    assert before == {origin: sha(path) for origin, path in sources}


def test_a_backup_of_the_kobi_database_is_made_before_writing(kobi, sources):
    engine, factory, settings = kobi
    run(kobi, sources, dry_run=False)
    assert len(backup.list_backups(settings.backups_dir, prefix="kobi")) == 1


def test_only_jarvis_or_safra_databases_are_accepted(tmp_path):
    other = tmp_path / "outro.sqlite3"
    con = sqlite3.connect(other)
    con.execute("CREATE TABLE coisa (id INTEGER)")
    con.commit()
    con.close()
    text = tmp_path / "texto.sqlite3"
    text.write_text("não sou um banco")
    jarvis = make_jarvis(tmp_path / "j.sqlite3")
    for path, expected in ((other, None), (text, None), (tmp_path / "nao-existe.sqlite3", None), (jarvis, "safra")):
        with pytest.raises(SourceError):
            with snapshot(path, expected):
                pass


def test_conflicts_are_resolved_by_the_user_through_the_api(settings, sources):
    with TestClient(create_app(settings), base_url=f"http://127.0.0.1:{settings.api_port}") as client:
        client.headers["Origin"] = f"http://127.0.0.1:{settings.api_port}"
        run_import(client.app.state.session_factory, sources, dry_run=False,
                   database=sqlite_path(settings.database_url), backups_dir=settings.backups_dir)
        batches = client.get("/api/v1/migration/batches").json()
        assert [b["origin_label"] for b in batches] == ["Safra", "Jarvis"] and batches[0]["report"]["criados"]
        open_conflicts = client.get("/api/v1/migration/conflicts").json()
        assert len(open_conflicts) == 2
        name = next(c for c in open_conflicts if c["kind"] == "preferencia")
        assert client.post(f"/api/v1/migration/conflicts/{name['id']}/resolve", json={"choice": "incoming"}).status_code == 200
        assert client.get("/api/v1/preferences").json()["nome"]["value"] == "Ana"
        assert client.post(f"/api/v1/migration/conflicts/{name['id']}/resolve", json={"choice": "keep"}).status_code == 409
        project = next(c for c in open_conflicts if c["kind"] == "projeto")
        client.post(f"/api/v1/migration/conflicts/{project['id']}/resolve", json={"choice": "keep"})
        assert client.get("/api/v1/migration/conflicts").json() == []
        assert len(client.get("/api/v1/migration/conflicts", params={"status": "resolved"}).json()) == 2
        archived = {(r["origin_label"], r["table"]): r["count"] for r in client.get("/api/v1/migration/archived").json()}
        assert archived[("Jarvis", "goals")] == 1
        listed = client.get("/api/v1/conversations", params={"archived": True}).json()
        assert {c["origin_label"] for c in listed} == {"Jarvis"}
        memories = client.get("/api/v1/memories").json()
        assert {"Jarvis", "Safra"} <= {m["origin_label"] for m in memories}


def test_the_memory_refuses_secrets_like_before(settings):
    with TestClient(create_app(settings), base_url=f"http://127.0.0.1:{settings.api_port}") as client:
        response = client.post("/api/v1/memories", json={"kind": "fact", "content": "minha senha do e-mail é abc123"})
        assert response.status_code == 422
        assert client.post("/api/v1/memories", json={"kind": "fact", "content": "Gosto de café"}).status_code == 201


def test_command_line_simulates_by_default_and_applies_on_request(sources, settings, monkeypatch, capsys):
    monkeypatch.setenv("KOBI_DATA_DIR", str(settings.data_dir))
    monkeypatch.setenv("KOBI_ENVIRONMENT", "test")
    monkeypatch.setenv("KOBI_LOG_TO_FILE", "0")
    jarvis_path = str(sources[0][1])
    assert import_cli.main(["--jarvis", jarvis_path]) == 0
    assert "SIMULAÇÃO" in capsys.readouterr().out
    assert import_cli.main(["--jarvis", jarvis_path, "--aplicar"]) == 0
    output = capsys.readouterr().out
    assert "2 conversas" in output and "backup feito antes" in output
    assert import_cli.main([]) == 2
