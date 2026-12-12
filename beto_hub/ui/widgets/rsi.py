"""Peças visuais RSI pintadas à mão (o QSS do Qt não tem clip-path).

Cantos chanfrados a 45°, retículas nos vértices, abas trapezoidais, chaves
táticas no lugar de checkboxes e a grade de fundo do display. Todas usam a
paleta CORES do tema; nenhuma tem lógica de negócio.
"""

from __future__ import annotations

import math

from PySide6.QtCore import QPointF, QRectF, QSize, Qt, QTimer
from PySide6.QtGui import QColor, QFontMetrics, QPainter, QPainterPath, QPen, QPolygonF
from PySide6.QtWidgets import (
    QCheckBox, QFrame, QHBoxLayout, QLabel, QPushButton, QSizePolicy, QTabBar, QVBoxLayout, QWidget,
)

from ..theme import CORES, fonte_mono, fonte_titulo


def _cor(nome_ou_hex: str, alfa: int | None = None) -> QColor:
    cor = QColor(CORES.get(nome_ou_hex, nome_ou_hex))
    if alfa is not None:
        cor.setAlpha(alfa)
    return cor


def chanfro(r: QRectF, c: float, cantos: str = "se-id") -> QPolygonF:
    """Polígono do retângulo com cantos cortados a 45°.

    ``cantos``: combinação de "se" (superior esquerdo), "sd", "ie", "id".
    """
    x, y, d, b = r.left(), r.top(), r.right(), r.bottom()
    pts: list[QPointF] = []
    pts += [QPointF(x, y + c), QPointF(x + c, y)] if "se" in cantos else [QPointF(x, y)]
    pts += [QPointF(d - c, y), QPointF(d, y + c)] if "sd" in cantos else [QPointF(d, y)]
    pts += [QPointF(d, b - c), QPointF(d - c, b)] if "id" in cantos else [QPointF(d, b)]
    pts += [QPointF(x + c, b), QPointF(x, b - c)] if "ie" in cantos else [QPointF(x, b)]
    return QPolygonF(pts)


def reticulas(p: QPainter, r: QRectF, braco: float = 9, cor: str = "acento", espessura: float = 1.5) -> None:
    """Colchetes técnicos nos quatro vértices de ``r``."""
    p.setPen(QPen(_cor(cor), espessura, Qt.SolidLine, Qt.SquareCap))
    x, y, d, b = r.left(), r.top(), r.right(), r.bottom()
    for cx, cy, sx, sy in ((x, y, 1, 1), (d, y, -1, 1), (x, b, 1, -1), (d, b, -1, -1)):
        p.drawLine(QPointF(cx, cy), QPointF(cx + sx * braco, cy))
        p.drawLine(QPointF(cx, cy), QPointF(cx, cy + sy * braco))


# ======================================================================= fundo
class FundoTatico(QWidget):
    """Fundo do display: void + grade de 32 px + scanlines quase invisíveis."""

    PASSO = 32

    def paintEvent(self, _evento):  # noqa: N802
        p = QPainter(self)
        r = self.rect()
        p.fillRect(r, _cor("fundo"))
        p.setPen(QPen(_cor("acento", 9), 1))
        for x in range(0, r.width(), self.PASSO):
            p.drawLine(x, 0, x, r.height())
        for y in range(0, r.height(), self.PASSO):
            p.drawLine(0, y, r.width(), y)
        p.setPen(QPen(QColor(0, 0, 0, 38), 1))
        for y in range(0, r.height(), 3):
            p.drawLine(0, y, r.width(), y)


# ======================================================================= botões
class BotaoChanfrado(QPushButton):
    """Botão com dois cantos chanfrados.

    variante: "primario" (laranja RSI, texto escuro), "secundario" (borda ciano)
    ou "padrao". ``etiqueta`` mostra uma tag mono à direita (ex.: atalho e estado).
    ``icone="sync"`` desenha o símbolo de sincronização, que gira com girar(True).
    """

    CHANFRO = 8

    def __init__(self, texto: str, variante: str = "padrao", icone: str | None = None,
                 altura: int = 34, parent=None):
        super().__init__(texto, parent)
        self.variante = variante
        self.icone = icone
        self.altura = altura
        self.etiqueta = ""
        self.cor_etiqueta = "texto_suave"
        self._angulo = 0.0
        self._giro = QTimer(self)
        self._giro.setInterval(40)
        self._giro.timeout.connect(self._girar_passo)
        self.setAttribute(Qt.WA_Hover)
        self.setCursor(Qt.PointingHandCursor)
        self.setFont(fonte_titulo(10.5 if altura >= 40 else 9.5, espaco=16))

    def definir_etiqueta(self, texto: str, cor: str = "texto_suave") -> None:
        self.etiqueta, self.cor_etiqueta = texto, cor
        self.updateGeometry()
        self.update()

    def girar(self, ligado: bool) -> None:
        if ligado:
            self._giro.start()
        else:
            self._giro.stop()
            self._angulo = 0.0
        self.update()

    def _girar_passo(self) -> None:
        self._angulo = (self._angulo + 18) % 360
        self.update()

    def sizeHint(self) -> QSize:  # noqa: N802
        fm = QFontMetrics(self.font())
        largura = fm.horizontalAdvance(self.text().upper()) + 36
        if self.icone:
            largura += 22
        if self.etiqueta:
            largura += QFontMetrics(fonte_mono(8)).horizontalAdvance(self.etiqueta) + 22
        return QSize(largura, self.altura)

    def minimumSizeHint(self) -> QSize:  # noqa: N802
        return self.sizeHint()  # nunca corta o texto

    def paintEvent(self, _evento):  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        forma = chanfro(r, self.CHANFRO, "se-id")
        ativo = self.isEnabled() or self._giro.isActive()  # girando = trabalhando, não apagado
        foco = self.underMouse() and ativo
        apertado = self.isDown()

        if self.variante == "primario":
            fundo = _cor("laranja") if ativo else _cor("casco")
            if foco:
                fundo = QColor("#FF8A33")
            if apertado:
                fundo = QColor("#D95A00")
            borda = fundo if ativo else _cor("borda")
            cor_texto = _cor("fundo") if ativo else _cor("apagado")
        elif self.variante == "secundario":
            fundo = _cor("acento", 40 if foco else 18) if ativo else _cor("casco")
            borda = _cor("acento") if ativo else _cor("borda")
            cor_texto = _cor("acento") if ativo else _cor("apagado")
        else:
            marcado = self.isCheckable() and self.isChecked()
            fundo = _cor("elevado") if (foco or marcado) else _cor("painel")
            borda = _cor("acento") if (foco or marcado) else _cor("borda_viva")
            cor_texto = _cor("acento") if (foco or marcado) else _cor("texto")
            if not ativo:
                fundo, borda, cor_texto = _cor("casco"), _cor("borda"), _cor("apagado")
        if apertado and self.variante != "primario":
            fundo = _cor("acento_escuro")

        p.setPen(QPen(borda, 1))
        p.setBrush(fundo)
        p.drawPolygon(forma)

        x = 14.0
        if self.icone == "sync":
            self._desenhar_sync(p, QPointF(x + 7, r.center().y()), cor_texto)
            x += 22

        # etiqueta à direita (caixa mono)
        largura_etq = 0.0
        if self.etiqueta:
            f = fonte_mono(8)
            p.setFont(f)
            largura_etq = QFontMetrics(f).horizontalAdvance(self.etiqueta) + 12
            caixa = QRectF(r.right() - 10 - largura_etq, r.center().y() - 9, largura_etq, 18)
            p.setPen(QPen(_cor("borda_viva"), 1))
            p.setBrush(_cor("fundo"))
            p.drawRect(caixa)
            p.setPen(_cor(self.cor_etiqueta))
            p.drawText(caixa, Qt.AlignCenter, self.etiqueta)
            largura_etq += 10

        p.setFont(self.font())
        p.setPen(cor_texto)
        area = QRectF(x, r.top(), r.width() - x - 14 - largura_etq, r.height())
        alinhamento = (Qt.AlignLeft if (self.icone or self.etiqueta) else Qt.AlignHCenter) | Qt.AlignVCenter
        p.drawText(area, alinhamento, self.text().upper())

    def _desenhar_sync(self, p: QPainter, centro: QPointF, cor: QColor) -> None:
        p.save()
        p.translate(centro)
        p.rotate(self._angulo)
        p.setPen(QPen(cor, 1.6, Qt.SolidLine, Qt.FlatCap))
        p.setBrush(Qt.NoBrush)
        raio = 6.0
        caixa = QRectF(-raio, -raio, 2 * raio, 2 * raio)
        p.drawArc(caixa, 20 * 16, 140 * 16)
        p.drawArc(caixa, 200 * 16, 140 * 16)
        p.setBrush(cor)
        p.setPen(Qt.NoPen)
        for ang in (20, 200):  # pontas de seta
            a = math.radians(ang)
            ponta = QPointF(raio * math.cos(a), -raio * math.sin(a))
            p.drawPolygon(QPolygonF([ponta + QPointF(-3, 0), ponta + QPointF(3, 0),
                                     ponta + QPointF(0, 3.5 if ang == 20 else -3.5)]))
        p.restore()


class BotaoRapido(QPushButton):
    """Botão pequeno de atalho (MAX, 500K…): chanfro em um canto, texto mono."""

    def __init__(self, texto: str, parent=None):
        super().__init__(texto, parent)
        self.setAttribute(Qt.WA_Hover)
        self.setCursor(Qt.PointingHandCursor)
        self.setFont(fonte_mono(8, negrito=True))
        self.setFixedHeight(22)

    def sizeHint(self) -> QSize:  # noqa: N802
        return QSize(QFontMetrics(self.font()).horizontalAdvance(self.text()) + 18, 22)

    def paintEvent(self, _evento):  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        ativo, foco = self.isEnabled(), self.underMouse() and self.isEnabled()
        p.setPen(QPen(_cor("acento" if foco else ("borda_viva" if ativo else "borda")), 1))
        p.setBrush(_cor("acento_escuro") if self.isDown() else _cor("elevado" if foco else "fundo"))
        p.drawPolygon(chanfro(r, 5, "id"))
        p.setFont(self.font())
        p.setPen(_cor("acento" if foco else ("texto_suave" if ativo else "apagado")))
        p.drawText(r, Qt.AlignCenter, self.text())


# ======================================================================= abas
class AbasChanfradas(QTabBar):
    """Abas trapezoidais alinhadas à base; a ativa ganha topo ciano e marcador laranja."""

    CHANFRO = 9

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setDrawBase(False)
        self.setExpanding(False)
        self.setAttribute(Qt.WA_Hover)
        self.setMouseTracking(True)
        self.setFont(fonte_titulo(10, espaco=18))
        self._sob_mouse = -1

    def tabSizeHint(self, indice: int) -> QSize:  # noqa: N802
        fm = QFontMetrics(self.font())
        return QSize(fm.horizontalAdvance(self.tabText(indice).upper()) + 56, 36)

    def minimumTabSizeHint(self, indice: int) -> QSize:  # noqa: N802
        return self.tabSizeHint(indice)

    def mouseMoveEvent(self, evento):  # noqa: N802
        indice = self.tabAt(evento.position().toPoint())
        if indice != self._sob_mouse:
            self._sob_mouse = indice
            self.update()
        super().mouseMoveEvent(evento)

    def leaveEvent(self, evento):  # noqa: N802
        self._sob_mouse = -1
        self.update()
        super().leaveEvent(evento)

    def paintEvent(self, _evento):  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setFont(self.font())
        atual = self.currentIndex()
        for i in range(self.count()):
            r = QRectF(self.tabRect(i)).adjusted(1.5, 4.5, -1.5, 0.5)
            ativa = i == atual
            forma = chanfro(r, self.CHANFRO, "se-sd")
            if ativa:
                p.setPen(Qt.NoPen)
                p.setBrush(_cor("painel"))
                p.drawPolygon(forma)
                p.setPen(QPen(_cor("borda_viva"), 1))
                p.drawLine(r.bottomLeft(), QPointF(r.left(), r.top() + self.CHANFRO))
                p.drawLine(r.bottomRight(), QPointF(r.right(), r.top() + self.CHANFRO))
                p.setPen(QPen(_cor("acento"), 2))
                p.drawPolyline(QPolygonF([QPointF(r.left(), r.top() + self.CHANFRO),
                                          QPointF(r.left() + self.CHANFRO, r.top()),
                                          QPointF(r.right() - self.CHANFRO, r.top()),
                                          QPointF(r.right(), r.top() + self.CHANFRO)]))
                p.fillRect(QRectF(r.left() + 13, r.center().y() - 2.5, 5, 5), _cor("laranja"))
                cor_texto = _cor("texto")
            else:
                hover = i == self._sob_mouse
                p.setPen(QPen(_cor("borda"), 1))
                p.setBrush(_cor("elevado" if hover else "casco"))
                p.drawPolygon(forma)
                cor_texto = _cor("texto" if hover else "texto_suave")
            p.setPen(cor_texto)
            p.drawText(r.adjusted(26, 0, -14, 0), Qt.AlignVCenter | Qt.AlignLeft, self.tabText(i).upper())


# ======================================================================= painéis
class ModuloRSI(QFrame):
    """Painel modular com retículas nos cantos, título ciano e código (MOD-01).

    Coloque o conteúdo em ``self.corpo`` (um QVBoxLayout).
    """

    def __init__(self, titulo: str, codigo: str = "", parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WA_StyledBackground, False)
        externo = QVBoxLayout(self)
        externo.setContentsMargins(14, 9, 14, 12)
        externo.setSpacing(9)

        cabecalho = QHBoxLayout()
        cabecalho.setSpacing(8)
        self.rotulo_titulo = QLabel(titulo.upper())
        self.rotulo_titulo.setFont(fonte_titulo(10.5, espaco=18))
        self.rotulo_titulo.setStyleSheet(f"color: {CORES['acento']};")
        cabecalho.addWidget(self.rotulo_titulo)
        cabecalho.addStretch(1)
        if codigo:
            tag = QLabel(codigo)
            tag.setFont(fonte_mono(7.5))
            tag.setStyleSheet(f"color: {CORES['apagado']};")
            cabecalho.addWidget(tag)
        externo.addLayout(cabecalho)

        self.corpo = QVBoxLayout()
        self.corpo.setSpacing(6)
        externo.addLayout(self.corpo)

    def paintEvent(self, _evento):  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        p.setPen(QPen(_cor("borda"), 1))
        p.setBrush(_cor("painel"))
        p.drawPolygon(chanfro(r, 12, "sd"))
        # linha sob o título
        y = self.rotulo_titulo.geometry().bottom() + 6.5
        p.setPen(QPen(_cor("borda"), 1))
        p.drawLine(QPointF(r.left() + 14, y), QPointF(r.right() - 14, y))
        p.setPen(QPen(_cor("acento"), 2))
        p.drawLine(QPointF(r.left() + 14, y), QPointF(r.left() + 40, y))
        p.setRenderHint(QPainter.Antialiasing, False)
        reticulas(p, QRectF(self.rect()).adjusted(1, 1, -2, -2), 8, "acento", 1.5)


class CartaoKPI(QFrame):
    """Card compacto de indicador: rótulo, valor mono grande e uma linha de apoio."""

    def __init__(self, rotulo: str, cor: str, parent=None):
        super().__init__(parent)
        self.cor = cor
        self.setMinimumHeight(74)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 9, 14, 9)
        layout.setSpacing(1)
        self.rotulo = QLabel(rotulo.upper())
        self.rotulo.setFont(fonte_titulo(8.5, espaco=16))
        self.rotulo.setStyleSheet(f"color: {CORES['texto_suave']};")
        self.valor = QLabel("—")
        self.valor.setFont(fonte_mono(15, negrito=True))
        self.valor.setStyleSheet(f"color: {CORES[cor]};")
        self.apoio = QLabel("")
        self.apoio.setFont(fonte_mono(7.5))
        self.apoio.setStyleSheet(f"color: {CORES['apagado']};")
        layout.addWidget(self.rotulo)
        layout.addWidget(self.valor)
        layout.addWidget(self.apoio)

    def definir(self, valor: str, apoio: str = "") -> None:
        self.valor.setText(valor)
        self.apoio.setText(apoio)

    def paintEvent(self, _evento):  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        p.setPen(QPen(_cor("borda"), 1))
        p.setBrush(_cor("painel"))
        p.drawPolygon(chanfro(r, 10, "id"))
        p.fillRect(QRectF(r.left(), r.top() + 8, 2, r.height() - 16), _cor(self.cor))
        p.setRenderHint(QPainter.Antialiasing, False)
        p.setPen(QPen(_cor(self.cor), 1.5))
        p.drawLine(int(r.right()) - 8, 1, int(r.right()) - 1, 1)
        p.drawLine(int(r.right()) - 1, 1, int(r.right()) - 1, 8)


# ======================================================================= controles
class ChaveTatica(QCheckBox):
    """Chave retangular estilo cockpit. Mesmo API do QCheckBox (isChecked, toggled…)."""

    TRILHO = QSize(36, 18)

    def __init__(self, texto: str, parent=None):
        super().__init__(texto, parent)
        self.setAttribute(Qt.WA_Hover)
        self.setCursor(Qt.PointingHandCursor)

    def sizeHint(self) -> QSize:  # noqa: N802
        fm = QFontMetrics(self.font())
        return QSize(self.TRILHO.width() + 10 + fm.horizontalAdvance(self.text()) + 4, max(22, fm.height() + 4))

    def minimumSizeHint(self) -> QSize:  # noqa: N802
        return self.sizeHint()

    def hitButton(self, pos) -> bool:  # noqa: N802
        return self.rect().contains(pos)

    def paintEvent(self, _evento):  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        ligado, foco = self.isChecked(), self.underMouse()
        t = QRectF(0.5, (self.height() - self.TRILHO.height()) / 2 + 0.5,
                   self.TRILHO.width() - 1, self.TRILHO.height() - 1)
        p.setPen(QPen(_cor("acento" if (ligado or foco) else "borda_viva"), 1))
        p.setBrush(_cor("acento", 45) if ligado else _cor("fundo"))
        p.drawRect(t)
        lado = t.height() - 6
        x = t.right() - 3 - lado if ligado else t.left() + 3
        p.setPen(Qt.NoPen)
        p.setBrush(_cor("acento") if ligado else _cor("apagado"))
        p.drawRect(QRectF(x, t.top() + 3, lado, lado))
        # marcas de "grip" no trilho
        p.setPen(QPen(_cor("acento" if ligado else "borda_viva", 120), 1))
        gx = t.left() + 7 if ligado else t.right() - 11
        for k in range(3):
            p.drawLine(QPointF(gx + k * 2.5, t.top() + 5), QPointF(gx + k * 2.5, t.bottom() - 5))
        p.setPen(_cor("texto" if (ligado or foco) else "texto_suave"))
        p.setFont(self.font())
        p.drawText(QRectF(self.TRILHO.width() + 10, 0, self.width(), self.height()),
                   Qt.AlignVCenter | Qt.AlignLeft, self.text())


class BarraSegmentada(QWidget):
    """Barra de 10 segmentos para a ocupação do porão (0 a 1)."""

    SEGMENTOS = 10

    def __init__(self, parent=None):
        super().__init__(parent)
        self._fracao = 0.0
        self.setFixedHeight(10)

    def definir(self, fracao: float) -> None:
        self._fracao = max(0.0, min(1.0, fracao))
        self.update()

    def paintEvent(self, _evento):  # noqa: N802
        p = QPainter(self)
        n = self.SEGMENTOS
        vao = 3
        largura = (self.width() - vao * (n - 1)) / n
        cheios = math.ceil(self._fracao * n - 1e-9) if self._fracao > 0 else 0
        cor = _cor("laranja") if self._fracao >= 1 else _cor("acento")
        for i in range(n):
            r = QRectF(i * (largura + vao), 0, largura, self.height())
            if i < cheios:
                p.fillRect(r, cor)
            else:
                p.fillRect(r, _cor("elevado"))
                p.setPen(QPen(_cor("borda"), 1))
                p.drawRect(r.adjusted(0, 0, -1, -1))


class IndicadorPulso(QWidget):
    """Ponto de status que pulsa (online/atenção/erro)."""

    def __init__(self, cor: str = "ok", parent=None):
        super().__init__(parent)
        self.cor = cor
        self._fase = 0.0
        self.setFixedSize(12, 12)
        self._timer = QTimer(self)
        self._timer.setInterval(70)
        self._timer.timeout.connect(self._passo)
        self._timer.start()

    def definir_cor(self, cor: str) -> None:
        self.cor = cor
        self.update()

    def _passo(self) -> None:
        self._fase = (self._fase + 0.12) % (2 * math.pi)
        if self.isVisible():
            self.update()

    def paintEvent(self, _evento):  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        intensidade = 0.5 + 0.5 * math.sin(self._fase)
        p.setPen(Qt.NoPen)
        p.setBrush(_cor(self.cor, int(40 + 70 * intensidade)))
        p.drawEllipse(QRectF(0, 0, 12, 12))
        p.setBrush(_cor(self.cor))
        p.drawRect(QRectF(3.5, 3.5, 5, 5))


class EmblemaRSI(QWidget):
    """Emblema hexagonal geométrico (inspirado, não a marca)."""

    def __init__(self, tamanho: int = 38, parent=None):
        super().__init__(parent)
        self.setFixedSize(tamanho, tamanho)

    @staticmethod
    def _hexagono(cx: float, cy: float, raio: float) -> QPolygonF:
        return QPolygonF([QPointF(cx + raio * math.cos(math.radians(60 * k - 90)),
                                  cy + raio * math.sin(math.radians(60 * k - 90))) for k in range(6)])

    def paintEvent(self, _evento):  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        c = self.width() / 2
        p.setPen(QPen(_cor("acento"), 1.6))
        p.setBrush(_cor("casco"))
        p.drawPolygon(self._hexagono(c, c, c - 1.5))
        p.setPen(QPen(_cor("borda_viva"), 1))
        p.setBrush(Qt.NoBrush)
        p.drawPolygon(self._hexagono(c, c, c * 0.68))
        # chevron central
        caminho = QPainterPath()
        caminho.moveTo(c - c * 0.38, c + c * 0.12)
        caminho.lineTo(c, c - c * 0.3)
        caminho.lineTo(c + c * 0.38, c + c * 0.12)
        p.setPen(QPen(_cor("laranja"), 2.2, Qt.SolidLine, Qt.SquareCap, Qt.MiterJoin))
        p.drawPath(caminho)
        p.setPen(Qt.NoPen)
        p.setBrush(_cor("acento"))
        p.drawRect(QRectF(c - 2, c + c * 0.25, 4, 4))
