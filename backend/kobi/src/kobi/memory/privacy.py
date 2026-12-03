"""Recusa de segredos na memória — portada do assistente anterior (mesma regra e mesmos casos; ver docs/kobi).

O Kobi não guarda na memória senhas, *tokens*, chaves, códigos de verificação, CPF nem números de cartão. Na
importação, o que parece segredo não entra; nos registros arquivados, só os trechos que parecem segredo são redigidos.
"""
from __future__ import annotations

import re
from typing import Any

SECRET_RE = re.compile(
    r"(senha|password|passwd|token|api[_ -]?key|secret|credencia|private key|chave privada|"
    r"seed phrase|cvv|\bpin\b|c[oó]digo de (?:seguran[cç]a|verifica[cç][aã]o|acesso)|\b2fa\b|\botp\b|"
    r"\b\d{3}\.?\d{3}\.?\d{3}-?\d{2}\b|\b(?:\d[ -]?){13,19}\b)",
    re.IGNORECASE,
)
REDACTED = "[redigido]"


def looks_secret(text: Any) -> bool:
    return bool(SECRET_RE.search(str(text or "")))


def redact(value: Any) -> Any:
    """Copia ``value`` trocando por ``[redigido]`` todo texto que pareça segredo (em listas e dicionários também)."""
    if isinstance(value, str):
        return REDACTED if looks_secret(value) else value
    if isinstance(value, dict):
        return {key: (REDACTED if looks_secret(key) and isinstance(item, str) else redact(item)) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [redact(item) for item in value]
    return value
