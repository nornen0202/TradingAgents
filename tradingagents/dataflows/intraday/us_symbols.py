"""Explicit equivalent share-class symbols; never drop a class suffix."""


def canonical_symbol(symbol):
    value = str(symbol).strip().upper()
    return {"BRK/A": "BRK-A", "BRK.A": "BRK-A", "BRK A": "BRK-A",
            "BRK/B": "BRK-B", "BRK.B": "BRK-B", "BRK B": "BRK-B"}.get(value, value)


def kis_symbol(symbol):
    value = canonical_symbol(symbol)
    return {"BRK-A": "BRK/A", "BRK-B": "BRK/B"}.get(value, value)
