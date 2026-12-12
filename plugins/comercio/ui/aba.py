"""Aba principal do Comércio (visual RSI).

Esquerda: módulos MOD-01 (carga e capital) e NAV-02 (filtros de rota) e os botões
de execução. Direita: KPIs, ordenação + busca rápida, matriz de rotas e o
inspetor da rota selecionada.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from PySide6.QtCore import QRectF, QSortFilterProxyModel, Qt
from PySide6.QtGui import QColor, QFont, QFontMetrics, QPen
from PySide6.QtWidgets import (
    QAbstractItemView, QComboBox, QCompleter, QDoubleSpinBox, QFrame, QHBoxLayout, QHeaderView,
    QLabel, QLineEdit, QScrollArea, QSizePolicy, QSpinBox, QStyle, QStyledItemDelegate, QStyleOptionViewItem,
    QTableView, QVBoxLayout, QWidget,
)

from beto_hub.core.i18n import tr
from beto_hub.ui.theme import CORES, FONTES, fonte_mono, fonte_titulo, repolir
from beto_hub.ui.widgets.rsi import (
    BarraSegmentada, BotaoChanfrado, BotaoRapido, CartaoKPI, ChaveTatica, ModuloRSI,
)

from ..logica.modelos import ParametrosBusca, Rota
from ..logica.quantum import tempo_salto
from ..logica.rotas import ORDENACOES
from . import formato as fmt
from .modelo_tabela import COL, PAPEL_ORDENACAO, PAPEL_ROTA, ModeloRotas

if TYPE_CHECKING:
    from ..controlador import ControladorComercio

# Como cada opção de "Ordenar por" vira ordenação de coluna da tabela
ORDEM_TABELA = {
    "eficiencia": (COL["Eficiência (aUEC/Gm)"], Qt.DescendingOrder),
    "lucro": (COL["Lucro"], Qt.DescendingOrder),
    "risco_menor": (COL["Risco"], Qt.AscendingOrder),
    "risco_maior": (COL["Risco"], Qt.DescendingOrder),
    "distancia": (COL["Distância (Gm)"], Qt.AscendingOrder),
}

# Atalhos de capital (valor, texto do botão)
CAPITAL_RAPIDO = ((500_000, "500K"), (1_500_000, "1.5M"), (5_000_000, "5.0M"))
LARGURA_PAINEL = 330


def _combo_pesquisavel(combo: QComboBox) -> None:
    """Permite digitar para filtrar (ex.: "cat" encontra "Caterpillar")."""
    combo.setEditable(True)
    combo.setInsertPolicy(QComboBox.NoInsert)
    completer = combo.completer()
    completer.setFilterMode(Qt.MatchContains)
    completer.setCompletionMode(QCompleter.PopupCompletion)
    completer.setCaseSensitivity(Qt.CaseInsensitive)


def _rotulo(texto: str, papel: str = "rotulo") -> QLabel:
    r = QLabel(texto)
    r.setProperty("papel", papel)
    return r


def _com_sufixo(campo: QWidget, sufixo: str, cor: str) -> QWidget:
    """Campo numérico com o sufixo (SCU, aUEC) numa caixa colada à direita."""
    caixa = QWidget()
    linha = QHBoxLayout(caixa)
    linha.setContentsMargins(0, 0, 0, 0)
    linha.setSpacing(0)
    linha.addWidget(campo, 1)
    etiqueta = QLabel(sufixo)
    etiqueta.setFont(fonte_mono(8, negrito=True))
    etiqueta.setAlignment(Qt.AlignCenter)
    etiqueta.setStyleSheet(f"background: {CORES['casco']}; border: 1px solid {CORES['borda_viva']};"
                           f" border-left: none; padding: 0 9px; color: {CORES[cor]};")
    linha.addWidget(etiqueta)
    return caixa


class FiltroRotas(QSortFilterProxyModel):
    """Busca instantânea por mercadoria ou local (origem/destino)."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._termo = ""

    def definir_termo(self, texto: str) -> None:
        self._termo = texto.strip().casefold()
        self.invalidateFilter()

    def filterAcceptsRow(self, linha: int, pai) -> bool:  # noqa: N802
        if not self._termo:
            return True
        r = self.sourceModel().rota(linha)
        if r is None:
            return False
        alvo = " ".join((r.mercadoria, r.origem.rotulo, r.origem.descricao, r.destino.rotulo, r.destino.descricao))
        return self._termo in alvo.casefold()


class DelegadoRotas(QStyledItemDelegate):
    """Badge de risco e marcador laranja na linha selecionada."""

    def paint(self, p, opcao, indice):
        if indice.column() != COL["Risco"]:
            super().paint(p, opcao, indice)
        else:
            opt = QStyleOptionViewItem(opcao)
            self.initStyleOption(opt, indice)
            opt.text = ""
            estilo = opt.widget.style() if opt.widget else None
            if estilo:
                estilo.drawControl(QStyle.CE_ItemViewItem, opt, p, opt.widget)
            rota: Rota | None = indice.data(PAPEL_ROTA)
            if rota is not None:
                self._badge(p, opcao.rect, rota)
        if opcao.state & QStyle.State_Selected and indice.column() == 0:
            p.fillRect(QRectF(opcao.rect.left(), opcao.rect.top(), 2, opcao.rect.height()), QColor(CORES["laranja"]))

    @staticmethod
    def _badge(p, rect, rota: Rota) -> None:
        cor = QColor(fmt.CORES_RISCO.get(rota.nivel_risco, CORES["texto"]))
        texto = f"{tr(rota.nivel_risco).upper()} {rota.risco:>2}"
        fonte = fonte_mono(8)
        largura = QFontMetrics(fonte).horizontalAdvance(texto) + 14
        caixa = QRectF(rect.right() - 8 - largura, rect.center().y() - 8.5, largura, 17)
        p.save()
        fundo = QColor(cor)
        fundo.setAlpha(28)
        borda = QColor(cor)
        borda.setAlpha(150)
        p.setPen(QPen(borda, 1))
        p.setBrush(fundo)
        p.drawRect(caixa.adjusted(0.5, 0.5, -0.5, -0.5))
        p.setFont(fonte)
        p.setPen(cor)
        p.drawText(caixa, Qt.AlignCenter, texto)
        p.restore()

    def sizeHint(self, opcao, indice):
        tamanho = super().sizeHint(opcao, indice)
        if indice.column() == COL["Risco"]:
            tamanho.setWidth(max(tamanho.width(), 108))
        return tamanho


class AbaComercio(QWidget):
    def __init__(self, controlador: "ControladorComercio", publicar_log, parent=None):
        super().__init__(parent)
        self.c = controlador
        self._publicar_log = publicar_log  # callback(rota) -> envia ao Log do Capitão
        self._carregando_form = False
        self._todas_rotas: list[Rota] = []

        layout = QHBoxLayout(self)
        layout.setContentsMargins(4, 10, 4, 4)
        layout.setSpacing(12)
        layout.addWidget(self._criar_formulario())
        layout.addWidget(self._criar_resultados(), 1)

        self.c.dadosAtualizados.connect(self._ao_dados)
        self.c.rotasCalculadas.connect(self._ao_rotas)
        self.c.status.connect(self._ao_status)
        self.c.ocupado.connect(self._ao_ocupado)
        self.c.naveSugerida.connect(self._ao_nave_sugerida)

        if self.c.precos:
            self._ao_dados()
        if self.c.rotas:
            self._ao_rotas(self.c.rotas)
        self._atualizar_porao()

    # ================================================================ montagem
    def _criar_formulario(self) -> QWidget:
        painel = QWidget()
        layout = QVBoxLayout(painel)
        layout.setContentsMargins(0, 0, 6, 0)
        layout.setSpacing(10)

        # ---- MOD-01: carga e capital
        modulo = ModuloRSI(tr("CARGA E CAPITAL"), "MOD-01")
        corpo = modulo.corpo

        topo = QHBoxLayout()
        topo.addWidget(_rotulo(tr("Nave").upper()))
        topo.addStretch(1)
        self.tag_nave = _rotulo("", "tag")
        topo.addWidget(self.tag_nave)
        corpo.addLayout(topo)
        self.nave = QComboBox()
        _combo_pesquisavel(self.nave)
        self.nave.setToolTip(tr("Escolha a nave para preencher o SCU, ou digite o SCU à mão."))
        self.nave.currentIndexChanged.connect(self._ao_escolher_nave)
        corpo.addWidget(self.nave)

        topo = QHBoxLayout()
        topo.addWidget(_rotulo(tr("CARGA (SCU)")))
        topo.addStretch(1)
        self.metrica_porao = _rotulo("", "metrica")
        topo.addWidget(self.metrica_porao)
        corpo.addLayout(topo)
        self.scu = QSpinBox()
        self.scu.setRange(1, 100_000)
        self.scu.setValue(int(self.c.opcao("scu")))
        self.scu.valueChanged.connect(self._atualizar_porao)
        linha = QHBoxLayout()
        linha.setSpacing(6)
        linha.addWidget(_com_sufixo(self.scu, "SCU", "acento"), 1)
        self.botao_max = BotaoRapido("MAX")
        self.botao_max.setFixedHeight(30)
        self.botao_max.setToolTip(tr("Usa toda a carga da nave escolhida."))
        self.botao_max.clicked.connect(self._carga_maxima)
        linha.addWidget(self.botao_max)
        corpo.addLayout(linha)
        self.barra_porao = BarraSegmentada()
        corpo.addWidget(self.barra_porao)

        corpo.addSpacing(2)
        corpo.addWidget(_rotulo(tr("CAPITAL (aUEC)")))
        self.capital = QDoubleSpinBox()
        self.capital.setDecimals(0)
        self.capital.setRange(1, 1e12)
        self.capital.setGroupSeparatorShown(True)
        self.capital.setSingleStep(10_000)
        self.capital.setValue(float(self.c.opcao("capital")))
        corpo.addWidget(_com_sufixo(self.capital, "aUEC", "laranja"))
        linha = QHBoxLayout()
        linha.setSpacing(6)
        for valor, texto in CAPITAL_RAPIDO:
            botao = BotaoRapido(texto)
            botao.clicked.connect(lambda *_, v=valor: self.capital.setValue(v))
            linha.addWidget(botao, 1)
        corpo.addLayout(linha)
        layout.addWidget(modulo)

        # ---- NAV-02: filtros de rota
        modulo = ModuloRSI(tr("FILTROS DE ROTA"), "NAV-02")
        corpo = modulo.corpo
        corpo.addWidget(_rotulo(tr("SISTEMA")))
        self.sistema = QComboBox()
        self.sistema.currentIndexChanged.connect(self._ao_mudar_sistema)
        corpo.addWidget(self.sistema)
        corpo.addWidget(_rotulo(tr("ONDE ESTOU")))
        self.origem = QComboBox()
        _combo_pesquisavel(self.origem)
        self.origem.setToolTip(tr("Terminal onde você está agora (onde vai comprar)."))
        corpo.addWidget(self.origem)
        corpo.addSpacing(2)
        self.entre_sistemas = ChaveTatica(tr("Incluir rotas entre sistemas"))
        self.entre_sistemas.setChecked(bool(self.c.opcao("entre_sistemas")))
        corpo.addWidget(self.entre_sistemas)
        self.ignorar_jogadores = ChaveTatica(tr("Ignorar terminais de jogadores"))
        self.ignorar_jogadores.setChecked(bool(self.c.opcao("ignorar_jogadores")))
        corpo.addWidget(self.ignorar_jogadores)
        layout.addWidget(modulo)

        # ---- execução
        self.botao_buscar = BotaoChanfrado(tr("BUSCAR ROTAS"), "primario", altura=44)
        self.botao_buscar.clicked.connect(self.buscar)
        self.botao_atualizar = BotaoChanfrado(tr("ATUALIZAR PREÇOS UEX"), "secundario", icone="sync")
        self.botao_atualizar.setToolTip(tr("Baixa os preços mais recentes da UEX agora."))
        self.botao_atualizar.clicked.connect(lambda: self.c.carregar_dados(forcar=True))
        layout.addSpacing(2)
        layout.addWidget(self.botao_buscar)
        layout.addWidget(self.botao_atualizar)

        self.rotulo_status = QLabel(tr("Carregando dados da UEX…"))
        self.rotulo_status.setWordWrap(True)
        self.rotulo_status.setProperty("papel", "ajuda")
        layout.addWidget(self.rotulo_status)
        layout.addStretch(1)

        # Rola só se a janela for baixa demais para os dois módulos.
        rolagem = QScrollArea()
        rolagem.setWidget(painel)
        rolagem.setWidgetResizable(True)
        rolagem.setFrameShape(QFrame.NoFrame)
        rolagem.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        rolagem.setFixedWidth(LARGURA_PAINEL)
        rolagem.setStyleSheet("QScrollArea, QScrollArea > QWidget > QWidget { background: transparent; }")
        return rolagem

    def _criar_resultados(self) -> QWidget:
        painel = QWidget()
        layout = QVBoxLayout(painel)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)

        # ---- KPIs
        kpis = QHBoxLayout()
        kpis.setSpacing(10)
        self.kpi_lucro = CartaoKPI(tr("Melhor lucro líquido"), "ok")
        self.kpi_eficiencia = CartaoKPI(tr("Eficiência de salto"), "acento")
        self.kpi_rotas = CartaoKPI(tr("Rotas viáveis encontradas"), "laranja")
        for cartao in (self.kpi_lucro, self.kpi_eficiencia, self.kpi_rotas):
            kpis.addWidget(cartao)
        self.kpi_eficiencia.setToolTip(tr(
            "Eficiência = lucro ÷ distância (Gm). Passe o mouse sobre o risco para ver os motivos "
            "e sobre origem/destino para ver o local completo. Preços: comunidade UEX Corp."
        ))
        layout.addLayout(kpis)

        # ---- ordenação e busca rápida
        topo = QHBoxLayout()
        topo.setSpacing(8)
        topo.addWidget(_rotulo(tr("Ordenar por:").rstrip(":").upper()))
        self.ordenacao = QComboBox()
        for chave, (rotulo, _f, _d) in ORDENACOES.items():
            self.ordenacao.addItem(tr(rotulo), chave)
        indice = self.ordenacao.findData(self.c.opcao("ordenacao"))
        self.ordenacao.setCurrentIndex(max(0, indice))
        self.ordenacao.currentIndexChanged.connect(self._ao_mudar_ordenacao)
        self.ordenacao.setMinimumWidth(190)
        topo.addWidget(self.ordenacao)
        self.busca = QLineEdit()
        self.busca.setPlaceholderText(tr("Filtrar por mercadoria ou local…"))
        self.busca.setClearButtonEnabled(True)
        self.busca.setMaximumWidth(320)
        self.busca.textChanged.connect(self._ao_buscar_texto)
        topo.addWidget(self.busca, 1)
        topo.addStretch(1)
        self.rotulo_total = _rotulo("", "metrica")
        topo.addWidget(self.rotulo_total)
        layout.addLayout(topo)

        # ---- matriz de rotas
        self.modelo = ModeloRotas(self)
        self.proxy = FiltroRotas(self)
        self.proxy.setSourceModel(self.modelo)
        self.proxy.setSortRole(PAPEL_ORDENACAO)

        self.tabela = QTableView()
        self.tabela.setModel(self.proxy)
        self.tabela.setItemDelegate(DelegadoRotas(self.tabela))
        self.tabela.setSortingEnabled(True)  # clique no cabeçalho alterna maior/menor
        self.tabela.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.tabela.setSelectionMode(QAbstractItemView.SingleSelection)
        self.tabela.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.tabela.setAlternatingRowColors(True)
        self.tabela.setShowGrid(False)
        self.tabela.setMouseTracking(True)
        self.tabela.verticalHeader().setDefaultSectionSize(30)
        self.tabela.verticalHeader().hide()  # a posição na lista não diz nada depois de reordenar
        cab = self.tabela.horizontalHeader()
        cab.setHighlightSections(False)
        cab.setSectionResizeMode(QHeaderView.Interactive)
        for coluna in ("Mercadoria", "Origem", "Destino"):  # textos dividem a sobra; números no tamanho exato
            cab.setSectionResizeMode(COL[coluna], QHeaderView.Stretch)
        cab.setMinimumSectionSize(48)
        self._ajustar_colunas()
        self.tabela.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.tabela.setWordWrap(False)
        self.tabela.setTextElideMode(Qt.ElideRight)
        cab.setDefaultAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        self.tabela.doubleClicked.connect(lambda *_: self._registrar_no_log())
        self.tabela.selectionModel().selectionChanged.connect(self._ao_selecionar)
        layout.addWidget(self.tabela, 1)

        layout.addWidget(self._criar_inspetor())
        return painel

    def _criar_inspetor(self) -> QWidget:
        modulo = ModuloRSI(tr("INSPETOR DE ROTA"), "INS-03")
        linha = QHBoxLayout()
        linha.setSpacing(18)

        rota = QVBoxLayout()
        rota.setSpacing(2)
        self.insp_titulo = QLabel(tr("Selecione uma rota na matriz para ver os detalhes."))
        self.insp_titulo.setFont(fonte_titulo(10.5, espaco=10))
        self.insp_trajeto = _rotulo("", "ajuda")
        for rotulo in (self.insp_titulo, self.insp_trajeto):  # cede espaço aos valores e ao botão
            rotulo.setMinimumWidth(0)
            rotulo.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        rota.addWidget(self.insp_titulo)
        rota.addWidget(self.insp_trajeto)
        linha.addLayout(rota, 1)

        self.insp_valores: dict[str, QLabel] = {}
        for chave, titulo in (("compra", tr("COMPRA /SCU")), ("venda", tr("VENDA /SCU")),
                              ("lucro", tr("LUCRO")), ("salto", tr("SALTO QUANTUM")), ("risco", tr("RISCO"))):
            bloco = QVBoxLayout()
            bloco.setSpacing(2)
            bloco.addWidget(_rotulo(titulo))
            valor = QLabel("—")
            valor.setFont(fonte_mono(10.5, negrito=True))
            bloco.addWidget(valor)
            self.insp_valores[chave] = valor
            linha.addLayout(bloco)
        self.insp_valores["salto"].setToolTip(tr(
            "Estimativa: drive quantum típico (≈ 0,2 Gm/s) mais ~10 s de preparo. "
            "O tempo real depende do drive da sua nave."))

        self.botao_log = BotaoChanfrado(tr("REGISTRAR NO LOG DO CAPITÃO"), "secundario", altura=38)
        self.botao_log.setEnabled(False)
        self.botao_log.setToolTip(tr("Abre o Log do Capitão com esta viagem pré-preenchida (ou dê dois cliques na rota)."))
        self.botao_log.clicked.connect(self._registrar_no_log)
        linha.addWidget(self.botao_log, 0, Qt.AlignVCenter)
        modulo.corpo.addLayout(linha)
        return modulo

    # ================================================================ dados
    def _ao_dados(self) -> None:
        """Preenche naves, sistemas e terminais quando os dados da UEX chegam."""
        self._carregando_form = True
        try:
            nave_atual = self.nave.currentData() or int(self.c.opcao("nave_id") or 0)
            self.nave.clear()
            self.nave.addItem(tr("— digitar SCU à mão —"), 0)
            for n in self.c.naves:
                self.nave.addItem(n.rotulo, n.id)
            self.nave.setCurrentIndex(max(0, self.nave.findData(nave_atual)))

            sistema_atual = self.sistema.currentData()
            if sistema_atual is None:
                sistema_atual = str(self.c.opcao("sistema"))
            self.sistema.clear()
            self.sistema.addItem(tr("Todos os sistemas"), "")
            for nome in self.c.sistemas():
                self.sistema.addItem(nome, nome)
            self.sistema.setCurrentIndex(max(0, self.sistema.findData(sistema_atual)))
            self._preencher_origens(int(self.c.opcao("origem_id") or 0))
        finally:
            self._carregando_form = False
        self._atualizar_porao()
        self._publicar_sistema()

    def _preencher_origens(self, manter_id: int | None = None) -> None:
        atual = manter_id if manter_id is not None else (self.origem.currentData() or 0)
        self.origem.clear()
        self.origem.addItem(tr("Qualquer terminal"), 0)
        for t in self.c.terminais_do_sistema(self.sistema.currentData() or ""):
            self.origem.addItem(t.rotulo, t.id)
            self.origem.setItemData(self.origem.count() - 1, t.descricao, Qt.ToolTipRole)
        self.origem.setCurrentIndex(max(0, self.origem.findData(atual)))

    def _ao_mudar_sistema(self) -> None:
        if not self._carregando_form:
            self._preencher_origens()
            self._publicar_sistema()

    def _publicar_sistema(self) -> None:
        """O cabeçalho do Hub mostra o sistema escolhido aqui (STANTON // PU LIVE)."""
        self.c.ctx.eventos.publicar("hub.telemetria", {"sistema": self.sistema.currentData() or ""})

    def _ao_nave_sugerida(self, id_nave: int) -> None:
        """Nave ativa escolhida na Frota: seleciona aqui também (o SCU vem junto)."""
        indice = self.nave.findData(id_nave)
        if indice >= 0:
            self.nave.setCurrentIndex(indice)
            self._ao_escolher_nave()  # garante o SCU mesmo se a nave já estava selecionada

    def _ao_escolher_nave(self) -> None:
        if self._carregando_form:
            return
        id_nave = self.nave.currentData()
        nave = next((n for n in self.c.naves if n.id == id_nave), None)
        if nave:
            self.scu.setValue(nave.scu)
        self._atualizar_porao()

    def _nave_atual(self):
        id_nave = self.nave.currentData()
        return next((n for n in self.c.naves if n.id == id_nave), None) if id_nave else None

    def _carga_maxima(self) -> None:
        nave = self._nave_atual()
        if nave:
            self.scu.setValue(nave.scu)

    def _atualizar_porao(self, *_args) -> None:
        """Tag do fabricante, botão MAX e barra segmentada de ocupação do porão."""
        nave = self._nave_atual()
        carga = self.scu.value()
        self.botao_max.setEnabled(nave is not None)
        if nave is None:  # SCU digitado à mão: não há porão para comparar
            self.tag_nave.setText(tr("MANUAL"))
            self.metrica_porao.setText(tr("{carga} SCU", carga=fmt.inteiro(carga)))
            self.barra_porao.definir(0.0)
            return
        classe = tr("MODULAR") if nave.variante else f"{fmt.inteiro(nave.scu)} SCU"
        self.tag_nave.setText(f"{fmt.sigla_fabricante(nave.fabricante)} // {classe}")
        fracao = carga / nave.scu if nave.scu else 0.0
        self.metrica_porao.setText(tr("{carga}/{total} · {pct}%", carga=fmt.inteiro(carga),
                                      total=fmt.inteiro(nave.scu), pct=round(fracao * 100)))
        self.barra_porao.definir(fracao)

    # ================================================================ busca
    def _parametros(self) -> ParametrosBusca:
        return ParametrosBusca(
            scu=self.scu.value(),
            capital=self.capital.value(),
            sistema=self.sistema.currentData() or "",
            id_origem=self.origem.currentData() or None,
            entre_sistemas=self.entre_sistemas.isChecked(),
            ignorar_jogadores=self.ignorar_jogadores.isChecked(),
        )

    def buscar(self) -> None:
        p = self._parametros()
        self.c.ctx.salvar_opcoes({
            "nave_id": self.nave.currentData() or 0, "scu": p.scu, "capital": p.capital,
            "sistema": p.sistema, "origem_id": p.id_origem or 0,
            "entre_sistemas": p.entre_sistemas, "ignorar_jogadores": p.ignorar_jogadores,
        })
        self.c.buscar(p)

    def _ao_rotas(self, rotas: list[Rota]) -> None:
        self.modelo.definir_rotas(rotas)
        self._aplicar_ordenacao_tabela()
        lucro_max = max((r.lucro for r in rotas), default=0)
        self.rotulo_total.setText(tr("{n} rotas · maior lucro {lucro} aUEC", n=len(rotas),
                                     lucro=fmt.inteiro(lucro_max)))
        self._atualizar_kpis(rotas)
        self._ajustar_colunas()
        self._ao_selecionar()

    def _ajustar_colunas(self) -> None:
        """Colunas numéricas com a largura do maior valor ou do título (o que for maior)."""
        fonte = QFont(FONTES["titulo"])  # a mesma do QSS do cabeçalho
        fonte.setPixelSize(11)
        fonte.setWeight(QFont.DemiBold)
        fm = QFontMetrics(fonte)
        modelo = self.tabela.model()
        for coluna in range(modelo.columnCount()):
            if self.tabela.horizontalHeader().sectionResizeMode(coluna) == QHeaderView.Stretch:
                continue
            titulo = str(modelo.headerData(coluna, Qt.Horizontal) or "")
            largura = max(fm.horizontalAdvance(titulo) + 30, self.tabela.sizeHintForColumn(coluna) + 6)
            self.tabela.setColumnWidth(coluna, largura)

    def _atualizar_kpis(self, rotas: list[Rota]) -> None:
        melhor = max(rotas, key=lambda r: r.lucro, default=None)
        eficiente = max((r for r in rotas if r.eficiencia is not None), key=lambda r: r.eficiencia, default=None)
        if melhor:
            self.kpi_lucro.definir(f"+{fmt.inteiro(melhor.lucro)} aUEC",
                                   f"{melhor.mercadoria} · {melhor.origem.rotulo} → {melhor.destino.rotulo}")
        else:
            self.kpi_lucro.definir("—")
        if eficiente:
            self.kpi_eficiencia.definir(f"{fmt.inteiro(eficiente.eficiencia)} aUEC/Gm",
                                        f"{eficiente.mercadoria} · {fmt.decimal(eficiente.distancia, 2)} Gm")
        else:
            self.kpi_eficiencia.definir("—")
        sistemas = {r.destino.sistema for r in rotas if r.destino.sistema}
        self.kpi_rotas.definir(fmt.inteiro(len(rotas)),
                               tr("{n} mercadorias · {s} sistema(s)", n=len({r.mercadoria for r in rotas}),
                                  s=len(sistemas)) if rotas else "")

    def _ao_buscar_texto(self, texto: str) -> None:
        self.proxy.definir_termo(texto)
        self._ao_selecionar()

    def _ao_mudar_ordenacao(self) -> None:
        self.c.reordenar(self.ordenacao.currentData())

    def _aplicar_ordenacao_tabela(self) -> None:
        coluna, ordem = ORDEM_TABELA.get(self.ordenacao.currentData(), ORDEM_TABELA["eficiencia"])
        self.tabela.sortByColumn(coluna, ordem)

    # ================================================================ estado
    def _ao_status(self, texto: str, papel: str) -> None:
        self.rotulo_status.setText(texto)
        self.rotulo_status.setProperty("papel", papel)
        repolir(self.rotulo_status)

    def _ao_ocupado(self, ocupado: bool) -> None:
        self.botao_buscar.setEnabled(not ocupado)
        self.botao_atualizar.setEnabled(not ocupado)
        self.botao_atualizar.girar(self.c.baixando)  # ícone gira só enquanto baixa os preços
        self.setCursor(Qt.BusyCursor if ocupado else Qt.ArrowCursor)

    def _rota_selecionada(self) -> Rota | None:
        indices = self.tabela.selectionModel().selectedRows()
        return indices[0].data(PAPEL_ROTA) if indices else None

    def _ao_selecionar(self, *_args) -> None:
        rota = self._rota_selecionada()
        self.botao_log.setEnabled(rota is not None)
        self._atualizar_inspetor(rota)

    def _atualizar_inspetor(self, rota: Rota | None) -> None:
        v = self.insp_valores
        if rota is None:
            self.insp_titulo.setText(tr("Selecione uma rota na matriz para ver os detalhes."))
            self.insp_titulo.setStyleSheet(f"color: {CORES['texto_suave']};")
            self.insp_trajeto.setText("")
            for rotulo in v.values():
                rotulo.setText("—")
                rotulo.setStyleSheet(f"color: {CORES['apagado']};")
            return
        self.insp_titulo.setText(f"{rota.mercadoria.upper()}  ·  {fmt.inteiro(rota.scu)} SCU")
        self.insp_titulo.setStyleSheet(f"color: {CORES['texto']};")
        self.insp_trajeto.setText(f"{rota.origem.rotulo}  →  {rota.destino.rotulo}")
        self.insp_trajeto.setToolTip(f"{rota.origem.descricao}\n→ {rota.destino.descricao}")
        v["lucro"].setText(f"+{fmt.inteiro(rota.lucro)}")
        v["compra"].setText(f"{fmt.decimal(rota.preco_compra, 2)}")
        v["venda"].setText(f"{fmt.decimal(rota.preco_venda, 2)}")
        segundos = tempo_salto(rota.distancia)
        v["salto"].setText(f"≈ {fmt.duracao(segundos)}" if segundos is not None else "—")
        v["risco"].setText(f"{tr(rota.nivel_risco).upper()} · {rota.risco}")
        v["risco"].setToolTip(tr("Nota de risco (0–100):") + "\n" + "\n".join(rota.motivos_risco))
        for chave, cor in (("compra", CORES["texto"]), ("venda", CORES["texto"]), ("lucro", CORES["ok"]),
                           ("salto", CORES["acento"]),
                           ("risco", fmt.CORES_RISCO.get(rota.nivel_risco, CORES["texto"]))):
            v[chave].setStyleSheet(f"color: {cor};")

    def _registrar_no_log(self) -> None:
        rota = self._rota_selecionada()
        if rota:
            self._publicar_log(rota)
