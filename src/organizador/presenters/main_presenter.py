# Presenter (MVP): liga a janela ao banco e à API do TMDB, sem importar Qt.
import shutil
import sqlite3
import uuid
from pathlib import Path

from organizador.api.tmdb_service import tmdb_error
from organizador.data.database import normalizeText
from organizador.managers.media_selector import media_selector

FILTERS = {"todos": None, "filmes": 1, "series": 2}
ADD_OPTION = "＋ Vincular novos arquivos…"  # última opção do seletor de reprodução
NOT_INFORMED = "Não informado"  # idioma que a janela envia quando o campo fica vazio


class main_presenter:
    def __init__(self, view, db, service, covers_folder, selector=None):
        self.view = view
        self.db = db
        self.selector = selector or media_selector(db)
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
        self.view.chooseMediaRequested.connect(self.onChooseRequested)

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
        try:
            data["caminho_capa"] = self.downloadCover(data)
        except (tmdb_error, OSError):
            data["caminho_capa"] = None  # tenta de novo ao salvar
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
        except (tmdb_error, OSError) as error:
            media["caminho_capa"] = None
            note = f" (capa não salva: {error})"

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
        # Usa a capa baixada na busca; uma capa escolhida pelo usuário é copiada
        # para a pasta da biblioteca e substitui a do TMDB.
        chosen = payload.get("caminho_capa")
        downloaded = media.get("caminho_capa")
        if chosen and not self.isOwnCover(chosen):
            self.removeOwnCover(downloaded)
            return self.copyCover(chosen)
        return chosen or downloaded or self.downloadCover(media)

    def downloadCover(self, media):
        if not (media.get("poster_path") and media.get("id_tmdb")):
            return None
        return self.service.downloadPoster(
            media["poster_path"], str(self.covers_folder),
            f"{media['tipo']}_{media['id_tmdb']}")

    def copyCover(self, path):
        self.covers_folder.mkdir(parents=True, exist_ok=True)
        name = f"manual_{uuid.uuid4().hex[:8]}{Path(path).suffix.lower()}"
        destination = self.covers_folder / name
        shutil.copy2(path, destination)
        return str(destination)

    def isOwnCover(self, path):
        return Path(path).resolve().parent == self.covers_folder.resolve()

    # ---------- Remover e reproduzir ----------
    def onDeleteRequested(self, media_id):
        media = self.db.getMediaById(media_id)
        if media is None:
            return
        self.db.deleteMedia(media_id)
        self.removeOwnCover(media.get("caminho_capa"))
        self.refresh()

    def removeOwnCover(self, path):
        # Só apaga capas da pasta da biblioteca que nenhuma mídia usa mais.
        if not path or self.db.isCoverUsed(path):
            return
        try:
            file = Path(path)
            if self.isOwnCover(file) and file.is_file():
                file.unlink()
        except OSError:
            pass

    def onPlayRequested(self, media):
        # ▶ retoma o último arquivo reproduzido, sem perguntar nada de novo.
        # Sem histórico (primeira vez), cai no fluxo de escolha.
        media_id = media.get("id_midia")
        if media_id is None:
            return
        last = self.selector.getLastPlayed(media_id)
        if last:
            self.playFile(media_id, last)
        else:
            self.chooseAndPlay(media)

    def onChooseRequested(self, media):
        # Botão "Episódios": sempre abre o seletor (também usado para trocar de episódio).
        if media.get("id_midia") is not None:
            self.chooseAndPlay(media)

    def chooseAndPlay(self, media):
        # Sem vídeo vinculado: pede os arquivos. Filme com um só arquivo toca direto;
        # série (ou vários arquivos) abre o seletor, que também permite vincular mais.
        media_id = media["id_midia"]
        files = self.selector.listPlayable(media_id)
        if not files:
            files = self.linkNewFiles(media_id)
        while files:
            if len(files) == 1 and media.get("tipo") == 1:
                chosen = files[0]
            else:
                labels = [f["rotulo"] for f in files] + [ADD_OPTION]
                index = self.view.ask_choose_file(labels, self.selector.suggestIndex(media_id, files))
                if index is None:
                    return
                if index == len(files):
                    files = self.linkNewFiles(media_id)
                    continue
                chosen = files[index]
            self.playFile(media_id, chosen)
            return

    def playFile(self, media_id, file):
        if self.view.play_file(file["caminho"]):
            self.selector.markPlayed(media_id, file["id_arquivo"])
        else:
            self.view.show_status_message(500, "Não foi possível abrir o arquivo no player padrão.")

    def linkNewFiles(self, media_id):
        errors = []
        for path in self.view.ask_video_files():
            file, reason = self.selector.linkFile(media_id, path)
            if file is None:
                errors.append(f"{Path(path).name}: {reason}")
        if errors:
            self.view.show_status_message(400, "\n".join(errors))
        return self.selector.listPlayable(media_id)
