from __future__ import annotations


def cua_so_phat(defense: dict | None) -> int | None:
    if not defense or defense.get("name") != "phat":
        return None
    return int(defense["cua_so"])
