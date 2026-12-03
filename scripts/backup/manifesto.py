"""Backup do repositório antes da fusão no Kobi: manifesto, restauração e conferência.

O conteúdo versionado do Jarvis e do Safra já vive no Git; o que falta para chamar isso de backup é (1) fixar o
commit que retrata o estado anterior à fusão, (2) registrar o SHA-256 de cada arquivo desse commit e (3) provar que
dá para reconstruir tudo byte a byte. Este script faz os três, sem depender de nada além do Git e da biblioteca
padrão do Python.

Uso:
  python scripts/backup/manifesto.py gerar     --commit c5a3c6e --saida backups/<pasta>/MANIFESTO.csv
  python scripts/backup/manifesto.py restaurar --commit c5a3c6e --projeto jarvis --para PASTA_NOVA
  python scripts/backup/manifesto.py verificar --manifesto backups/<pasta>/MANIFESTO.csv --pasta PASTA [--projeto jarvis]
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import os
import subprocess
import sys
from pathlib import Path

# Quem é dono de cada caminho. O Jarvis é o legado em ULTRON/ e o que veio junto com ele; o Safra é a nova geração.
JARVIS_PREFIXES = ("ULTRON/", "SEGURANCA_BACKUP/", "JARVIS/")          # JARVIS/: o original, no ramo main
JARVIS_FILES = {"JARVIS_FINAL.zip", "README-SEGURANCA.md", ".github/workflows/jarvis-validation.yml"}
SAFRA_PREFIXES = ("backend/", "apps/", "packages/", "desktop/", "docs/", "scripts/", "tests/")
SAFRA_FILES = {".github/workflows/safra-ci.yml", "package.json", "package-lock.json", ".npmrc"}
FIELDS = ("projeto", "caminho", "bytes", "sha256", "blob_git")


def project_of(path: str) -> str:
    if path in JARVIS_FILES or path.startswith(JARVIS_PREFIXES):
        return "jarvis"
    if path in SAFRA_FILES or path.startswith(SAFRA_PREFIXES):
        return "safra"
    return "repositorio"


def _git(repo: Path, *args: str, data: bytes | None = None) -> bytes:
    return subprocess.run(["git", "-C", str(repo), *args], input=data, capture_output=True, check=True).stdout


def entries(repo: Path, commit: str) -> list[dict]:
    """Arquivos versionados no commit, com tamanho, blob e SHA-256 do conteúdo."""
    listing = _git(repo, "ls-tree", "-r", "-l", "-z", commit).split(b"\0")
    rows = []
    for item in filter(None, listing):
        meta, path = item.split(b"\t", 1)
        mode, kind, blob, size = meta.split()
        if kind != b"blob":
            continue                                    # submódulos não existem aqui; se existirem, ficam de fora
        rows.append({"caminho": path.decode("utf-8"), "blob_git": blob.decode(), "bytes": int(size),
                     "modo": mode.decode()})
    # conteúdo de todos os blobs numa só chamada (git cat-file --batch)
    batch = subprocess.Popen(["git", "-C", str(repo), "cat-file", "--batch"], stdin=subprocess.PIPE,
                             stdout=subprocess.PIPE)
    assert batch.stdin and batch.stdout
    for row in rows:
        batch.stdin.write(row["blob_git"].encode() + b"\n")
        batch.stdin.flush()
        header = batch.stdout.readline().split()
        size = int(header[2])
        digest, left = hashlib.sha256(), size
        while left:
            chunk = batch.stdout.read(min(left, 1 << 20))
            digest.update(chunk)
            left -= len(chunk)
        batch.stdout.read(1)                            # quebra de linha depois do conteúdo
        row["sha256"] = digest.hexdigest()
        row["projeto"] = project_of(row["caminho"])
    batch.stdin.close()
    batch.wait()
    return rows


def write_manifest(rows: list[dict], target: Path, commit: str) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("w", newline="", encoding="utf-8") as handle:
        handle.write(f"# commit {commit}\n")
        writer = csv.DictWriter(handle, fieldnames=FIELDS, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(sorted(rows, key=lambda r: (r["projeto"], r["caminho"])))


def read_manifest(path: Path) -> tuple[str, list[dict]]:
    with path.open(encoding="utf-8") as handle:
        first = handle.readline().strip()
        commit = first.removeprefix("# commit ").strip()
        rows = list(csv.DictReader(handle))
    return commit, rows


def restore(repo: Path, commit: str, project: str, target: Path) -> int:
    """Grava numa pasta nova o conteúdo exato de cada arquivo do projeto naquele commit. Nunca sobrescreve.

    Usa o conteúdo guardado no Git (o blob), sem as conversões de fim de linha do ``.gitattributes`` — por isso o
    resultado confere byte a byte com o manifesto. Um *checkout* no Windows terá CRLF nos ``.bat``; para conferir um
    *checkout*, use ``verificar --normalizar-fim-de-linha``.
    """
    if target.exists() and any(target.iterdir()):
        raise SystemExit(f"a pasta de destino não está vazia: {target}")
    rows = [r for r in entries(repo, commit) if project in ("todos", r["projeto"])]
    target.mkdir(parents=True, exist_ok=True)
    root = target.resolve()
    batch = subprocess.Popen(["git", "-C", str(repo), "cat-file", "--batch"], stdin=subprocess.PIPE,
                             stdout=subprocess.PIPE)
    assert batch.stdin and batch.stdout
    for row in rows:
        destination = (target / row["caminho"]).resolve()
        if root not in destination.parents:
            raise SystemExit(f"caminho suspeito no manifesto: {row['caminho']}")
        batch.stdin.write(row["blob_git"].encode() + b"\n")
        batch.stdin.flush()
        size = int(batch.stdout.readline().split()[2])
        destination.parent.mkdir(parents=True, exist_ok=True)
        with destination.open("wb") as handle:
            left = size
            while left:
                chunk = batch.stdout.read(min(left, 1 << 20))
                handle.write(chunk)
                left -= len(chunk)
        batch.stdout.read(1)
        if row["modo"] == "100755":
            os.chmod(destination, 0o755)
    batch.stdin.close()
    batch.wait()
    return len(rows)


def _sha256(path: Path, normalize_eol: bool = False) -> str:
    data = path.read_bytes()
    if normalize_eol:
        data = data.replace(b"\r\n", b"\n")
    return hashlib.sha256(data).hexdigest()


def verify(manifest: list[dict], folder: Path, project: str = "todos", normalize_eol: bool = False) -> dict:
    """Confere cada arquivo do manifesto na pasta: ausente, diferente ou igual.

    ``normalize_eol`` aceita CRLF onde o Git guardou LF (o que um *checkout* no Windows faz com os ``.bat``).
    """
    report = {"conferidos": 0, "iguais": 0, "ausentes": [], "diferentes": []}
    for row in manifest:
        if project not in ("todos", row["projeto"]):
            continue
        report["conferidos"] += 1
        path = folder / row["caminho"]
        if not path.is_file():
            report["ausentes"].append(row["caminho"])
            continue
        if _sha256(path) == row["sha256"] or (normalize_eol and _sha256(path, True) == row["sha256"]):
            report["iguais"] += 1
        else:
            report["diferentes"].append(row["caminho"])
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="comando", required=True)
    gerar = sub.add_parser("gerar")
    gerar.add_argument("--commit", required=True)
    gerar.add_argument("--saida", required=True, type=Path)
    restaurar = sub.add_parser("restaurar")
    restaurar.add_argument("--commit", required=True)
    restaurar.add_argument("--projeto", choices=("jarvis", "safra", "repositorio", "todos"), default="todos")
    restaurar.add_argument("--para", required=True, type=Path)
    verificar = sub.add_parser("verificar")
    verificar.add_argument("--manifesto", required=True, type=Path)
    verificar.add_argument("--pasta", required=True, type=Path)
    verificar.add_argument("--projeto", choices=("jarvis", "safra", "repositorio", "todos"), default="todos")
    verificar.add_argument("--normalizar-fim-de-linha", action="store_true",
                           help="para conferir um checkout no Windows (CRLF nos .bat)")
    for p in (gerar, restaurar):
        p.add_argument("--repositorio", type=Path, default=Path(__file__).resolve().parents[2])
    args = parser.parse_args(argv)

    if args.comando == "gerar":
        commit = _git(args.repositorio, "rev-parse", args.commit).decode().strip()
        rows = entries(args.repositorio, commit)
        write_manifest(rows, args.saida, commit)
        for project in ("jarvis", "safra", "repositorio"):
            chosen = [r for r in rows if r["projeto"] == project]
            print(f"{project:12s} {len(chosen):5d} arquivos {sum(r['bytes'] for r in chosen) / 1048576:9.1f} MB")
        print(f"manifesto: {args.saida} (commit {commit})")
        return 0
    if args.comando == "restaurar":
        count = restore(args.repositorio, args.commit, args.projeto, args.para)
        print(f"{count} arquivos restaurados em {args.para}")
        return 0
    commit, rows = read_manifest(args.manifesto)
    report = verify(rows, args.pasta, args.projeto, args.normalizar_fim_de_linha)
    print(f"commit do manifesto: {commit}")
    print(f"conferidos {report['conferidos']}, iguais {report['iguais']}, "
          f"ausentes {len(report['ausentes'])}, diferentes {len(report['diferentes'])}")
    for label in ("ausentes", "diferentes"):
        for path in report[label][:20]:
            print(f"  {label[:-1]}: {path}")
    return 0 if report["iguais"] == report["conferidos"] else 1


if __name__ == "__main__":
    sys.exit(main())
