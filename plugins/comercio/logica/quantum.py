"""Estimativa do tempo de um salto quantum (sem Qt, sem rede).

A UEX só dá a distância. A velocidade real depende do drive quantum da nave
(cerca de 0,1 a 0,3 Gm/s); usamos um valor típico de drives pequenos/médios
e somamos o preparo (spool + alinhamento). É uma estimativa para comparar rotas.
"""

from __future__ import annotations

VELOCIDADE_GM_S = 0.2  # ≈ 200.000 km/s
PREPARO_S = 10.0       # spool do drive + alinhamento


def tempo_salto(distancia_gm: float | None, velocidade_gm_s: float = VELOCIDADE_GM_S,
                preparo_s: float = PREPARO_S) -> float | None:
    """Segundos estimados para percorrer ``distancia_gm`` (None se a distância é desconhecida)."""
    if distancia_gm is None or distancia_gm < 0 or velocidade_gm_s <= 0:
        return None
    return preparo_s + distancia_gm / velocidade_gm_s
