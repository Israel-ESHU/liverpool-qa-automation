import unicodedata


def normalize(value: str) -> str:
    """Minúsculas, sin acentos y sin espacios extra (para comparar textos y slugs)."""
    value = unicodedata.normalize("NFKD", value or "")
    value = "".join(c for c in value if not unicodedata.combining(c))
    return " ".join(value.lower().split())


def matches(text: str, required=None, any_of=None, exclude=None) -> bool:
    """True si `text` contiene todas las palabras de `required`, al menos una de `any_of`
    y ninguna de `exclude`."""
    t = normalize(text).replace("-", " ")
    if exclude and any(normalize(w) in t for w in exclude):
        return False
    if required and not all(normalize(w) in t for w in required):
        return False
    if any_of and not any(normalize(w) in t for w in any_of):
        return False
    return True
