"""Ferramenta de backup dos dados locais (scripts/backup/backup_local.py), ensaiada com pastas simuladas.

Fora do Windows não há DPAPI: os testes injetam um protetor reversível de mentira para conferir o fluxo.
No Windows (CI e computador do autor), um teste a mais usa o DPAPI de verdade.
"""
from __future__ import annotations

import importlib.util
import json
import sqlite3
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("backup_local", REPO / "scripts" / "backup" / "backup_local.py")
tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tool)
LEGACY_DATA, ORIGINAL = tool.NAMES[1].upper(), tool.NAMES[0].upper()
FAKE_KEY = "sk" + "-" + "abcdefghij" * 3                   # chave falsa montada aqui: o código não carrega nada parecido


def fake_protect(data: bytes) -> bytes:
    return b"PROTEGIDO:" + bytes(b ^ 0x5A for b in data)


def fake_unprotect(data: bytes) -> bytes:
    assert data.startswith(b"PROTEGIDO:")
    return bytes(b ^ 0x5A for b in data[len(b"PROTEGIDO:"):])


@pytest.fixture
def machine(tmp_path: Path) -> dict:
    """Um 'computador' com dados do assistente antigo e do Safra, inclusive um banco em WAL aberto."""
    home = tmp_path / "usuário com espaço"          # caminhos com acento e espaço, como no Windows
    local = home / "AppData" / "Local"
    data = local / LEGACY_DATA
    (data / "logs").mkdir(parents=True)
    (data / "__pycache__").mkdir()
    (data / "__pycache__" / "x.pyc").write_bytes(b"cache")
    db = sqlite3.connect(data / "ultron.sqlite3")
    db.execute("PRAGMA journal_mode=WAL")
    db.execute("CREATE TABLE facts (id INTEGER PRIMARY KEY, fact TEXT)")
    db.executemany("INSERT INTO facts(fact) VALUES (?)", [("gosta de café",), ("mora em Recife",)])
    db.commit()                                             # fica aberto: o backup tem de funcionar assim mesmo
    (data / "settings.json").write_text(json.dumps({"model": "qwen2.5:3b"}), encoding="utf-8")
    (data / "logs" / "app.log").write_text("linha\n", encoding="utf-8")
    (data / ".env").write_text(f"OPENAI_API_KEY={FAKE_KEY}\n", encoding="utf-8")
    (data / "config-extra.json").write_text('{"token": "abcdefghijklmnop"}', encoding="utf-8")
    safra = local / "SAFRA"
    safra.mkdir(parents=True)
    s = sqlite3.connect(safra / "safra.sqlite3")
    s.execute("CREATE TABLE conversations (id INTEGER PRIMARY KEY, title TEXT)")
    s.execute("INSERT INTO conversations(title) VALUES ('Planejar')")
    s.commit()
    s.close()
    shots = home / "Pictures" / ORIGINAL
    shots.mkdir(parents=True)
    (shots / "captura.png").write_bytes(b"\x89PNG fake")
    env = {"LOCALAPPDATA": str(local)}
    return {"home": home, "env": env, "open_db": db, "data": data}


def test_backup_copies_everything_consistently_and_protects_credentials(machine, tmp_path):
    origin = tool.sources(machine["env"], machine["home"], None, [])
    destination = tmp_path / "backups" / "antes"
    manifest = tool.create(destination, origin, protector=fake_protect, inventory=lambda: {})
    by_path = {(e["fonte"], e["caminho"]): e for e in manifest["arquivos"]}
    banco = by_path[("jarvis-dados", "ultron.sqlite3")]
    assert banco["tipo"] == "sqlite" and banco["sqlite"] == {"integridade": "ok", "tabelas": {"facts": 2}}
    assert by_path[("safra-dados", "safra.sqlite3")]["sqlite"]["tabelas"] == {"conversations": 1}
    assert by_path[("jarvis-capturas", "captura.png")]["tipo"] == "arquivo"
    assert by_path[("jarvis-dados", ".env")]["tipo"] == "protegido"
    assert by_path[("jarvis-dados", "config-extra.json")]["tipo"] == "protegido"      # pelo conteúdo
    assert by_path[("jarvis-dados", "settings.json")]["tipo"] == "arquivo"
    assert not any("__pycache__" in e["caminho"] for e in manifest["arquivos"])
    assert not any(e["caminho"].endswith(("-wal", "-shm")) for e in manifest["arquivos"])
    # nenhuma credencial em claro em lugar nenhum do backup
    for path in destination.rglob("*"):
        if path.is_file():
            assert FAKE_KEY.encode() not in path.read_bytes(), path
    assert not (destination / "jarvis-dados" / ".env").exists()
    # a cópia do banco é um banco íntegro com os dados
    copy = sqlite3.connect(destination / "jarvis-dados" / "ultron.sqlite3")
    assert copy.execute("SELECT COUNT(*) FROM facts").fetchone()[0] == 2


def test_sources_are_never_modified(machine, tmp_path):
    before = {p: p.read_bytes() for p in machine["data"].rglob("*") if p.is_file() and not p.name.endswith(("-wal", "-shm"))}
    tool.create(tmp_path / "b", tool.sources(machine["env"], machine["home"], None, []), protector=fake_protect,
                inventory=lambda: {})
    after = {p: p.read_bytes() for p in machine["data"].rglob("*") if p.is_file() and not p.name.endswith(("-wal", "-shm"))}
    assert before == after


def test_verify_and_restore_to_a_new_folder(machine, tmp_path):
    folder = tmp_path / "b"
    tool.create(folder, tool.sources(machine["env"], machine["home"], None, []), protector=fake_protect, inventory=lambda: {})
    report = tool.verify(folder)
    assert report["iguais"] == report["conferidos"] > 0
    restored = tool.restore(folder, tmp_path / "restaurado", unprotector=fake_unprotect)
    assert restored["restaurados"] == restored["conferidos"] == report["conferidos"]
    assert (tmp_path / "restaurado" / "jarvis-dados" / ".env").read_text(encoding="utf-8").startswith("OPENAI_API_KEY=")
    (folder / "jarvis-capturas" / "captura.png").write_bytes(b"alterado")
    assert tool.verify(folder)["diferentes"] == ["jarvis-capturas/captura.png"]


@pytest.mark.skipif(not tool.dpapi_available(), reason="o DPAPI só existe no Windows")
def test_real_dpapi_protects_and_restores_credentials_on_windows(machine, tmp_path):
    """O caminho que roda no computador do autor: sem protetor injetado, o backup usa o DPAPI do usuário."""
    secret = f"OPENAI_API_KEY={FAKE_KEY}\n".encode()
    protected = tool.dpapi_protect(secret)
    assert FAKE_KEY.encode() not in protected and tool.dpapi_unprotect(protected) == secret
    folder = tmp_path / "b"
    manifest = tool.create(folder, tool.sources(machine["env"], machine["home"], None, []), inventory=lambda: {})
    assert {e["caminho"] for e in manifest["arquivos"] if e["tipo"] == "protegido"} == {".env", "config-extra.json"}
    assert not manifest["ignorados"]
    for path in folder.rglob("*"):
        if path.is_file():
            assert FAKE_KEY.encode() not in path.read_bytes(), path
    assert tool.verify(folder)["iguais"] == len(manifest["arquivos"])
    restored = tool.restore(folder, tmp_path / "restaurado")
    assert restored["restaurados"] == restored["conferidos"] == len(manifest["arquivos"])
    assert restored["nao_decifrados"] == []
    for name in (".env", "config-extra.json"):
        assert (tmp_path / "restaurado" / "jarvis-dados" / name).read_bytes() == (machine["data"] / name).read_bytes()


def test_without_dpapi_credentials_are_left_out_and_reported(machine, tmp_path):
    manifest = tool.create(tmp_path / "b", tool.sources(machine["env"], machine["home"], None, []), protector=None,
                           inventory=lambda: {}) if not tool.dpapi_available() else None
    if manifest is None:
        pytest.skip("este ambiente tem DPAPI")
    left_out = {i["caminho"] for i in manifest["ignorados"]}
    assert {".env", "config-extra.json"} <= left_out
    assert all(e["tipo"] != "protegido" for e in manifest["arquivos"])


def test_destination_must_be_outside_the_sources_and_empty(machine, tmp_path):
    origin = tool.sources(machine["env"], machine["home"], None, [])
    with pytest.raises(SystemExit):
        tool.create(machine["data"] / "backup", origin, protector=fake_protect, inventory=lambda: {})
    project = tmp_path / "repositorio"
    project.mkdir()
    with pytest.raises(SystemExit):
        tool.create(project / "backups", tool.sources(machine["env"], machine["home"], project, []),
                    protector=fake_protect, inventory=lambda: {})
    busy = tmp_path / "ocupado"
    busy.mkdir()
    (busy / "algo.txt").write_text("x")
    with pytest.raises(SystemExit):
        tool.create(busy, origin, protector=fake_protect, inventory=lambda: {})


def test_simulation_copies_nothing(machine, tmp_path):
    manifest = tool.create(tmp_path / "sim", tool.sources(machine["env"], machine["home"], None, []), simulate=True,
                           protector=fake_protect, inventory=lambda: {})
    assert manifest["arquivos"] and not (tmp_path / "sim").exists()


def test_empty_machine_warns(tmp_path):
    home = tmp_path / "vazio"
    manifest = tool.create(tmp_path / "b", tool.sources({"LOCALAPPDATA": str(home / "AppData" / "Local")}, home, None, []),
                           protector=fake_protect, inventory=lambda: {})
    assert manifest["arquivos"] == [] and manifest["avisos"]
