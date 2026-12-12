"""Aplica o tema RSI (paleta + fontes + folha de estilo QSS).

A identidade segue a Roberts Space Industries: superfícies quase pretas,
telemetria em ciano, ação principal em laranja, cantos chanfrados (pintados
pelos widgets em ``widgets/rsi.py``, já que o QSS não tem clip-path).
"""

from __future__ import annotations

from PySide6.QtGui import QColor, QFont, QFontDatabase, QPalette
from PySide6.QtWidgets import QApplication

from ...core.logging_setup import obter_logger
from ...core.paths import pasta_tema

log = obter_logger("tema")

# Tokens oficiais (--rsi-*) — mude aqui para mudar o app inteiro.
RSI = {
    "void": "#060A0F",          # fundo principal e campos
    "hull": "#0A1017",          # cabeçalhos e barras secundárias
    "panel": "#0E1620",         # cards e painéis modulares
    "elevated": "#141F2D",      # hover de linhas e estados ativos
    "border": "#1E2E42",        # divisores sutis
    "border_bright": "#2E4766", # bordas de foco e controles
    "cyan": "#4CC9F0",          # telemetria, títulos de módulos, aba ativa
    "orange": "#FF6B00",        # ação principal, alerta crítico
    "amber": "#F59E0B",         # risco médio / atenção
    "success": "#10B981",       # lucro, online
    "danger": "#EF4444",        # risco alto / erro
    "text": "#E6EDF3",
    "muted": "#7A8FA6",
    "dim": "#4A5B6E",
}

# Nomes usados pelo QSS ({{chave}}) e pelo resto do código.
CORES = {
    "fundo": RSI["void"],
    "casco": RSI["hull"],
    "painel": RSI["panel"],
    "painel2": RSI["elevated"],
    "elevado": RSI["elevated"],
    "borda": RSI["border"],
    "borda_viva": RSI["border_bright"],
    "acento": RSI["cyan"],
    "acento_escuro": "#12304A",   # seleção (ciano bem escurecido)
    "laranja": RSI["orange"],
    "alerta": RSI["amber"],
    "perigo": RSI["danger"],
    "ok": RSI["success"],
    "texto": RSI["text"],
    "texto_suave": RSI["muted"],
    "apagado": RSI["dim"],
    "cabecalho_tabela": "#090F17",
}

# Primeira família instalada de cada lista vence. As do topo são as da
# especificação; as do fim vêm com o Windows 10/11. Arquivos .ttf/.otf em
# theme/fontes/ são carregados antes, então dá para embutir Rajdhani etc.
FONTES_TITULO = ("Rajdhani", "Orbitron", "Chakra Petch", "Bahnschrift", "Segoe UI")
FONTES_MONO = ("JetBrains Mono", "Fira Code", "Cascadia Mono", "Consolas", "Courier New")
FONTES_TEXTO = ("Inter", "Segoe UI", "Arial")

FONTES: dict[str, str] = {"titulo": "Segoe UI", "mono": "Consolas", "texto": "Segoe UI"}


def _carregar_fontes_embutidas() -> None:
    pasta = pasta_tema() / "fontes"
    if not pasta.is_dir():
        return
    for arquivo in sorted(pasta.iterdir()):
        if arquivo.suffix.lower() in (".ttf", ".otf"):
            if QFontDatabase.addApplicationFont(str(arquivo)) < 0:
                log.warning("Fonte não carregou: %s", arquivo.name)


def _escolher(preferidas: tuple[str, ...]) -> str:
    disponiveis = set(QFontDatabase.families())
    for nome in preferidas:
        if nome in disponiveis:
            return nome
    return QApplication.font().family()


def _px(pt: float) -> int:
    """Pontos -> pixels a 96 DPI. Em pixels, como no QSS, o tamanho não depende do DPI
    informado pela tela (o Qt já escala para monitores de alta densidade)."""
    return max(1, round(pt * 4 / 3))


def fonte_titulo(pt: float = 10, peso: QFont.Weight = QFont.DemiBold, espaco: float = 14) -> QFont:
    """Fonte de cabeçalhos/botões (use texto em MAIÚSCULAS). ``espaco`` em % do tamanho."""
    f = QFont(FONTES["titulo"])
    f.setPixelSize(_px(pt))
    f.setWeight(peso)
    f.setLetterSpacing(QFont.PercentageSpacing, 100 + espaco)
    return f


def fonte_mono(pt: float = 9.5, negrito: bool = False) -> QFont:
    """Fonte de números, preços, SCU e atalhos (algarismos de largura fixa)."""
    f = QFont(FONTES["mono"])
    f.setPixelSize(_px(pt))
    f.setStyleHint(QFont.Monospace)
    # Peso sempre explícito: sem isso o QPainter herda o do widget (ex.: semibold do
    # botão) e o texto sai mais largo do que o medido com QFontMetrics.
    f.setWeight(QFont.Bold if negrito else QFont.Normal)
    return f


def aplicar_tema(app: QApplication) -> None:
    app.setStyle("Fusion")  # base neutra que respeita bem o QSS

    paleta = QPalette()
    c = {k: QColor(v) for k, v in CORES.items()}
    paleta.setColor(QPalette.Window, c["fundo"])
    paleta.setColor(QPalette.WindowText, c["texto"])
    paleta.setColor(QPalette.Base, c["fundo"])
    paleta.setColor(QPalette.AlternateBase, c["painel"])
    paleta.setColor(QPalette.Text, c["texto"])
    paleta.setColor(QPalette.Button, c["painel"])
    paleta.setColor(QPalette.ButtonText, c["texto"])
    paleta.setColor(QPalette.Highlight, c["acento_escuro"])
    paleta.setColor(QPalette.HighlightedText, c["texto"])
    paleta.setColor(QPalette.ToolTipBase, c["casco"])
    paleta.setColor(QPalette.ToolTipText, c["texto"])
    paleta.setColor(QPalette.PlaceholderText, c["apagado"])
    paleta.setColor(QPalette.Link, c["acento"])
    app.setPalette(paleta)

    _carregar_fontes_embutidas()
    FONTES["titulo"] = _escolher(FONTES_TITULO)
    FONTES["mono"] = _escolher(FONTES_MONO)
    FONTES["texto"] = _escolher(FONTES_TEXTO)
    base = QFont(FONTES["texto"])
    base.setPixelSize(13)
    app.setFont(base)

    arquivo = pasta_tema() / "scifi.qss"
    try:
        qss = arquivo.read_text(encoding="utf-8")
    except OSError:
        log.exception("Folha de estilo não encontrada: %s (seguindo sem ela)", arquivo)
        return
    trocas = {**CORES, "fonte": FONTES["texto"], "fonte_titulo": FONTES["titulo"], "fonte_mono": FONTES["mono"],
              "pasta_tema": pasta_tema().as_posix()}
    for chave, valor in trocas.items():
        qss = qss.replace("{{" + chave + "}}", valor)
    app.setStyleSheet(qss)
    log.info("Tema RSI aplicado (títulos: %s · números: %s · texto: %s)",
             FONTES["titulo"], FONTES["mono"], FONTES["texto"])


def repolir(widget) -> None:
    """Reaplica o estilo depois de mudar uma propriedade usada no QSS."""
    widget.style().unpolish(widget)
    widget.style().polish(widget)
    widget.update()
