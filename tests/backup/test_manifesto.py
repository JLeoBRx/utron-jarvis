"""Manifesto e restauração do backup do repositório (scripts/backup/manifesto.py), num repositório Git de ensaio."""
from __future__ import annotations

import importlib.util
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("manifesto", REPO / "scripts" / "backup" / "manifesto.py")
tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tool)


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, check=True).stdout.strip()


def _sample(tmp_path: Path) -> tuple[Path, str]:
    repo = tmp_path / "repo"
    (repo / "backend").mkdir(parents=True)
    legacy = repo / tool.JARVIS_PREFIXES[0]
    legacy.mkdir(parents=True)
    _git(repo.parent, "init", "-q", str(repo))
    (legacy / ".gitattributes").write_text("*.bat text eol=crlf\n")
    (legacy / "INICIAR.bat").write_text("@echo off\necho ok\n")
    (legacy / "modelo.bin").write_bytes(bytes(range(256)) * 10)
    (repo / "backend" / "app.py").write_text("print('ok')\n")
    (repo / "README.md").write_text("raiz\n")
    _git(repo, "add", "-A")
    _git(repo, "-c", "user.name=t", "-c", "user.email=t@exemplo.test", "commit", "-qm", "base")
    return repo, _git(repo, "rev-parse", "HEAD")


def test_manifest_classifies_projects_and_restores_byte_for_byte(tmp_path):
    repo, commit = _sample(tmp_path)
    manifest_path = tmp_path / "MANIFESTO.csv"
    tool.write_manifest(tool.entries(repo, commit), manifest_path, commit)
    read_commit, rows = tool.read_manifest(manifest_path)
    assert read_commit == commit
    assert {r["projeto"] for r in rows} == {"jarvis", "safra", "repositorio"}
    for project in ("jarvis", "safra", "repositorio"):
        target = tmp_path / "restaurado" / project
        tool.restore(repo, commit, project, target)
        report = tool.verify(rows, target, project)
        assert report["iguais"] == report["conferidos"] > 0, report


def test_verify_catches_changes_and_missing_files(tmp_path):
    repo, commit = _sample(tmp_path)
    rows = tool.entries(repo, commit)
    rows = [{**r, "bytes": str(r["bytes"])} for r in rows]
    target = tmp_path / "r"
    tool.restore(repo, commit, "todos", target)
    (target / "backend" / "app.py").write_text("alterado\n")
    (target / "README.md").unlink()
    report = tool.verify(rows, target)
    assert report["diferentes"] == ["backend/app.py"] and report["ausentes"] == ["README.md"]


def test_a_windows_checkout_with_crlf_passes_with_normalization(tmp_path):
    repo, commit = _sample(tmp_path)
    rows = tool.entries(repo, commit)
    target = tmp_path / "r"
    tool.restore(repo, commit, "jarvis", target)
    bat = target / tool.JARVIS_PREFIXES[0] / "INICIAR.bat"
    bat.write_bytes(bat.read_bytes().replace(b"\n", b"\r\n"))
    assert tool.verify(rows, target, "jarvis")["diferentes"] == [f"{tool.JARVIS_PREFIXES[0]}INICIAR.bat"]
    assert tool.verify(rows, target, "jarvis", normalize_eol=True)["diferentes"] == []


def test_restore_never_writes_into_a_folder_with_content(tmp_path):
    repo, commit = _sample(tmp_path)
    busy = tmp_path / "ocupada"
    busy.mkdir()
    (busy / "x").write_text("x")
    try:
        tool.restore(repo, commit, "todos", busy)
    except SystemExit:
        return
    raise AssertionError("deveria recusar")
