"""A identidade visual tem fonte única e respeita o contraste mínimo (WCAG 2.x)."""
import importlib.util
import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("tokens_build", REPO / "packages" / "design-tokens" / "build.py")
build = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build)
TOKENS = build.load()
AUTHOR_PALETTE = {"fundo": "#101114", "superficie": "#191B20", "superficie-elevada": "#23262D", "vermelho": "#E32636",
                  "vermelho-profundo": "#8F1725", "texto": "#F2F2F2", "texto-secundario": "#A6A8AF"}


def test_the_seven_colours_defined_by_the_author_are_untouched():
    for name, value in AUTHOR_PALETTE.items():
        assert TOKENS["color"][name] == value, name


def test_every_declared_pair_meets_its_minimum_contrast():
    assert len(TOKENS["contrast"]) >= 20
    for pair in TOKENS["contrast"]:
        ratio = build.contrast(TOKENS["color"][pair["texto"]], TOKENS["color"][pair["fundo"]])
        assert ratio >= pair["minimo"], f'{pair["texto"]} sobre {pair["fundo"]}: {ratio:.2f} < {pair["minimo"]}'


def test_generated_css_is_in_sync_with_the_source():
    assert build.main(["--check"]) == 0


def test_stylesheets_use_tokens_instead_of_loose_colours():
    """Nos estilos, cor só vem de variável. Exceções: transparências em rgba() e o arquivo de tokens gerado."""
    sheets = [REPO / "backend" / "portal" / "src" / "kobi_portal" / "static" / "css" / "site.css"]
    for folder in (REPO / "apps" / "admin" / "src", REPO / "apps" / "kobi" / "src", REPO / "packages" / "ui" / "src"):
        if folder.is_dir():
            sheets += [p for p in folder.rglob("*.css") if p.name != "tokens.css"]
    assert len(sheets) >= 4
    for sheet in sheets:
        text = re.sub(r"/\*.*?\*/", "", sheet.read_text(encoding="utf-8"), flags=re.S)
        loose = re.findall(r"#[0-9a-fA-F]{3,8}\b", text)
        assert not loose, f"{sheet.name}: cores fora dos tokens {sorted(set(loose))}"


def test_the_check_passes_on_a_windows_checkout_with_crlf(tmp_path):
    """O Git do Windows converte LF em CRLF no checkout: a conferência não pode acusar isso como desatualizado."""
    import shutil
    for folder in ("packages/design-tokens", "backend/portal/src/kobi_portal/static", "backend/portal/src/kobi_portal/templates"):
        shutil.copytree(REPO / folder, tmp_path / folder, ignore=shutil.ignore_patterns("node_modules", "__pycache__"))
    copy_spec = importlib.util.spec_from_file_location("tokens_copy", tmp_path / "packages" / "design-tokens" / "build.py")
    copy = importlib.util.module_from_spec(copy_spec)
    copy_spec.loader.exec_module(copy)
    converted = 0
    for path in copy.outputs():
        if path.suffix != ".woff2":
            lf = path.read_bytes().replace(b"\r\n", b"\n")              # no Windows a cópia já vem em CRLF
            path.write_bytes(lf.replace(b"\n", b"\r\n"))
            converted += 1
    assert converted > 10 and copy.main(["--check"]) == 0
    font = next(p for p in copy.outputs() if p.suffix == ".woff2")
    font.write_bytes(font.read_bytes() + b"\x00")                   # fonte alterada continua sendo pega
    assert copy.main(["--check"]) == 1
