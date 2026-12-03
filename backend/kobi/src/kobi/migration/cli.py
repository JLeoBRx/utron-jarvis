"""``kobi importar``: importa, só lendo os originais, o conhecimento do Jarvis (atual e original) e do Safra para o
banco do Kobi."""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from kobi_foundation.errors import KobiError

from ..core.config import load_settings


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="kobi importar", description=(
        "Importa, só lendo os originais, a memória, as preferências, os projetos, as conversas e as atividades do "
        "Jarvis (atual e original) e do Safra para o banco central do Kobi. Sem --aplicar, só simula e mostra o "
        "relatório."))
    parser.add_argument("--jarvis", type=Path, help="banco do Jarvis (ultron.sqlite3)")
    parser.add_argument("--jarvis-original", type=Path, dest="jarvis_original",
                        help="banco do Jarvis original (assistant.sqlite3)")
    parser.add_argument("--safra", type=Path, help="banco do Safra (safra.sqlite3)")
    parser.add_argument("--detectar", action="store_true", help="usa os locais padrão dos três bancos, se existirem")
    parser.add_argument("--aplicar", action="store_true", help="grava de verdade (faz backup do banco do Kobi antes)")
    parser.add_argument("--relatorio", type=Path, help="salva o relatório em JSON")
    args = parser.parse_args(argv)
    from kobi_foundation import migrations
    from kobi_foundation.database import make_engine, sqlite_path

    from .service import default_sources, run_import
    from ..storage import MIGRATIONS
    from ..storage.db import make_session_factory

    chosen: list[tuple[str, Path]] = []
    defaults = default_sources(dict(os.environ), Path.home()) if args.detectar else {}
    # o Jarvis atual antes do original: na preferência que divergir, o valor mais recente fica e o antigo vira conflito
    for kind, option in (("jarvis", "jarvis"), ("jarvis-original", "jarvis_original"), ("safra", "safra")):
        given = getattr(args, option)
        path = given or defaults.get(kind)
        if path is not None and (given or path.is_file()):
            chosen.append((kind, path))
    if not chosen:
        print("Nada a importar: indique --jarvis, --jarvis-original e/ou --safra, ou use --detectar.", file=sys.stderr)
        return 2
    try:
        settings = load_settings()
        engine = make_engine(settings.database_url)
        migrations.upgrade(engine, MIGRATIONS, backups_dir=settings.backups_dir)
        reports = run_import(make_session_factory(engine), chosen, dry_run=not args.aplicar,
                             database=sqlite_path(settings.database_url), backups_dir=settings.backups_dir)
        engine.dispose()
    except KobiError as exc:
        print(f"Importação recusada: {exc.message}", file=sys.stderr)
        return 1
    for report in reports:
        created = ", ".join(f"{n} {k.replace('_', ' ')}" for k, n in report["criados"].items() if n) or "nada novo"
        print(f"{report['rotulo']} ({report['arquivo']}, esquema {report['versao_do_esquema']}): {created}")
        print(f"  já importados {report['ja_importados']} · unidos a existentes {report['unidos_a_existentes']} · "
              f"recusados por parecer segredo {report['recusados_por_parecer_segredo']} · conflitos {report['conflitos']}")
        for warning in report["avisos"]:
            print(f"  aviso: {warning}")
    print("SIMULAÇÃO: nada foi gravado. Use --aplicar para importar." if not args.aplicar
          else f"Importado no banco do Kobi em {settings.data_dir} (backup feito antes).")
    if args.relatorio:
        args.relatorio.write_text(json.dumps(reports, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0
