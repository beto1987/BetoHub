"""Formatação e cores usadas pelas telas dos Contratos."""

from __future__ import annotations

import time

from beto_hub.core import i18n
from beto_hub.core.i18n import tr
from ..logica.eventos import ABANDONADO, ATIVO, CONCLUIDO, DESATIVADO, FALHOU, SEM_FIM

CORES_STATUS = {ATIVO: "#4CC9F0", CONCLUIDO: "#10B981", FALHOU: "#EF4444", ABANDONADO: "#F59E0B",
                DESATIVADO: "#7A8FA6", SEM_FIM: "#7A8FA6"}
COR_SUAVE = "#7A8FA6"
COR_TEXTO = "#E6EDF3"


def numero(v: float | None) -> str:
    if v is None:
        return "—"
    return i18n.numero(v)


def duracao(segundos: float | None) -> str:
    if segundos is None:
        return "—"
    minutos = int(segundos // 60)
    if minutos < 60:
        return tr("{n} min", n=minutos)
    horas, minutos = divmod(minutos, 60)
    if horas < 48:
        return f"{horas} h {minutos:02d}"
    return tr("{n} dias", n=horas // 24)


def data_hora(epoch: float | None) -> str:
    return i18n.data_curta(epoch)
