# Presenter (MVP): liga a janela ao banco e à API do TMDB, sem importar Qt.
import shutil
import sqlite3
import uuid
from pathlib import Path

from organizador.api.tmdb_service import tmdb_error
from organizador.data.database import normalizeText

FILTERS = {"todos": None, "filmes": 1, "series": 2}
NOT_INFORMED = "Não informado"  # idioma que a janela envia quando o campo fica vazio


class main_presenter:
    def __init__(self, view, db, service, covers_folder):
        self.view = view
        self.db = db
        self.service = service  # None quando não há TMDB_TOKEN
        self.covers_folder = Path(covers_folder)
        self.kind = None
        self.search = ""
        self.descending = False
        self.pending = None  # dados do último "Buscar no TMDB", ainda não salvos
        self.connectSignals()

    def connectSignals(self):
        self.view.searchRequested.connect(self.onSearchChanged)
        self.view.filterChanged.connect(self.onFilterChanged)
        self.view.sortToggled.connect(self.onSortToggled)
        self.view.tmdbSearchRequested.connect(self.onTmdbSearch)
        self.view.addMediaSubmitted.connect(self.onAddSubmitted)
        self.view.deleteMediaRequested.connect(self.onDeleteRequested)
        self.view.playMediaRequested.connect(self.onPlayRequested)

    # ---------- Biblioteca (grid) ----------
    def refresh(self):
        items = self.db.getMediaList(self.kind, self.search, self.descending)
        self.view.render_media_grid(items)

    def onSearchChanged(self, text):
        self.search = text
        self.refresh()

    def onFilterChanged(self, key):
        self.kind = FILTERS.get(key)
        self.refresh()

    def onSortToggled(self):
        self.descending = not self.descending
        self.refresh()

    # ---------- Busca no TMDB ----------
    def onTmdbSearch(self, title, kind):
        # A janela só mostra um resultado: usa o primeiro (melhor correspondência).
        self.pending = None
        if self.service is None:
            self.view.show_status_message(
                401, "Defina a variável de ambiente TMDB_TOKEN para buscar no TMDB.")
            return
        try:
            search = self.service.searchMovies if kind == 1 else self.service.searchSeries
            details = self.service.getMovieDetails if kind == 1 else self.service.getSeriesDetails
            results = search(title)
            if not results:
                self.view.show_status_message(404, f"Nada encontrado no TMDB para '{title}'.")
                return
            data = details(results[0]["id_tmdb"])
        except tmdb_error as error:
            self.view.show_status_message(503, f"Não foi possível consultar o TMDB: {error}")
            return
        self.pending = data
        self.view.fill_add_form_from_tmdb(self.toFormData(data))

    @staticmethod
    def toFormData(data):
        # A janela lê "idioma" e não aceita None nos textos.
        form = dict(data)
        form["idioma"] = data.get("idioma_original") or ""
        form["titulo_original"] = data.get("titulo_original") or ""
        form["nota"] = data.get("nota") or 0.0
        return form

    # ---------- Adicionar ----------
    def onAddSubmitted(self, payload):
        media = self.buildMedia(payload)
        if media.get("id_tmdb") and self.db.mediaExists(media["id_tmdb"], media["tipo"]):
            self.view.show_status_message(409, f"'{media['titulo']}' já está na biblioteca.")
            return

        note = ""
        try:
            media["caminho_capa"] = self.saveCover(payload, media)
        except (tmdb_error, OSError):
            media["caminho_capa"] = None
            note = " (a capa não pôde ser salva)"

        try:
            self.db.insertMedia(media)
        except sqlite3.IntegrityError as error:
            self.removeOwnCover(media["caminho_capa"])
            self.view.show_status_message(400, f"Dados inválidos: {error}")
            return
        self.pending = None
        self.view.show_status_message(200, f"'{media['titulo']}' adicionada à biblioteca.{note}")
        self.refresh()

    def buildMedia(self, payload):
        # Se o formulário veio de uma busca no TMDB, mantém id, sinopse, data e gêneros.
        pending = self.pending
        if (pending and pending["tipo"] == payload["tipo"]
                and normalizeText(pending["titulo"]) == normalizeText(payload["titulo"])):
            media = dict(pending)
        else:  # cadastro manual: a janela não tem campo de gênero, então fica vazio
            media = {"id_tmdb": None, "tipo": payload["tipo"], "generos": []}

        media.update(
            titulo=payload["titulo"],
            titulo_original=payload.get("titulo_original"),
            nota=payload.get("nota") or None,  # 0 estrelas = sem nota
            duracao=payload.get("duracao"),
            n_temporadas=payload.get("n_temporadas"),
            n_episodios=payload.get("n_episodios"),
        )
        language = payload.get("idioma")
        if language and language != NOT_INFORMED:
            media["idioma_original"] = language
        else:
            media.setdefault("idioma_original", None)
        return media

    def saveCover(self, payload, media):
        # Capa escolhida pelo usuário é copiada para a pasta da biblioteca.
        chosen = payload.get("caminho_capa")
        if chosen:
            self.covers_folder.mkdir(parents=True, exist_ok=True)
            name = f"manual_{uuid.uuid4().hex[:8]}{Path(chosen).suffix.lower()}"
            destination = self.covers_folder / name
            shutil.copy2(chosen, destination)
            return str(destination)
        if media.get("poster_path") and media.get("id_tmdb"):
            return self.service.downloadPoster(
                media["poster_path"], str(self.covers_folder),
                f"{media['tipo']}_{media['id_tmdb']}")
        return None

    # ---------- Remover e reproduzir ----------
    def onDeleteRequested(self, media_id):
        media = self.db.getMediaById(media_id)
        if media is None:
            return
        self.db.deleteMedia(media_id)
        self.removeOwnCover(media.get("caminho_capa"))
        self.refresh()

    def removeOwnCover(self, path):
        # Só apaga capas que estão na pasta da biblioteca, nunca arquivos do usuário.
        if not path:
            return
        try:
            file = Path(path).resolve()
            if file.parent == self.covers_folder.resolve() and file.is_file():
                file.unlink()
        except OSError:
            pass

    def onPlayRequested(self, media):
        self.view.show_status_message(
            501, "Reprodução ainda não implementada: a mídia não tem arquivo de vídeo vinculado.")
