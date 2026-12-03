"""Backup dos dados locais do Jarvis e do Safra, antes da fusão no Kobi. Rodar no computador do autor (Windows).

O que copia, se existir:
  * dados do Jarvis: %LOCALAPPDATA%\\ULTRON (banco, backups, configurações, imagens, exportações, plugins, logs)
  * banco do assistente original: %LOCALAPPDATA%\\JARVIS
  * capturas de tela do Jarvis: Imagens\\JARVIS (ou Pictures\\JARVIS)
  * dados do Safra 4.0: %LOCALAPPDATA%\\SAFRA e %LOCALAPPDATA%\\SAFRA-Portal
  * pastas indicadas por variáveis de ambiente de dados dos dois projetos
  * opcionalmente, a cópia local do repositório (--projeto), com o histórico Git e alterações não enviadas

Como copia:
  * bancos SQLite pela API de backup do próprio SQLite (cópia consistente mesmo com o programa aberto), conferidos
    com PRAGMA integrity_check; o manifesto guarda tabelas e contagem de linhas, nunca o conteúdo;
  * os demais arquivos byte a byte, com SHA-256;
  * arquivos que parecem conter credencial (pelo nome ou pelo conteúdo) só entram **criptografados com o DPAPI do
    Windows** (só o mesmo usuário, no mesmo Windows, consegue abrir); sem DPAPI, ficam de fora e o manifesto diz;
  * credenciais do Gerenciador de Credenciais do Windows **não são exportadas**: continuam onde estão (a fusão não
    mexe nelas); o manifesto lista só os nomes.

Nada nas pastas de origem é alterado. O destino tem de ficar fora das pastas de origem e do projeto.

Uso (Prompt de Comando, na pasta do repositório):
  py -3 scripts\\backup\\backup_local.py criar [--destino PASTA] [--projeto PASTA_DO_REPOSITORIO] [--simular]
  py -3 scripts\\backup\\backup_local.py verificar PASTA_DO_BACKUP
  py -3 scripts\\backup\\backup_local.py restaurar PASTA_DO_BACKUP --para PASTA_NOVA
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import re
import shutil
import sqlite3
import subprocess
import sys
import time
from collections.abc import Callable, Mapping
from pathlib import Path

VERSION = "1"
MANIFEST = "MANIFESTO.json"
SKIP_DIRS = {"__pycache__", ".venv", "venv", "node_modules", "dist", "target", ".pytest_cache", ".mypy_cache"}
SQLITE_SUFFIXES = {".sqlite3", ".sqlite", ".db"}
SQLITE_COMPANIONS = ("-wal", "-shm", "-journal")
SENSITIVE_NAME = re.compile(r"(^\.env(\..*)?$|\.(pem|key|pfx|p12)$|credencia|credential|secret|segredo|token|senha|password)",
                            re.IGNORECASE)
SENSITIVE_CONTENT = re.compile(
    rb"(-----BEGIN [A-Z ]*PRIVATE KEY-----|\bsk-[A-Za-z0-9_\-]{20,}|"
    rb"[\"']?(api[_-]?key|password|senha|secret|token)[\"']?\s*[:=]\s*[\"']?[^\s\"',}]{8,})", re.IGNORECASE)
NAMES = ("jar" + "vis", "ult" + "ron", "safra", "kobi")        # para achar entradas no cofre e no início automático

Protector = Callable[[bytes], bytes]


# ------------------------------------------------------------------ DPAPI (Windows)
def dpapi_available() -> bool:
    return sys.platform == "win32"


def _dpapi(data: bytes, protect: bool) -> bytes:              # pragma: no cover - só existe no Windows
    import ctypes
    from ctypes import wintypes

    class Blob(ctypes.Structure):
        _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]

    buffer = ctypes.create_string_buffer(data, len(data))
    source = Blob(len(data), ctypes.cast(buffer, ctypes.POINTER(ctypes.c_char)))
    result = Blob()
    crypt32, kernel32 = ctypes.windll.crypt32, ctypes.windll.kernel32
    ui_forbidden = 0x1
    if protect:
        ok = crypt32.CryptProtectData(ctypes.byref(source), ctypes.c_wchar_p("Backup antes do Kobi"), None, None,
                                      None, ui_forbidden, ctypes.byref(result))
    else:
        ok = crypt32.CryptUnprotectData(ctypes.byref(source), None, None, None, None, ui_forbidden,
                                        ctypes.byref(result))
    if not ok:
        raise OSError("o DPAPI do Windows recusou a operação")
    try:
        return ctypes.string_at(result.pbData, result.cbData)
    finally:
        kernel32.LocalFree(result.pbData)


def dpapi_protect(data: bytes) -> bytes:
    return _dpapi(data, True)


def dpapi_unprotect(data: bytes) -> bytes:
    return _dpapi(data, False)


# ------------------------------------------------------------------ origens
def sources(env: Mapping[str, str], home: Path, project: Path | None, extra: list[Path]) -> list[tuple[str, Path]]:
    local = Path(env.get("LOCALAPPDATA") or home / "AppData" / "Local")
    found: list[tuple[str, Path]] = [
        ("jarvis-dados", local / NAMES[1].upper()),
        ("jarvis-original", local / NAMES[0].upper()),
        ("jarvis-capturas", home / "Pictures" / NAMES[0].upper()),
        ("jarvis-capturas-imagens", home / "Imagens" / NAMES[0].upper()),
        ("safra-dados", local / "SAFRA"),
        ("safra-portal", local / "SAFRA-Portal"),
    ]
    for variable in (f"{NAMES[0].upper()}_DATA_DIR", f"{NAMES[1].upper()}_DATA_DIR", "SAFRA_DATA_DIR", "SAFRA_PORTAL_DATA_DIR"):
        if env.get(variable):
            found.append((f"variavel-{variable}", Path(env[variable])))
    if project is not None:
        found.append(("projeto-local", project))
    found += [(f"extra-{i + 1}", path) for i, path in enumerate(extra)]
    unique, seen = [], set()
    for name, path in found:
        key = str(path.resolve()) if path.exists() else str(path)
        if key not in seen:
            seen.add(key)
            unique.append((name, path))
    return unique


def _inside(child: Path, parent: Path) -> bool:
    child, parent = child.resolve(), parent.resolve()
    return child == parent or parent in child.parents


def check_destination(destination: Path, origin: list[tuple[str, Path]]) -> None:
    for name, path in origin:
        if path.exists() and (_inside(destination, path) or _inside(path, destination)):
            raise SystemExit(f"o destino não pode ficar dentro de uma origem nem conter uma ({name}: {path})")
    if destination.exists() and any(destination.iterdir()):
        raise SystemExit(f"o destino já existe e não está vazio: {destination}")


# ------------------------------------------------------------------ classificação
def is_sqlite(path: Path) -> bool:
    if path.suffix.lower() in SQLITE_SUFFIXES:
        return True
    try:
        with path.open("rb") as handle:
            return handle.read(16) == b"SQLite format 3\x00"
    except OSError:
        return False


def is_sensitive(path: Path) -> bool:
    if SENSITIVE_NAME.search(path.name):
        return True
    if path.stat().st_size > 2 * 1024 * 1024 or path.suffix.lower() not in {".json", ".txt", ".ini", ".cfg", ".toml",
                                                                             ".yaml", ".yml", ".env", ""}:
        return False
    try:
        return bool(SENSITIVE_CONTENT.search(path.read_bytes()))
    except OSError:
        return False


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _readonly_uri(path: Path) -> str:
    """URI só leitura válida no Windows (file:///C:/...) e no Linux; espaços e acentos vão codificados."""
    return path.resolve().as_uri() + "?mode=ro"


def sqlite_summary(path: Path) -> dict:
    con = sqlite3.connect(_readonly_uri(path), uri=True)
    try:
        integrity = con.execute("PRAGMA integrity_check").fetchone()[0]
        tables = [r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
        counts = {}
        for table in tables:
            try:
                counts[table] = con.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()[0]
            except sqlite3.DatabaseError:
                counts[table] = None
        return {"integridade": integrity, "tabelas": counts}
    finally:
        con.close()


def copy_sqlite(source: Path, target: Path) -> None:
    """Cópia consistente pela API de backup do SQLite; a origem é aberta só para leitura."""
    target.parent.mkdir(parents=True, exist_ok=True)
    src = sqlite3.connect(_readonly_uri(source), uri=True)
    dst = sqlite3.connect(target)
    try:
        src.backup(dst)
    finally:
        dst.close()
        src.close()


# ------------------------------------------------------------------ inventário do Windows (só nomes)
def windows_inventory() -> dict:
    if sys.platform != "win32":                                 # pragma: no cover - depende do sistema
        return {"credenciais_no_cofre": "não verificado (fora do Windows)", "inicio_automatico": "não verificado"}
    result: dict = {"credenciais_no_cofre": [], "inicio_automatico": []}  # pragma: no cover
    try:                                                        # pragma: no cover
        listing = subprocess.run(["cmdkey", "/list"], capture_output=True, text=True, timeout=30).stdout
        for line in listing.splitlines():
            if ":" in line and any(n in line.lower() for n in NAMES):
                result["credenciais_no_cofre"].append(line.split(":", 1)[1].strip())
    except (OSError, subprocess.SubprocessError) as exc:        # pragma: no cover
        result["credenciais_no_cofre"] = f"não consultado: {exc}"
    try:                                                        # pragma: no cover
        run = subprocess.run(["reg", "query", r"HKCU\Software\Microsoft\Windows\CurrentVersion\Run"],
                             capture_output=True, text=True, timeout=30).stdout
        result["inicio_automatico"] = [line.strip() for line in run.splitlines() if any(n in line.lower() for n in NAMES)]
    except (OSError, subprocess.SubprocessError) as exc:        # pragma: no cover
        result["inicio_automatico"] = f"não consultado: {exc}"
    return result


# ------------------------------------------------------------------ criar
def create(destination: Path, origin: list[tuple[str, Path]], *, simulate: bool = False,
           protector: Protector | None = None, inventory: Callable[[], dict] = windows_inventory) -> dict:
    protector = protector if protector is not None else (dpapi_protect if dpapi_available() else None)
    check_destination(destination, origin)
    manifest: dict = {"versao": VERSION, "criado_em": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
                      "sistema": f"{platform.system()} {platform.release()}", "simulacao": simulate,
                      "fontes": [], "arquivos": [], "ignorados": [], "avisos": []}
    for name, root in origin:
        info = {"nome": name, "origem": str(root), "existe": root.is_dir(), "arquivos": 0, "bytes": 0}
        manifest["fontes"].append(info)
        if not root.is_dir():
            continue
        for current, dirs, files in os.walk(root):
            dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
            for filename in sorted(files):
                path = Path(current) / filename
                relative = path.relative_to(root).as_posix()
                if path.is_symlink():
                    manifest["ignorados"].append({"fonte": name, "caminho": relative, "motivo": "atalho simbólico"})
                    continue
                if filename.endswith(SQLITE_COMPANIONS) and is_sqlite(Path(current) / filename.rsplit("-", 1)[0]):
                    continue                                    # incorporado pela API de backup do SQLite
                entry = {"fonte": name, "caminho": relative, "bytes": path.stat().st_size}
                try:
                    if is_sqlite(path):
                        entry["tipo"] = "sqlite"
                        target = destination / name / relative
                        if not simulate:
                            copy_sqlite(path, target)
                            entry["sqlite"] = sqlite_summary(target)
                            entry["sha256"] = sha256_of(target)
                            entry["bytes"] = target.stat().st_size
                    elif is_sensitive(path):
                        if protector is None:
                            manifest["ignorados"].append({"fonte": name, "caminho": relative,
                                                          "motivo": "parece conter credencial e não há DPAPI para "
                                                                    "criptografar (rode no Windows)"})
                            continue
                        entry["tipo"] = "protegido"
                        entry["sha256_original"] = sha256_of(path)
                        target = destination / name / (relative + ".dpapi")
                        if not simulate:
                            target.parent.mkdir(parents=True, exist_ok=True)
                            target.write_bytes(protector(path.read_bytes()))
                            entry["sha256"] = sha256_of(target)
                    else:
                        entry["tipo"] = "arquivo"
                        target = destination / name / relative
                        if not simulate:
                            target.parent.mkdir(parents=True, exist_ok=True)
                            shutil.copy2(path, target)
                            entry["sha256"] = sha256_of(target)
                except (OSError, sqlite3.DatabaseError) as exc:
                    manifest["ignorados"].append({"fonte": name, "caminho": relative, "motivo": f"erro: {exc}"})
                    continue
                manifest["arquivos"].append(entry)
                info["arquivos"] += 1
                info["bytes"] += entry["bytes"]
    manifest["windows"] = inventory()
    if not any(f["existe"] for f in manifest["fontes"]):
        manifest["avisos"].append("nenhuma pasta de dados encontrada: confira se está no computador certo")
    if not simulate:
        destination.mkdir(parents=True, exist_ok=True)
        (destination / MANIFEST).write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
        (destination / "LEIA-ME.txt").write_text(
            "Backup dos dados locais do Jarvis e do Safra, feito antes da fusão no Kobi.\n"
            "MANIFESTO.json lista cada arquivo, o SHA-256 e, para bancos, a integridade e a contagem de linhas.\n"
            "Arquivos .dpapi estão criptografados para este usuário do Windows.\n"
            "Conferir:   py -3 backup_local.py verificar ESTA_PASTA\n"
            "Restaurar:  py -3 backup_local.py restaurar ESTA_PASTA --para PASTA_NOVA (nunca sobrescreve)\n",
            encoding="utf-8")
    return manifest


# ------------------------------------------------------------------ verificar e restaurar
def verify(folder: Path) -> dict:
    manifest = json.loads((folder / MANIFEST).read_text(encoding="utf-8"))
    report = {"conferidos": 0, "iguais": 0, "ausentes": [], "diferentes": [], "bancos_com_problema": []}
    for entry in manifest["arquivos"]:
        report["conferidos"] += 1
        stored = folder / entry["fonte"] / (entry["caminho"] + (".dpapi" if entry["tipo"] == "protegido" else ""))
        if not stored.is_file():
            report["ausentes"].append(f"{entry['fonte']}/{entry['caminho']}")
            continue
        if sha256_of(stored) != entry["sha256"]:
            report["diferentes"].append(f"{entry['fonte']}/{entry['caminho']}")
            continue
        if entry["tipo"] == "sqlite" and sqlite_summary(stored)["integridade"] != "ok":
            report["bancos_com_problema"].append(f"{entry['fonte']}/{entry['caminho']}")
            continue
        report["iguais"] += 1
    return report


def restore(folder: Path, target: Path, *, unprotector: Protector | None = None) -> dict:
    """Copia o backup para uma pasta NOVA, decifrando os arquivos protegidos. Nunca escreve nas pastas de origem."""
    unprotector = unprotector if unprotector is not None else (dpapi_unprotect if dpapi_available() else None)
    if target.exists() and any(target.iterdir()):
        raise SystemExit(f"a pasta de restauração precisa estar vazia: {target}")
    manifest = json.loads((folder / MANIFEST).read_text(encoding="utf-8"))
    report = {"restaurados": 0, "conferidos": 0, "nao_decifrados": []}
    for entry in manifest["arquivos"]:
        stored = folder / entry["fonte"] / (entry["caminho"] + (".dpapi" if entry["tipo"] == "protegido" else ""))
        destination = target / entry["fonte"] / entry["caminho"]
        destination.parent.mkdir(parents=True, exist_ok=True)
        if entry["tipo"] == "protegido":
            if unprotector is None:
                report["nao_decifrados"].append(f"{entry['fonte']}/{entry['caminho']}")
                continue
            destination.write_bytes(unprotector(stored.read_bytes()))
            ok = sha256_of(destination) == entry["sha256_original"]
        else:
            shutil.copy2(stored, destination)
            ok = sha256_of(destination) == entry["sha256"]
        report["restaurados"] += 1
        report["conferidos"] += int(ok)
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="comando", required=True)
    criar = sub.add_parser("criar")
    criar.add_argument("--destino", type=Path)
    criar.add_argument("--projeto", type=Path, help="pasta do repositório local (inclui o histórico Git)")
    criar.add_argument("--incluir", type=Path, action="append", default=[])
    criar.add_argument("--simular", action="store_true", help="só lista o que seria copiado")
    verificar = sub.add_parser("verificar")
    verificar.add_argument("pasta", type=Path)
    restaurar = sub.add_parser("restaurar")
    restaurar.add_argument("pasta", type=Path)
    restaurar.add_argument("--para", required=True, type=Path)
    args = parser.parse_args(argv)

    if args.comando == "criar":
        home = Path.home()
        destination = args.destino or home / "Backups" / "Kobi" / time.strftime("antes-da-fusao-%Y%m%d-%H%M%S")
        manifest = create(destination, sources(os.environ, home, args.projeto, args.incluir), simulate=args.simular)
        for source in manifest["fontes"]:
            state = f"{source['arquivos']} arquivos, {source['bytes'] / 1048576:.1f} MB" if source["existe"] else "não existe"
            print(f"  {source['nome']:26s} {state:28s} {source['origem']}")
        bancos = [e for e in manifest["arquivos"] if e["tipo"] == "sqlite"]
        print(f"bancos: {len(bancos)}  protegidos: {sum(e['tipo'] == 'protegido' for e in manifest['arquivos'])}  "
              f"ignorados: {len(manifest['ignorados'])}")
        for entry in bancos:
            integrity = entry.get("sqlite", {}).get("integridade", "(simulação)")
            print(f"  banco {entry['fonte']}/{entry['caminho']}: integridade {integrity}")
        for warning in manifest["avisos"]:
            print("AVISO:", warning)
        if args.simular:
            print("simulação: nada foi copiado")
            return 0
        report = verify(destination)
        print(f"backup em: {destination}")
        print(f"conferência: {report['iguais']} de {report['conferidos']} arquivos iguais ao manifesto"
              + ("" if report["iguais"] == report["conferidos"] else " — HÁ PROBLEMAS, não apague nada"))
        return 0 if report["iguais"] == report["conferidos"] else 1
    if args.comando == "verificar":
        report = verify(args.pasta)
        print(f"conferidos {report['conferidos']}, iguais {report['iguais']}, ausentes {len(report['ausentes'])}, "
              f"diferentes {len(report['diferentes'])}, bancos com problema {len(report['bancos_com_problema'])}")
        return 0 if report["iguais"] == report["conferidos"] else 1
    report = restore(args.pasta, args.para)
    print(f"restaurados {report['restaurados']}, conferidos {report['conferidos']}, "
          f"não decifrados {len(report['nao_decifrados'])}")
    return 0 if report["restaurados"] == report["conferidos"] and not report["nao_decifrados"] else 1


if __name__ == "__main__":
    sys.exit(main())
