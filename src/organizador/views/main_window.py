#Importações
import os
import json
import tempfile
import urllib.request
import urllib.parse
from PySide6.QtCore import Qt, Signal, QTimer, QStringListModel, QModelIndex
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QGridLayout,
    QFrame, QLabel, QPushButton, QLineEdit, QScrollArea,
    QStackedWidget, QComboBox, QSpinBox, QFileDialog, QMessageBox,
    QSizePolicy, QCompleter
)

#Caminho do cache local para persistir sinopse e gêneros vindos do TMDB
EXTRA_METADATA_PATH = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "data", "tmdb_extras.json")
)


#Estilização
DARK_THEME_QSS = """
QMainWindow, QWidget#CentralWidget, QWidget#qt_scrollarea_viewport {
    background-color: #141414;
    color: #e5e5e5;
    font-family: 'Segoe UI', Arial, sans-serif;
    font-size: 15px;
}

/* Evita fundo nos textos e define cor clara como padrão */
QLabel {
    background-color: transparent;
    color: #e5e5e5;
}

/* Área de rolagem transparente */
QScrollArea {
    background-color: #141414;
    border: none;
}

/* Sidebar com cor mais clara */
QFrame#Sidebar {
    background-color: #191919;
    border-right: 1px solid #262626;
}

/* Botões do Sidebar */
QPushButton.SidebarBtn {
    background-color: transparent;
    color: #b3b3b3;
    border: none;
    border-radius: 6px;
    padding: 10px 14px;
    text-align: left;
    font-size: 15px;
    font-weight: 500;
}

/* Efeito nos botões do Sidebar */
QPushButton.SidebarBtn:hover {
    background-color: #262626;
    color: #ffffff;
}

/* Botão ativo do Sidebar */
QPushButton.SidebarBtn:checked {
    background-color: #333333;
    color: #ffffff;
    font-weight: bold;
}

/* Barra Superior */
QFrame#TopBar {
    background-color: #141414;
    border-bottom: 1px solid #262626;
}

/* Barra de busca */
QLineEdit#SearchInput {
    background-color: #0d0d0d;
    color: #ffffff;
    border: 1px solid #2b2b2b;
    border-radius: 6px;
    padding: 8px 14px;
    font-size: 15px;
}

/* Barra de busca ativada */
QLineEdit#SearchInput:focus {
    border: 1px solid #808080;
    background-color: #121212;
}

/* Botões de ação */
QPushButton.IconBtn {
    background-color: transparent;
    color: #e5e5e5;
    border: none;
    border-radius: 6px;
    padding: 6px 10px;
    font-size: 16px;
}

/* Efeito nos botões */
QPushButton.IconBtn:hover {
    background-color: #262626;
    color: #ffffff;
}

/* Botões principais */
QPushButton.PrimaryBtn {
    background-color: #2b2b2b;
    color: #ffffff;
    border: 1px solid #3d3d3d;
    border-radius: 6px;
    padding: 9px 18px;
    font-size: 15px;
    font-weight: bold;
}

/* Destaca botões principais */
QPushButton.PrimaryBtn:hover {
    background-color: #3a3a3a;
    border-color: #737373;
}

/* Card das mídias */
QFrame#MediaCard {
    background-color: #1c1c1c;
    border: 1px solid transparent;
    border-radius: 6px;
}

/* Destaca card ao passar o mouse */
QFrame#MediaCard:hover {
    background-color: #242424;
    border: 1px solid #808080;
}

/* Rodapé dos cards */
QFrame#CardFooter {
    background-color: #1c1c1c;
    border-top: 1px solid #2b2b2b;
}

/* Campos da janela de adicionar mídia */
QLineEdit.FormInput, QComboBox.FormInput, QSpinBox.FormInput {
    background-color: #0d0d0d;
    color: #e5e5e5;
    border: 1px solid #2b2b2b;
    border-radius: 4px;
    padding: 10px;
    font-size: 15px;
}

/* Destaca campo selecionado */
QLineEdit.FormInput:focus, QComboBox.FormInput:focus, QSpinBox.FormInput:focus {
    border: 1px solid #808080;
}

/* Tag de gênero em balão compacto arredondado */
QLabel.GenreTag {
    background-color: #262626;
    color: #d4d4d4;
    border: 1px solid #383838;
    border-radius: 12px;
    padding: 4px 12px;
    font-size: 12px;
}

/* Balões de dica (Tooltips) */
QToolTip {
    background-color: #262626;
    color: #ffffff;
    border: 1px solid #3d3d3d;
    border-radius: 4px;
    padding: 5px 8px;
    font-size: 12px;
}

/* Textos das caixas de mensagem em preto */
QMessageBox QLabel {
    color: #000000;
}
"""


#Avaliação em estrelas
class StarRatingWidget(QWidget):
    #Aviso quando altera ou adiciona nota
    ratingChanged = Signal(float)

    #Inicializa as estrelas e define se podem ser clicadas
    def __init__(self, interactive: bool = False, parent=None):
        super().__init__(parent)
        self.interactive = interactive
        self._rating_10 = 0.0
        self.buttons = []

        #Organiza o layout das estrelas
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(7)

        #Cria cada estrela
        for i in range(1, 6):
            btn = QPushButton("☆")
            btn.setFixedSize(32, 32)
            btn.setStyleSheet("""
                QPushButton {
                    background: transparent;
                    border: none;
                    color: #e5e5e5;
                    font-size: 24px;
                }
            """)

            #Permite clicar na estrela se for interativo
            if interactive:
                btn.setCursor(Qt.PointingHandCursor)
                btn.clicked.connect(lambda checked=False, star=i: self._on_star_click(star))
            layout.addWidget(btn)
            self.buttons.append(btn)

    #Altera e avisa a mudança de nota
    def _on_star_click(self, star_index: int):
        self.set_rating(star_index * 2.0)
        self.ratingChanged.emit(self._rating_10)

    #Atualiza o visual das estrelas
    def set_rating(self, nota_0_a_10: float | None):
        self._rating_10 = float(nota_0_a_10 or 0.0)
        filled_stars = round(self._rating_10 / 2.0)
        for idx, btn in enumerate(self.buttons, start=1):
            btn.setText("★" if idx <= filled_stars else "☆")

    #Lê e devolve a nota atual
    def get_rating(self) -> float:
        return self._rating_10


#Cards das mídias
class MediaCardWidget(QFrame):
    detailsClicked = Signal(dict)
    playClicked = Signal(dict)

    #Inicialização dos cards e definição do layout
    def __init__(self, media_data: dict, parent=None):
        super().__init__(parent)
        self.media_data = media_data
        self.setObjectName("MediaCard")
        self.setFixedSize(175, 255)
        self.setToolTip(self.media_data.get("titulo", "Sem Título"))
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        #Imagem da capa
        self.cover_label = QLabel()
        self.cover_label.setAlignment(Qt.AlignCenter)
        self.cover_label.setWordWrap(True)
        self.cover_label.setStyleSheet("padding: 8px; color: #b3b3b3; font-weight: bold;")
        self._load_cover()
        layout.addWidget(self.cover_label, stretch=1)

        #Rodapé do card
        footer = QFrame()
        footer.setObjectName("CardFooter")
        footer.setFixedHeight(40)
        footer_layout = QHBoxLayout(footer)
        footer_layout.setContentsMargins(10, 0, 10, 0)
        footer_layout.addStretch()

        #Botão de mais opções
        btn_more = QPushButton("•••")
        btn_more.setProperty("class", "IconBtn")
        btn_more.setCursor(Qt.PointingHandCursor)
        btn_more.setToolTip("Ver detalhes")
        btn_more.clicked.connect(lambda: self.detailsClicked.emit(self.media_data))

        #Botão de play
        btn_play = QPushButton("▶")
        btn_play.setProperty("class", "IconBtn")
        btn_play.setCursor(Qt.PointingHandCursor)
        btn_play.setToolTip("Reproduzir")
        btn_play.clicked.connect(lambda: self.playClicked.emit(self.media_data))

        #Ajusta o rodapé
        footer_layout.addWidget(btn_more)
        footer_layout.addWidget(btn_play)
        layout.addWidget(footer)

    #Carrega a imagem da capa ou exibe o título
    def _load_cover(self):
        caminho = self.media_data.get("caminho_capa")
        if caminho and os.path.exists(caminho):
            pix = QPixmap(caminho).scaled(
                173, 213, Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation
            )
            self.cover_label.setPixmap(pix)
        else:
            self.cover_label.setText(self.media_data.get("titulo", "Sem Título"))


#Janela principal do programa
class MainWindow(QMainWindow):
    #Sinais de aviso para o controlador
    searchRequested = Signal(str)
    filterChanged = Signal(str)
    sortToggled = Signal()
    addMediaSubmitted = Signal(dict)
    deleteMediaRequested = Signal(int)
    playMediaRequested = Signal(dict)
    tmdbSearchRequested = Signal(str, int)

    #Configura a janela principal e carrega as telas
    def __init__(self):
        super().__init__()
        self.setWindowTitle("MediaShelf")
        self.resize(1024, 700)
        self.setStyleSheet(DARK_THEME_QSS)

        self.current_media: dict | None = None
        self.selected_cover_path: str = ""
        self._tmdb_sugestoes: list[dict] = []
        self._selected_tmdb_sinopse: str = ""
        self._selected_tmdb_generos: list[str] = []

        #Gerenciador de troca entre telas
        self.stack = QStackedWidget()
        self.setCentralWidget(self.stack)

        #Cria e registra as 3 telas
        self.page_menu = self._build_menu_page()
        self.page_detail = self._build_detail_page()
        self.page_add = self._build_add_page()

        self.stack.addWidget(self.page_menu)
        self.stack.addWidget(self.page_detail)
        self.stack.addWidget(self.page_add)

    #Tela 1: Menu principal (Sidebar + Pesquisa + Grid de cards)
    def _build_menu_page(self) -> QWidget:
        page = QWidget()
        page.setObjectName("CentralWidget")
        root_layout = QHBoxLayout(page)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        #Sidebar esquerda
        sidebar = QFrame()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(210)
        side_layout = QVBoxLayout(sidebar)
        side_layout.setContentsMargins(16, 20, 16, 20)
        side_layout.setSpacing(12)

        #Nome do programa
        lbl_brand = QLabel('Media<span style="color: #007bff;">Shelf</span>')
        lbl_brand.setStyleSheet("font-size: 22px; font-weight: bold; color: #ffffff; margin-bottom: 12px;")
        side_layout.addWidget(lbl_brand)

        #Botões de filtro do Sidebar
        self.nav_buttons = []
        filtros = [
            ("Todas as Mídias", "todos"),
            ("Filmes", "filmes"),
            ("Séries", "series"),
        ]
        for texto, chave in filtros:
            btn = QPushButton(texto)
            btn.setProperty("class", "SidebarBtn")
            btn.setCheckable(True)
            btn.setCursor(Qt.PointingHandCursor)
            btn.clicked.connect(lambda checked=False, k=chave, b=btn: self._on_sidebar_click(k, b))
            side_layout.addWidget(btn)
            self.nav_buttons.append(btn)

        self.nav_buttons[0].setChecked(True)
        side_layout.addStretch()

        #Botão de adicionar mídia
        btn_new = QPushButton("+ Adicionar Mídia")
        btn_new.setProperty("class", "PrimaryBtn")
        btn_new.setCursor(Qt.PointingHandCursor)
        btn_new.clicked.connect(self.open_add_page)
        side_layout.addWidget(btn_new)

        root_layout.addWidget(sidebar)

        #Área direita (Barra superior + Grid)
        right_container = QWidget()
        right_layout = QVBoxLayout(right_container)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(0)

        #Barra superior
        topbar = QFrame()
        topbar.setObjectName("TopBar")
        topbar.setFixedHeight(72)
        top_layout = QHBoxLayout(topbar)
        top_layout.setContentsMargins(24, 12, 24, 12)

        #Campo de busca
        self.search_input = QLineEdit()
        self.search_input.setObjectName("SearchInput")
        self.search_input.setPlaceholderText("Pesquisar filme ou série...")
        self.search_input.textChanged.connect(self.searchRequested.emit)
        top_layout.addWidget(self.search_input, stretch=1)

        #Botão de ordenar
        btn_sort = QPushButton("⇅")
        btn_sort.setProperty("class", "IconBtn")
        btn_sort.setToolTip("Ordenar A-Z / Z-A")
        btn_sort.setCursor(Qt.PointingHandCursor)
        btn_sort.clicked.connect(self.sortToggled.emit)
        top_layout.addWidget(btn_sort)

        right_layout.addWidget(topbar)

        #Área de rolagem com o grid de mídias
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setStyleSheet("background-color: #141414;")

        self.grid_host = QWidget()
        self.grid_host.setStyleSheet("background-color: #141414;")
        self.grid_layout = QGridLayout(self.grid_host)
        self.grid_layout.setContentsMargins(28, 24, 28, 24)
        self.grid_layout.setSpacing(22)
        self.grid_layout.setAlignment(Qt.AlignTop | Qt.AlignLeft)

        scroll.setWidget(self.grid_host)
        right_layout.addWidget(scroll)

        root_layout.addWidget(right_container, stretch=1)
        return page

    #Tela 2: Detalhes do filme ou série
    def _build_detail_page(self) -> QWidget:
        page = QWidget()
        page.setObjectName("CentralWidget")
        main_layout = QHBoxLayout(page)
        main_layout.setContentsMargins(32, 24, 32, 24)
        main_layout.setSpacing(32)

        #Coluna esquerda (Voltar + Título + Capa com ações)
        left_col = QVBoxLayout()
        left_col.setSpacing(14)

        top_header = QHBoxLayout()
        btn_back = QPushButton("← Voltar")
        btn_back.setProperty("class", "IconBtn")
        btn_back.setCursor(Qt.PointingHandCursor)
        btn_back.clicked.connect(lambda: self.stack.setCurrentIndex(0))
        top_header.addWidget(btn_back)

        self.lbl_detail_title = QLabel("Nome")
        self.lbl_detail_title.setStyleSheet("font-size: 24px; font-weight: bold; color: #ffffff;")
        top_header.addWidget(self.lbl_detail_title, stretch=1)
        left_col.addLayout(top_header)

        #Caixa da capa e barra de ações
        cover_box = QFrame()
        cover_box.setObjectName("MediaCard")
        cover_box.setFixedSize(310, 470)
        cover_box_layout = QVBoxLayout(cover_box)
        cover_box_layout.setContentsMargins(0, 0, 0, 0)
        cover_box_layout.setSpacing(0)

        self.lbl_detail_cover = QLabel("CAPA")
        self.lbl_detail_cover.setAlignment(Qt.AlignCenter)
        self.lbl_detail_cover.setStyleSheet("font-size: 22px; color: #b3b3b3;")
        cover_box_layout.addWidget(self.lbl_detail_cover, stretch=1)

        #Barra inferior com botões de excluir e play
        action_bar = QFrame()
        action_bar.setObjectName("CardFooter")
        action_bar.setFixedHeight(64)
        act_layout = QHBoxLayout(action_bar)
        act_layout.setContentsMargins(20, 0, 20, 0)

        #Botão de remover mídia
        btn_delete = QPushButton("✕")
        btn_delete.setProperty("class", "IconBtn")
        btn_delete.setStyleSheet("font-size: 22px; color: #ffffff;")
        btn_delete.setToolTip("Remover mídia")
        btn_delete.setCursor(Qt.PointingHandCursor)
        btn_delete.clicked.connect(self._on_delete_current)

        #Botão de play
        btn_play = QPushButton("▶")
        btn_play.setProperty("class", "IconBtn")
        btn_play.setStyleSheet("font-size: 24px;")
        btn_play.setToolTip("Reproduzir mídia")
        btn_play.setCursor(Qt.PointingHandCursor)
        btn_play.clicked.connect(lambda: self.playMediaRequested.emit(self.current_media or {}))

        act_layout.addWidget(btn_delete)
        act_layout.addStretch()
        act_layout.addWidget(btn_play)

        cover_box_layout.addWidget(action_bar)
        left_col.addWidget(cover_box)
        left_col.addStretch()

        main_layout.addLayout(left_col)

        #Linha divisória vertical
        v_line = QFrame()
        v_line.setFrameShape(QFrame.VLine)
        v_line.setStyleSheet("color: #2b2b2b;")
        main_layout.addWidget(v_line)

        #Coluna direita (Informações da mídia — Título primeiro)
        right_col = QVBoxLayout()
        right_col.setAlignment(Qt.AlignTop | Qt.AlignHCenter)
        right_col.setSpacing(12)
        right_col.setContentsMargins(20, 12, 20, 12)

        #Título original (primeiro item)
        lbl_orig_title_hdr = QLabel("Título")
        lbl_orig_title_hdr.setAlignment(Qt.AlignCenter)
        lbl_orig_title_hdr.setStyleSheet("font-size: 18px; font-weight: bold; color: #ffffff;")
        right_col.addWidget(lbl_orig_title_hdr)

        self.lbl_orig_title = QLabel("-")
        self.lbl_orig_title.setAlignment(Qt.AlignCenter)
        self.lbl_orig_title.setWordWrap(True)
        self.lbl_orig_title.setStyleSheet("font-size: 15px; color: #b3b3b3;")
        right_col.addWidget(self.lbl_orig_title)

        #Duração ou temporadas
        self.lbl_metric_header = QLabel("Duração")
        self.lbl_metric_header.setAlignment(Qt.AlignCenter)
        self.lbl_metric_header.setStyleSheet("font-size: 18px; font-weight: bold; color: #ffffff; margin-top: 6px;")
        right_col.addWidget(self.lbl_metric_header)

        self.lbl_metric_value = QLabel("2h 30m")
        self.lbl_metric_value.setAlignment(Qt.AlignCenter)
        self.lbl_metric_value.setStyleSheet("font-size: 15px; color: #b3b3b3;")
        right_col.addWidget(self.lbl_metric_value)

        #Avaliação em estrelas
        self.detail_stars = StarRatingWidget(interactive=False)
        right_col.addWidget(self.detail_stars, alignment=Qt.AlignCenter)

        #Idioma
        lbl_lang_hdr = QLabel("Idioma")
        lbl_lang_hdr.setAlignment(Qt.AlignCenter)
        lbl_lang_hdr.setStyleSheet("font-size: 18px; font-weight: bold; color: #ffffff; margin-top: 6px;")
        right_col.addWidget(lbl_lang_hdr)

        self.lbl_orig_lang = QLabel("-")
        self.lbl_orig_lang.setAlignment(Qt.AlignCenter)
        self.lbl_orig_lang.setStyleSheet("font-size: 14px; color: #b3b3b3;")
        right_col.addWidget(self.lbl_orig_lang)

        #Gêneros em balões compactos centralizados
        lbl_genre_hdr = QLabel("Gêneros")
        lbl_genre_hdr.setAlignment(Qt.AlignCenter)
        lbl_genre_hdr.setStyleSheet("font-size: 18px; font-weight: bold; color: #ffffff; margin-top: 6px;")
        right_col.addWidget(lbl_genre_hdr)

        self.genres_container = QVBoxLayout()
        self.genres_container.setSpacing(8)
        self.genres_container.setAlignment(Qt.AlignCenter)
        right_col.addLayout(self.genres_container)

        #Sinopse (sem rolagem, exibida por completo)
        lbl_synopsis_hdr = QLabel("Sinopse")
        lbl_synopsis_hdr.setAlignment(Qt.AlignCenter)
        lbl_synopsis_hdr.setStyleSheet("font-size: 18px; font-weight: bold; color: #ffffff; margin-top: 6px;")
        right_col.addWidget(lbl_synopsis_hdr)

        self.lbl_detail_synopsis = QLabel("Nenhuma sinopse cadastrada para esta mídia.")
        self.lbl_detail_synopsis.setAlignment(Qt.AlignTop | Qt.AlignHCenter)
        self.lbl_detail_synopsis.setWordWrap(True)
        self.lbl_detail_synopsis.setMaximumWidth(620)
        self.lbl_detail_synopsis.setStyleSheet("font-size: 14px; color: #b3b3b3; padding: 0 16px;")
        right_col.addWidget(self.lbl_detail_synopsis, alignment=Qt.AlignHCenter)

        right_col.addStretch()
        main_layout.addLayout(right_col, stretch=1)
        return page

    #Tela 3: Cadastro de novo filme ou série
    def _build_add_page(self) -> QWidget:
        page = QWidget()
        page.setObjectName("CentralWidget")
        root = QVBoxLayout(page)
        root.setContentsMargins(32, 20, 32, 24)
        root.setSpacing(18)

        #Cabeçalho
        header = QHBoxLayout()
        btn_back = QPushButton("← Cancelar")
        btn_back.setProperty("class", "IconBtn")
        btn_back.setCursor(Qt.PointingHandCursor)
        btn_back.clicked.connect(lambda: self.stack.setCurrentIndex(0))
        header.addWidget(btn_back)

        lbl_title = QLabel("Adicionar Mídia")
        lbl_title.setAlignment(Qt.AlignCenter)
        lbl_title.setStyleSheet("font-size: 22px; font-weight: bold; color: #ffffff;")
        header.addWidget(lbl_title, stretch=1)
        root.addLayout(header)

        #Linha divisória horizontal
        h_line = QFrame()
        h_line.setFrameShape(QFrame.HLine)
        h_line.setStyleSheet("color: #2b2b2b;")
        root.addWidget(h_line)

        #Corpo principal (Capa à esquerda + Formulário à direita)
        body = QHBoxLayout()
        body.setSpacing(36)

        #Área de escolha da capa
        cover_box = QFrame()
        cover_box.setObjectName("MediaCard")
        cover_box.setFixedSize(290, 440)
        c_layout = QVBoxLayout(cover_box)
        c_layout.setContentsMargins(0, 0, 0, 0)

        self.lbl_add_cover = QLabel("CAPA")
        self.lbl_add_cover.setAlignment(Qt.AlignCenter)
        self.lbl_add_cover.setStyleSheet("font-size: 18px; color: #b3b3b3;")
        c_layout.addWidget(self.lbl_add_cover, stretch=1)

        btn_pick_cover = QPushButton("Selecionar Imagem de Capa")
        btn_pick_cover.setProperty("class", "PrimaryBtn")
        btn_pick_cover.setCursor(Qt.PointingHandCursor)
        btn_pick_cover.clicked.connect(self._choose_cover_file)
        c_layout.addWidget(btn_pick_cover)

        body.addWidget(cover_box)

        #Formulário à direita
        form_col = QVBoxLayout()
        form_col.setSpacing(16)

        #Seletor de tipo (1 = Filme, 2 = Série)
        self.input_tipo = QComboBox()
        self.input_tipo.setProperty("class", "FormInput")
        self.input_tipo.addItem("Filme", 1)
        self.input_tipo.addItem("Série", 2)
        self.input_tipo.currentIndexChanged.connect(self._toggle_add_fields)
        form_col.addWidget(self.input_tipo)

        #Campo nome com sugestões automáticas e botão de busca no TMDB
        name_row = QHBoxLayout()
        self.input_nome = QLineEdit()
        self.input_nome.setProperty("class", "FormInput")
        self.input_nome.setPlaceholderText("NOME DO FILME OU SÉRIE")
        name_row.addWidget(self.input_nome, stretch=1)

        #Configuração da lista suspensa de sugestões (QCompleter)
        self._completer_model = QStringListModel()
        self._completer = QCompleter(self._completer_model, self)
        self._completer.setCaseSensitivity(Qt.CaseInsensitive)
        self._completer.setFilterMode(Qt.MatchContains)
        self._completer.popup().setStyleSheet("""
            QListView {
                background-color: #1c1c1c;
                color: #e5e5e5;
                border: 1px solid #3d3d3d;
                font-size: 14px;
                padding: 4px;
            }
            QListView::item:selected {
                background-color: #333333;
                color: #ffffff;
            }
        """)
        self.input_nome.setCompleter(self._completer)

        #Timer de debounce para buscar sugestões enquanto o usuário digita
        self._tmdb_search_timer = QTimer(self)
        self._tmdb_search_timer.setSingleShot(True)
        self._tmdb_search_timer.setInterval(450)
        self._tmdb_search_timer.timeout.connect(self._buscar_sugestoes_tmdb_direto)

        self.input_nome.textEdited.connect(self._tmdb_search_timer.start)
        self._completer.activated[QModelIndex].connect(self._selecionar_sugestao_tmdb)

        btn_tmdb = QPushButton("Buscar")
        btn_tmdb.setProperty("class", "PrimaryBtn")
        btn_tmdb.setCursor(Qt.PointingHandCursor)
        btn_tmdb.clicked.connect(self._on_tmdb_search_click)
        name_row.addWidget(btn_tmdb)
        form_col.addLayout(name_row)

        #Campo de título original (logo após o nome)
        self.input_titulo_orig = QLineEdit()
        self.input_titulo_orig.setProperty("class", "FormInput")
        self.input_titulo_orig.setPlaceholderText("TÍTULO ORIGINAL (Opcional)")
        form_col.addWidget(self.input_titulo_orig)

        #Campo de avaliação por estrelas
        stars_box = QFrame()
        stars_box.setStyleSheet("background-color: #0d0d0d; border: 1px solid #2b2b2b; border-radius: 4px; padding: 6px;")
        s_layout = QHBoxLayout(stars_box)
        self.add_stars = StarRatingWidget(interactive=True)
        s_layout.addWidget(self.add_stars, alignment=Qt.AlignCenter)
        form_col.addWidget(stars_box)

        #Campo de duração (minutos) ou temporadas
        self.input_duracao_ou_temp = QSpinBox()
        self.input_duracao_ou_temp.setProperty("class", "FormInput")
        self.input_duracao_ou_temp.setRange(1, 9999)
        self.input_duracao_ou_temp.setPrefix("DURAÇÃO (min): ")
        form_col.addWidget(self.input_duracao_ou_temp)

        #Campo de episódios (aparece apenas para séries)
        self.input_episodios = QSpinBox()
        self.input_episodios.setProperty("class", "FormInput")
        self.input_episodios.setRange(0, 9999)
        self.input_episodios.setPrefix("EPISÓDIOS: ")
        self.input_episodios.setVisible(False)
        form_col.addWidget(self.input_episodios)

        #Campo de idioma
        self.input_idioma = QLineEdit()
        self.input_idioma.setProperty("class", "FormInput")
        self.input_idioma.setPlaceholderText("IDIOMA (ex: en, pt-BR)")
        form_col.addWidget(self.input_idioma)

        form_col.addStretch()

        #Botão de salvar
        btn_save = QPushButton("SALVAR")
        btn_save.setProperty("class", "PrimaryBtn")
        btn_save.setCursor(Qt.PointingHandCursor)
        btn_save.clicked.connect(self._submit_add_form)
        form_col.addWidget(btn_save)

        body.addLayout(form_col, stretch=1)
        root.addLayout(body)
        return page

    #Atualiza os cards exibidos no grid principal
    def render_media_grid(self, items: list[dict]):
        while self.grid_layout.count():
            child = self.grid_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()

        cols = 5
        for idx, item in enumerate(items):
            card = MediaCardWidget(item)
            card.detailsClicked.connect(self.open_detail_page)
            card.playClicked.connect(self.playMediaRequested.emit)
            row, col = divmod(idx, cols)
            self.grid_layout.addWidget(card, row, col)

    #Abre a tela de detalhes preenchida com a mídia escolhida
    def open_detail_page(self, media: dict):
        self.current_media = media
        titulo_atual = media.get("titulo", "Sem Título")

        #Recupera sinopse e gêneros do cache local se o backend não os retornou
        extras = self._ler_extras_locais(titulo_atual)
        sinopse = (media.get("sinopse") or extras.get("sinopse") or "").strip()
        generos = media.get("generos") or extras.get("generos") or []

        self.lbl_detail_title.setText(titulo_atual)
        self.lbl_orig_title.setText(media.get("titulo_original") or titulo_atual or "-")
        self.lbl_orig_lang.setText(media.get("idioma") or "-")
        self.detail_stars.set_rating(media.get("nota"))
        self.lbl_detail_synopsis.setText(
            sinopse or "Nenhuma sinopse cadastrada para esta mídia."
        )

        #Exibe temporadas/episódios para série ou duração para filme
        if media.get("tipo") == 2:
            self.lbl_metric_header.setText("Temporada/Episódio")
            temps = media.get("n_temporadas") or 0
            eps = media.get("n_episodios") or 0
            self.lbl_metric_value.setText(f"{temps} Temp. / {eps} Ep.")
        else:
            self.lbl_metric_header.setText("Duração")
            mins = media.get("duracao") or 0
            horas, resto = divmod(mins, 60)
            self.lbl_metric_value.setText(f"{horas}h {resto:02d}m" if mins else "Não informada")

        #Carrega a capa na tela de detalhes
        caminho = media.get("caminho_capa")
        if caminho and os.path.exists(caminho):
            pix = QPixmap(caminho).scaled(
                308, 404, Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation
            )
            self.lbl_detail_cover.setPixmap(pix)
        else:
            self.lbl_detail_cover.setText("CAPA")

        #Limpa e recria as tags de gênero em linhas compactas
        while self.genres_container.count():
            row_item = self.genres_container.takeAt(0)
            if row_item.layout():
                while row_item.layout().count():
                    w_item = row_item.layout().takeAt(0)
                    if w_item.widget():
                        w_item.widget().deleteLater()

        for start in range(0, len(generos), 3):
            row_layout = QHBoxLayout()
            row_layout.setSpacing(8)
            row_layout.setAlignment(Qt.AlignCenter)
            for g in generos[start:start + 3]:
                tag = QLabel(g)
                tag.setProperty("class", "GenreTag")
                tag.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
                tag.setAlignment(Qt.AlignCenter)
                row_layout.addWidget(tag)
            self.genres_container.addLayout(row_layout)

        self.stack.setCurrentIndex(1)

    #Limpa os campos e abre a tela de adicionar mídia
    def open_add_page(self):
        self.selected_cover_path = ""
        self._tmdb_sugestoes = []
        self._selected_tmdb_sinopse = ""
        self._selected_tmdb_generos = []
        self._completer_model.setStringList([])
        self.lbl_add_cover.setText("CAPA")
        self.input_nome.clear()
        self.input_titulo_orig.clear()
        self.input_idioma.clear()
        self.add_stars.set_rating(0)
        self.stack.setCurrentIndex(2)

    #Preenche o formulário automaticamente com os dados vindos do TMDB
    def fill_add_form_from_tmdb(self, data: dict):
        self.input_nome.setText(data.get("titulo", ""))
        self.input_titulo_orig.setText(data.get("titulo_original", ""))
        self.input_idioma.setText(data.get("idioma", ""))
        self.add_stars.set_rating(data.get("nota", 0.0))
        if "sinopse" in data:
            self._selected_tmdb_sinopse = (data.get("sinopse") or "").strip()
        if "generos" in data and data.get("generos"):
            self._selected_tmdb_generos = list(data["generos"])
        if data.get("tipo") == 2:
            self.input_duracao_ou_temp.setValue(data.get("n_temporadas") or 1)
            self.input_episodios.setValue(data.get("n_episodios") or 0)
        else:
            self.input_duracao_ou_temp.setValue(data.get("duracao") or 90)

        #Mostra a capa baixada do TMDB; sem capa, limpa a anterior
        caminho = data.get("caminho_capa")
        if caminho and os.path.exists(caminho):
            self.selected_cover_path = caminho
            pix = QPixmap(caminho).scaled(288, 390, Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
            self.lbl_add_cover.setPixmap(pix)
        else:
            self.selected_cover_path = ""
            self.lbl_add_cover.setText("CAPA")

    #Exibe mensagens de aviso ou erro na tela
    def show_status_message(self, status_code: int, message: str):
        if status_code == 200:
            QMessageBox.information(self, "Sucesso (200)", message)
        else:
            QMessageBox.warning(self, f"Erro ({status_code})", message)

    #Marca o botão clicado no Sidebar e filtra o grid
    def _on_sidebar_click(self, filter_key: str, clicked_btn: QPushButton):
        for btn in self.nav_buttons:
            btn.setChecked(btn is clicked_btn)
        self.stack.setCurrentIndex(0)
        self.filterChanged.emit(filter_key)

    #Alterna os campos do formulário entre Filme e Série
    def _toggle_add_fields(self):
        is_serie = self.input_tipo.currentData() == 2
        self.input_episodios.setVisible(is_serie)
        if is_serie:
            self.input_duracao_ou_temp.setPrefix("TEMPORADAS: ")
        else:
            self.input_duracao_ou_temp.setPrefix("DURAÇÃO (min): ")
        self._tmdb_sugestoes = []
        self._selected_tmdb_sinopse = ""
        self._selected_tmdb_generos = []
        self._completer_model.setStringList([])

    #Abre o explorador para escolher a imagem da capa
    def _choose_cover_file(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Escolher Capa", "", "Imagens (*.png *.jpg *.jpeg *.webp)"
        )
        if file_path:
            self.selected_cover_path = file_path
            pix = QPixmap(file_path).scaled(288, 390, Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
            self.lbl_add_cover.setPixmap(pix)

    #Busca lista de sugestões no TMDB enquanto o usuário digita
    def _buscar_sugestoes_tmdb_direto(self):
        texto = self.input_nome.text().strip()
        token = os.environ.get("TMDB_TOKEN", "").strip()
        if len(texto) < 3 or not token:
            return

        is_serie = self.input_tipo.currentData() == 2
        endpoint = "tv" if is_serie else "movie"
        query = urllib.parse.quote(texto)
        url = f"https://api.themoviedb.org/3/search/{endpoint}?query={query}&language=pt-BR&page=1"
        req = urllib.request.Request(
            url,
            headers={"Authorization": f"Bearer {token}", "Accept": "application/json"}
        )

        try:
            with urllib.request.urlopen(req, timeout=4) as resp:
                dados = json.loads(resp.read().decode("utf-8"))
                self._tmdb_sugestoes = dados.get("results", [])[:8]
                rotulos = []
                for item in self._tmdb_sugestoes:
                    nome = item.get("title") or item.get("name") or ""
                    ano = (item.get("release_date") or item.get("first_air_date") or "")[:4]
                    rotulos.append(f"{nome} ({ano})" if ano else nome)
                self._completer_model.setStringList(rotulos)
                if rotulos:
                    self._completer.complete()
        except Exception:
            pass

    #Consulta detalhes do item no TMDB no idioma especificado
    def _consultar_detalhes_tmdb_id(self, endpoint: str, media_id: int, token: str, lang: str) -> dict:
        detail_url = f"https://api.themoviedb.org/3/{endpoint}/{media_id}?language={lang}"
        req = urllib.request.Request(
            detail_url,
            headers={"Authorization": f"Bearer {token}", "Accept": "application/json"}
        )
        try:
            with urllib.request.urlopen(req, timeout=4) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except Exception:
            return {}

    #Preenche os campos e busca detalhes completos quando uma sugestão é clicada
    def _selecionar_sugestao_tmdb(self, index: QModelIndex):
        indice = index.row()
        if 0 <= indice < len(self._tmdb_sugestoes):
            item = self._tmdb_sugestoes[indice]
            tipo = self.input_tipo.currentData()
            media_id = item.get("id")
            token = os.environ.get("TMDB_TOKEN", "").strip()

            detalhes = item
            sinopse = (item.get("overview") or "").strip()
            if media_id and token:
                endpoint = "tv" if tipo == 2 else "movie"
                dados_pt = self._consultar_detalhes_tmdb_id(endpoint, media_id, token, "pt-BR")
                if dados_pt:
                    detalhes = dados_pt
                    sinopse = (dados_pt.get("overview") or sinopse).strip()

                #Se não houver sinopse em pt-BR, tenta buscar em inglês (en-US)
                if not sinopse:
                    dados_en = self._consultar_detalhes_tmdb_id(endpoint, media_id, token, "en-US")
                    sinopse = (dados_en.get("overview") or "").strip()

            titulo = detalhes.get("title") or detalhes.get("name") or ""
            titulo_orig = detalhes.get("original_title") or detalhes.get("original_name") or titulo
            generos = [g["name"] for g in detalhes.get("genres", []) if g.get("name")]

            #Baixa temporariamente a imagem da capa se existir poster_path
            caminho_capa = ""
            poster_path = detalhes.get("poster_path")
            if poster_path:
                try:
                    img_url = f"https://image.tmdb.org/t/p/w500{poster_path}"
                    tmp_path = os.path.join(tempfile.gettempdir(), f"tmdb_{media_id or 'cover'}.jpg")
                    urllib.request.urlretrieve(img_url, tmp_path)
                    caminho_capa = tmp_path
                except Exception:
                    caminho_capa = ""

            payload_tmdb = {
                "tipo": tipo,
                "titulo": titulo,
                "titulo_original": titulo_orig,
                "idioma": detalhes.get("original_language", ""),
                "nota": float(detalhes.get("vote_average") or 0.0),
                "caminho_capa": caminho_capa,
                "duracao": detalhes.get("runtime") or 90,
                "n_temporadas": detalhes.get("number_of_seasons") or 1,
                "n_episodios": detalhes.get("number_of_episodes") or 0,
                "sinopse": sinopse,
                "generos": generos,
            }
            self.fill_add_form_from_tmdb(payload_tmdb)

    #Salva sinopse e gêneros no cache local para exibição na tela de detalhes
    def _salvar_extras_locais(self, titulo: str, sinopse: str, generos: list[str]):
        if not titulo or (not sinopse and not generos):
            return
        try:
            os.makedirs(os.path.dirname(EXTRA_METADATA_PATH), exist_ok=True)
            dados = {}
            if os.path.exists(EXTRA_METADATA_PATH):
                with open(EXTRA_METADATA_PATH, "r", encoding="utf-8") as f:
                    dados = json.load(f)
            dados[titulo.strip().lower()] = {
                "sinopse": sinopse,
                "generos": generos,
            }
            with open(EXTRA_METADATA_PATH, "w", encoding="utf-8") as f:
                json.dump(dados, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    #Lê sinopse e gêneros salvos no cache local pelo título da mídia
    def _ler_extras_locais(self, titulo: str) -> dict:
        if not titulo or not os.path.exists(EXTRA_METADATA_PATH):
            return {}
        try:
            with open(EXTRA_METADATA_PATH, "r", encoding="utf-8") as f:
                dados = json.load(f)
            return dados.get(titulo.strip().lower(), {})
        except Exception:
            return {}

    #Valida o nome e dispara a busca no TMDB
    def _on_tmdb_search_click(self):
        titulo = self.input_nome.text().strip()
        if not titulo:
            self.show_status_message(404, "Digite o nome do filme ou série antes de buscar.")
            return
        self.tmdbSearchRequested.emit(titulo, self.input_tipo.currentData())

    #Valida os dados e envia o formulário para salvar
    def _submit_add_form(self):
        titulo = self.input_nome.text().strip()
        if not titulo:
            self.show_status_message(404, "O campo Nome é obrigatório.")
            return

        tipo = self.input_tipo.currentData()
        generos_finais = self._selected_tmdb_generos or ["Geral"]
        self._salvar_extras_locais(titulo, self._selected_tmdb_sinopse, generos_finais)

        payload = {
            "tipo": tipo,
            "titulo": titulo,
            "titulo_original": self.input_titulo_orig.text().strip() or titulo,
            "idioma": self.input_idioma.text().strip() or "Não informado",
            "nota": self.add_stars.get_rating(),
            "caminho_capa": self.selected_cover_path,
            "duracao": self.input_duracao_ou_temp.value() if tipo == 1 else None,
            "n_temporadas": self.input_duracao_ou_temp.value() if tipo == 2 else None,
            "n_episodios": self.input_episodios.value() if tipo == 2 else None,
            "sinopse": self._selected_tmdb_sinopse,
            "generos": generos_finais,
        }
        self.addMediaSubmitted.emit(payload)
        self.stack.setCurrentIndex(0)

    #Envia o aviso para remover a mídia atual
    def _on_delete_current(self):
        if self.current_media and "id_midia" in self.current_media:
            self.deleteMediaRequested.emit(self.current_media["id_midia"])
            self.stack.setCurrentIndex(0)
