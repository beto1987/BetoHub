"""Preço médio de venda por SCU de cada mineral, com os preços da UEX (commodities_prices_all).

Usa o mineral refinado ("Aluminum"), que é como o minério de nave é vendido depois do
refino. As entradas de minério bruto ("Iron (Ore)", "Quantainium (Raw)") ficam de fora:
são vendidas em poucos lugares e por bem menos. Gemas (Hadanite...) não têm sufixo.
A média é simples, entre os terminais que compram o mineral (price_sell > 0).
"""

from __future__ import annotations

import re
from typing import Any, Iterable

from .refino import chave_minerio

_BRUTO = re.compile(r"\((raw|ore)\)", re.I)


class TabelaPrecos:
    def __init__(self, medias: dict[str, float] | None = None):
        self._medias = dict(medias or {})

    @classmethod
    def de_uex(cls, linhas: Iterable[dict[str, Any]]) -> "TabelaPrecos":
        somas: dict[str, list[float]] = {}
        for p in linhas or []:
            if not isinstance(p, dict):
                continue
            nome = str(p.get("commodity_name") or "")
            if not nome or _BRUTO.search(nome):
                continue
            try:
                preco = float(p.get("price_sell") or 0)
            except (TypeError, ValueError):
                continue
            if preco > 0:
                somas.setdefault(chave_minerio(nome), []).append(preco)
        return cls({k: sum(v) / len(v) for k, v in somas.items() if k})

    def media(self, minerio: str) -> float | None:
        return self._medias.get(chave_minerio(minerio))

    def __len__(self) -> int:
        return len(self._medias)
