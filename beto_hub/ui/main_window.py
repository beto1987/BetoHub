"""Janela principal: cabeçalho, uma aba por módulo e barra de status."""

from __future__ import annotations

from typing import TYPE_CHECKING

from PySide6.QtCore import QSize, QUrl, Qt
from PySide6.QtGui import QAction, QDesktopServices, QGuiApplication, QIcon, QKeySequence
from PySide6.QtWidgets import (
    QFrame, QHBoxLayout, QLabel, QMainWindow, QMessageBox, QTabWidget, QVBoxLayout, QWidget,
)

from beto_hub.core import i18n
from beto_hub.core.i18n import tr
from .. import NOME_APP, __version__
from ..core import paths
from ..core.logging_setup import obter_logger
from ..core.plugin_loader import ERRO, OK
from .theme import fonte_titulo
from .widgets import PainelEmConstrucao, PainelErroPlugin
from .widgets.rsi import AbasChanfradas, BotaoChanfrado, EmblemaRSI, FundoTatico, IndicadorPulso

if TYPE_CHECKING:
    from ..app import HubApp

log = obter_logger("janela")


class JanelaPrincipal(QMainWindow):
    def __init__(self, hub: "HubApp"):
        super().__init__()
        self.hub = hub
        self.setWindowTitle(NOME_APP)
        self.setMinimumSize(900, 560)

        central = FundoTatico()  # void + grade tática de 32 px + scanlines
        layout = QVBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self._criar_cabecalho())

        self.abas = QTabWidget()
        self.abas.setObjectName("AbasPrincipais")
        self.abas.setTabBar(AbasChanfradas())
        self.abas.setDocumentMode(False)
        conteudo = QVBoxLayout()
        conteudo.setContentsMargins(12, 8, 12, 8)
        conteudo.addWidget(self.abas)
        layout.addLayout(conteudo, 1)
        self.setCentralWidget(central)

        self._criar_menus()
        self._criar_status()
        self._montar_abas()
        self._restaurar_geometria()

    # ------------------------------------------------------------ montagem
    def _criar_cabecalho(self) -> QFrame:
        """Faixa da marca: emblema, título e versão; telemetria e comandos à direita."""
        cab = QFrame()
        cab.setObjectName("Cabecalho")
        cab.setFixedHeight(62)
        linha = QHBoxLayout(cab)
        linha.setContentsMargins(16, 8, 14, 8)
        linha.setSpacing(12)

        linha.addWidget(self._criar_logotipo())
        titulo = QLabel("STAR CITIZEN <span style='color:#4A5B6E'>//</span> "
                        "<span style='color:#4CC9F0'>STARHUB</span>")
        titulo.setObjectName("CabecalhoTitulo")
        titulo.setFont(fonte_titulo(14.5, espaco=20))
        linha.addWidget(titulo)
        versao = QLabel(f"SYS.VER {__version__}")
        versao.setObjectName("CabecalhoVersao")
        linha.addWidget(versao, 0, Qt.AlignVCenter)
        linha.addStretch(1)

        self.pilula = QLabel()
        self.pilula.setObjectName("PilulaTelemetria")
        self.pilula.hide()  # aparece quando algum módulo informa preços/terminais
        linha.addWidget(self.pilula, 0, Qt.AlignVCenter)

        self.botao_overlay = BotaoChanfrado(tr("OVERLAY IN-GAME"))
        self.botao_overlay.setCheckable(True)
        self.botao_overlay.setToolTip(tr("Mostrar/esconder o overlay"))
        self.botao_overlay.clicked.connect(self.hub.alternar_overlay)
        botao_config = BotaoChanfrado(tr("CONFIGURAÇÕES"))
        botao_config.clicked.connect(self.hub.abrir_configuracoes)
        linha.addWidget(self.botao_overlay)
        linha.addWidget(botao_config)
        return cab

    @staticmethod
    def _criar_logotipo() -> QWidget:
        """O radar do ícone do app; o emblema hexagonal só se o ícone faltar."""
        arquivo = paths.pasta_tema() / "icone.ico"
        if not arquivo.exists():
            return EmblemaRSI(38)
        logo = QLabel()
        logo.setFixedSize(40, 40)
        logo.setPixmap(QIcon(str(arquivo)).pixmap(QSize(40, 40)))  # escolhe o tamanho certo do .ico (e o DPI)
        return logo

    def _criar_telemetria_menu(self) -> None:
        """Lado direito da barra de sistema: status da API UEX e universo."""
        caixa = QWidget(self.menuBar())  # com pai: o PySide não apaga ao sair do método
        linha = QHBoxLayout(caixa)
        linha.setContentsMargins(0, 0, 8, 0)
        linha.setSpacing(4)
        self.pulso_api = IndicadorPulso("alerta")
        self.rotulo_api = QLabel(tr("UEX CORP API: {estado}", estado=tr("CONECTANDO")))
        self.rotulo_api.setObjectName("TelemetriaApi")
        separador = QLabel("│")
        separador.setStyleSheet("color: #1E2E42;")
        self.rotulo_universo = QLabel("STANTON // PU LIVE")
        self.rotulo_universo.setObjectName("TelemetriaUniverso")
        linha.addWidget(self.pulso_api)
        linha.addWidget(self.rotulo_api)
        linha.addWidget(separador)
        linha.addWidget(self.rotulo_universo)
        self.menuBar().setCornerWidget(caixa, Qt.TopRightCorner)

    def _criar_menus(self) -> None:
        barra = self.menuBar()

        arquivo = barra.addMenu(tr("&Arquivo"))
        self._acao(arquivo, tr("Configurações…"), self.hub.abrir_configuracoes, QKeySequence("Ctrl+,"))
        arquivo.addSeparator()
        self._acao(arquivo, tr("Abrir arquivo de configuração"), lambda: self._abrir(paths.arquivo_config()))
        self._acao(arquivo, tr("Abrir pasta de dados"), lambda: self._abrir(paths.pasta_dados()))
        self._acao(arquivo, tr("Abrir pasta de logs"), lambda: self._abrir(paths.pasta_logs()))
        arquivo.addSeparator()
        self._acao(arquivo, tr("Sair"), self.hub.sair, QKeySequence("Ctrl+Q"))

        exibir = barra.addMenu(tr("&Exibir"))
        self._acao(exibir, tr("Mostrar/esconder overlay"), self.hub.alternar_overlay)
        self.acao_clique = self._acao(exibir, tr("Overlay: clique atravessa"), self.hub.alternar_clique_atravessa)
        self.acao_clique.setCheckable(True)

        ajuda = barra.addMenu(tr("A&juda"))
        self._acao(ajuda, tr("Sobre"), self._sobre)
        self._criar_telemetria_menu()

    def _acao(self, menu, texto, funcao, atalho: QKeySequence | None = None) -> QAction:
        acao = QAction(texto, self)
        if atalho:
            acao.setShortcut(atalho)  # atalho LOCAL (só com a janela em foco)
        acao.triggered.connect(lambda *_: funcao())
        menu.addAction(acao)
        return acao

    def _criar_status(self) -> None:
        status = self.statusBar()
        status.setSizeGripEnabled(False)
        dica = QLabel(tr("Clique no título de uma coluna para ordenar (de novo para inverter)."))
        status.addWidget(dica, 1)
        self.rotulo_atalho = QLabel()
        self.pulso_overlay = IndicadorPulso("apagado")
        self.rotulo_overlay = QLabel()
        status.addPermanentWidget(self.rotulo_atalho)
        status.addPermanentWidget(self.pulso_overlay)
        status.addPermanentWidget(self.rotulo_overlay)

    def selecionar_aba(self, id_modulo: str) -> None:
        if id_modulo in self._indice_por_id:
            self.abas.setCurrentIndex(self._indice_por_id[id_modulo])

    def _montar_abas(self) -> None:
        self._indice_por_id: dict[str, int] = {}
        carregados = [p for p in self.hub.plugins if p.estado in (OK, ERRO)]
        if not carregados:
            self.abas.addTab(PainelEmConstrucao(
                tr("Nenhum módulo"), tr("Nenhum módulo ativo foi encontrado na pasta plugins."),
            ), "HUB")
            return
        for plugin in carregados:
            indice = self.abas.addTab(self._criar_conteudo(plugin), tr(plugin.nome).upper())
            self._indice_por_id[plugin.id] = indice

    def _criar_conteudo(self, plugin) -> QWidget:
        if plugin.estado == OK:
            try:
                return plugin.instancia.criar_aba(self.abas)
            except Exception as erro:
                log.exception("Erro ao criar a aba do módulo %s", plugin.id)
                import traceback
                return PainelErroPlugin(tr(plugin.nome), f"{type(erro).__name__}: {erro}",
                                        traceback.format_exc(), str(paths.pasta_logs()))
        return PainelErroPlugin(tr(plugin.nome), plugin.erro, plugin.detalhe, str(paths.pasta_logs()))

    # ------------------------------------------------------------ estado
    def atualizar_status(self, overlay_visivel: bool, clique_atravessa: bool,
                         atalho_overlay: str | None, atalho_clique: str | None) -> None:
        self.botao_overlay.setChecked(overlay_visivel)
        self.acao_clique.setChecked(clique_atravessa)
        estado = tr("visível") if overlay_visivel else tr("oculto")
        etiqueta = " · ".join(t for t in ((atalho_overlay or "").upper(), estado.upper()) if t)
        self.botao_overlay.definir_etiqueta(etiqueta, "ok" if overlay_visivel else "texto_suave")
        if clique_atravessa:
            estado += " · " + tr("clique atravessa")
        self.rotulo_overlay.setText(tr("Overlay: {estado}", estado=estado).upper())
        self.pulso_overlay.definir_cor("ok" if overlay_visivel else "apagado")
        self.rotulo_atalho.setText(tr(
            "OVERLAY: {overlay} • CLIQUE: {clique}",
            overlay=(atalho_overlay or tr("desativado")).upper(), clique=(atalho_clique or tr("desativado")).upper()))

    def atualizar_telemetria(self, dados: dict) -> None:
        """Recebe o evento hub.telemetria: estado da API UEX, contagens e sistema."""
        estado = str(dados.get("estado", ""))
        textos = {"online": (tr("ONLINE"), "ok"), "sincronizando": (tr("SINCRONIZANDO"), "acento"),
                  "offline": (tr("OFFLINE"), "perigo")}
        texto, cor = textos.get(estado, (tr("CONECTANDO"), "alerta"))
        self.rotulo_api.setText(tr("UEX CORP API: {estado}", estado=texto))
        self.pulso_api.definir_cor(cor)
        sistema = str(dados.get("sistema") or "")
        self.rotulo_universo.setText(f"{(sistema or tr('TODOS OS SISTEMAS')).upper()} // PU LIVE")
        precos, terminais = dados.get("precos"), dados.get("terminais")
        if precos and terminais:
            self.pilula.setText(tr("{precos} PREÇOS • {terminais} TERMINAIS",
                                   precos=i18n.numero(precos), terminais=i18n.numero(terminais)))
            self.pilula.show()

    def mensagem(self, texto: str, ms: int = 5000) -> None:
        self.statusBar().showMessage(texto, ms)

    # ------------------------------------------------------------ utilidades
    @staticmethod
    def _abrir(caminho) -> None:
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(caminho)))

    def _sobre(self) -> None:
        QMessageBox.about(
            self, tr("Sobre o {app}", app=NOME_APP),
            f"<b>{NOME_APP}</b> v{__version__}<br><br>"
            + tr("App de apoio ao Star Citizen.") + "<br>"
            + tr("Só lê a tela, o Game.log e APIs da comunidade (UEX Corp, Star Citizen Wiki). "
                 "Não modifica arquivos do jogo nem injeta código.") + "<br><br>"
            + tr("Star Citizen é marca da Cloud Imperium Games. Projeto de fã, sem vínculo oficial."),
        )

    # ------------------------------------------------------------ geometria
    def _restaurar_geometria(self) -> None:
        c = self.hub.config
        self.resize(int(c.obter("janela.largura", 1200)), int(c.obter("janela.altura", 760)))
        x, y = int(c.obter("janela.x", -1)), int(c.obter("janela.y", -1))
        tela = QGuiApplication.primaryScreen().availableGeometry()
        visivel = any(t.availableGeometry().contains(x + 50, y + 50) for t in QGuiApplication.screens())
        if x < 0 or y < 0 or not visivel:
            self.move(tela.center() - self.rect().center())
        else:
            self.move(x, y)
        self._iniciar_maximizada = bool(c.obter("janela.maximizada", False))

    def mostrar(self) -> None:
        self.showMaximized() if self._iniciar_maximizada else self.show()

    def salvar_geometria(self) -> None:
        g = self.normalGeometry() if self.isMaximized() else self.geometry()
        self.hub.config.atualizar({
            "janela.x": g.x(), "janela.y": g.y(),
            "janela.largura": g.width(), "janela.altura": g.height(),
            "janela.maximizada": self.isMaximized(),
        }, silencioso=True)

    def closeEvent(self, evento):  # noqa: N802
        self.salvar_geometria()
        if self.hub.config.obter("geral.fechar_para_bandeja", False) and self.hub.bandeja_disponivel():
            evento.ignore()
            self.hide()
            self.hub.notificar(NOME_APP, tr("O Hub continua rodando na bandeja."))
            return
        evento.ignore()  # o HubApp encerra tudo na ordem certa
        self.hub.sair()
