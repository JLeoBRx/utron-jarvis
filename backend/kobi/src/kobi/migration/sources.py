"""Bancos de origem: o do Jarvis (``ultron.sqlite3``) e o do Safra (``safra.sqlite3``).

Os arquivos de origem nunca são abertos para escrita: o importador tira uma **cópia instantânea** pela API de backup
do SQLite (que inclui o que ainda está no arquivo WAL) numa pasta temporária e lê só a cópia.
"""
from __future__ import annotations

import hashlib
import sqlite3
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

from kobi_foundation import errors

ORIGIN_LABELS = {"kobi": "Kobi", "jarvis": "Jarvis", "safra": "Safra"}
JARVIS_TABLES = {"schema_version", "activity", "facts", "sb_records"}
SAFRA_TABLES = {"safra_service", "conversations", "messages", "memories"}


class SourceError(errors.InvalidInput):
    code = "origem_invalida"


@dataclass(frozen=True)
class SourceInfo:
    origin: str
    path: Path
    sha256: str
    version: str


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def detect(con: sqlite3.Connection) -> tuple[str, str]:
    """Diz de qual projeto é o banco (e a versão do esquema); recusa qualquer outro."""
    tables = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    if JARVIS_TABLES <= tables:
        version = con.execute("SELECT MAX(version) FROM schema_version").fetchone()[0]
        return "jarvis", str(version or 0)
    if SAFRA_TABLES <= tables:
        owner = con.execute("SELECT service FROM safra_service").fetchone()
        if not owner or owner[0] != "assistant":
            raise SourceError("O banco do Safra não é o do assistente (é o de outro serviço).")
        version = con.execute("SELECT version_num FROM alembic_version_assistant").fetchone()
        return "safra", str(version[0] if version else "")
    raise SourceError("O arquivo não é um banco do Jarvis nem do Safra.")


@contextmanager
def snapshot(path: Path, expected: str | None = None) -> Iterator[tuple[SourceInfo, sqlite3.Connection]]:
    """Cópia instantânea do banco de origem, aberta só para leitura. O original não é tocado."""
    path = Path(path)
    if not path.is_file():
        raise SourceError(f"Arquivo não encontrado: {path}")
    with path.open("rb") as handle:
        if handle.read(16) != b"SQLite format 3\x00":
            raise SourceError("O arquivo não é um banco SQLite.")
    digest = sha256_of(path)
    with tempfile.TemporaryDirectory(prefix="kobi-importacao-") as folder:
        copy = Path(folder) / "origem.sqlite3"
        src = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)
        dst = sqlite3.connect(copy)
        try:
            src.backup(dst)
        finally:
            dst.close()
            src.close()
        con = sqlite3.connect(copy.resolve().as_uri() + "?mode=ro", uri=True)
        con.row_factory = sqlite3.Row
        try:
            origin, version = detect(con)
            if expected and origin != expected:
                raise SourceError(f"Era esperado um banco do {ORIGIN_LABELS[expected]}, mas o arquivo é do "
                                  f"{ORIGIN_LABELS[origin]}.")
            yield SourceInfo(origin, path, digest, version), con
        finally:
            con.close()
