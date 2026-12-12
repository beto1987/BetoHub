"""Formatação de números no padrão do idioma da interface (1.234.567,89 em português)."""

from __future__ import annotations

from beto_hub.core import i18n


def inteiro(valor: float | None) -> str:
    if valor is None:
        return "—"
    return i18n.numero(valor)


def decimal(valor: float | None, casas: int = 1) -> str:
    if valor is None:
        return "—"
    return i18n.numero(valor, casas)


def aUEC(valor: float | None) -> str:
    return "—" if valor is None else f"{inteiro(valor)} aUEC"


def compacto(valor: float | None) -> str:
    """245300 -> 245,3k ; 1250000 -> 1,25M"""
    if valor is None:
        return "—"
    v = abs(valor)
    sinal = "-" if valor < 0 else ""
    if v >= 1_000_000:
        return f"{sinal}{decimal(v / 1_000_000, 2)}M"
    if v >= 1_000:
        return f"{sinal}{decimal(v / 1_000, 1)}k"
    return f"{sinal}{inteiro(v)}"


# Mesmos tons do tema RSI (success / amber / danger)
CORES_RISCO = {"baixo": "#10B981", "médio": "#F59E0B", "alto": "#EF4444"}


def duracao(segundos: float | None) -> str:
    """200 -> "3 min 20 s" ; 45 -> "45 s" ; 3900 -> "1 h 05 min"."""
    if segundos is None:
        return "—"
    s = int(round(segundos))
    if s < 60:
        return f"{s} s"
    if s < 3600:
        return f"{s // 60} min {s % 60:02d} s"
    return f"{s // 3600} h {(s % 3600) // 60:02d} min"


# Siglas de fabricante como aparecem no jogo (o resto usa a primeira palavra).
SIGLAS_FABRICANTE = {
    "roberts space industries": "RSI", "musashi industrial & starflight concern": "MISC",
    "musashi industrial and starflight concern": "MISC", "consolidated outland": "CNOU",
    "crusader industries": "CRUS", "drake interplanetary": "DRAK", "anvil aerospace": "ANVL",
    "aegis dynamics": "AEGS", "origin jumpworks": "ORIG", "argo astronautics": "ARGO",
    "gatac manufacture": "GAMA", "greycat industrial": "GRIN", "kruger intergalactic": "KRIG",
    "tumbril land systems": "TMBL", "esperia": "ESPR", "aopoa": "AOPP", "mirai": "MRAI", "banu": "BANU",
}


def sigla_fabricante(nome: str) -> str:
    nome = (nome or "").strip()
    if not nome:
        return "—"
    return SIGLAS_FABRICANTE.get(nome.lower(), nome.split()[0].upper()[:6])
