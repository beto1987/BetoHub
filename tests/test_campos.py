"""Filtro global de campos: o scroll do mouse não troca a opção de uma lista fechada."""

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest  # noqa: E402

QtCore = pytest.importorskip("PySide6.QtCore")
from PySide6.QtCore import QPoint, QPointF, Qt  # noqa: E402
from PySide6.QtGui import QWheelEvent  # noqa: E402
from PySide6.QtWidgets import QApplication, QComboBox, QScrollArea, QVBoxLayout, QWidget  # noqa: E402

from beto_hub.ui.widgets.campos import instalar_dicas_discretas  # noqa: E402


@pytest.fixture(scope="module")
def app():
    a = QApplication.instance() or QApplication([])
    filtro = instalar_dicas_discretas(a)
    yield a
    a.removeEventFilter(filtro)


def _girar(alvo, para_baixo=True):
    delta = -120 if para_baixo else 120
    ev = QWheelEvent(QPointF(5, 5), QPointF(5, 5), QPoint(0, 0), QPoint(0, delta),
                     Qt.NoButton, Qt.NoModifier, Qt.NoScrollPhase, False)
    QApplication.sendEvent(alvo, ev)
    return ev


def _pagina_com_combo(editavel: bool):
    area = QScrollArea()
    area.resize(200, 120)
    conteudo = QWidget()
    lay = QVBoxLayout(conteudo)
    combo = QComboBox()
    combo.setEditable(editavel)
    combo.addItems(["A", "B", "C"])
    lay.addWidget(combo)
    lay.addSpacing(1000)  # página alta, para poder rolar
    area.setWidget(conteudo)
    area.show()
    return area, combo


@pytest.mark.parametrize("editavel", [False, True])
def test_scroll_nao_troca_opcao_de_lista_fechada(app, editavel):
    area, combo = _pagina_com_combo(editavel)
    ev = _girar(combo.lineEdit() if editavel else combo)
    assert combo.currentIndex() == 0
    # Ignorado: num giro real do mouse o Qt repassa o evento ao pai e a página rola.
    # (Eventos enviados por código não sobem para o pai, por isso não medimos a rolagem.)
    assert not ev.isAccepted()
    area.close()


def test_scroll_funciona_na_lista_aberta(app):
    area, combo = _pagina_com_combo(False)
    combo.showPopup()
    assert combo.view().isVisible()
    ev = _girar(combo)
    assert ev.isAccepted() or combo.currentIndex() != 0  # o filtro não bloqueia com a lista aberta
    combo.hidePopup()
    area.close()
