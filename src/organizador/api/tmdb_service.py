# Trecho responsável por fazer a conexão com a API do The Movei Database
import os

import requests

BASE_URL = "https://api.themoviedb.org/3"
IMAGE_URL = "https://image.tmdb.org/t/p/w500"
TIMEOUT = 10  


class tmdb_error(Exception):
    """Erro devolvido pela API (chave inválida, id inexistente...)."""


class tmdb_offline_error(tmdb_error):
    """Sem internet ou TMDB fora do ar."""


class tmdb_service:
    def __init__(self, token=None, language="pt-BR"):
        self.token = token or os.environ.get("TMDB_TOKEN")
        if not self.token:
            raise tmdb_error("Defina a variável de ambiente TMDB_TOKEN.")
        self.language = language
        self.session = requests.Session()
        self.session.headers.update({"Authorization": f"Bearer {self.token}"})

    def makeRequest(self, path, params=None):
        params = dict(params or {})
        params.setdefault("language", self.language)
        try:
            response = self.session.get(
                f"{BASE_URL}{path}", params=params, timeout=TIMEOUT
            )
        except (requests.ConnectionError, requests.Timeout) as error:
            raise tmdb_offline_error("Sem conexão com o TMDB.") from error

        if response.status_code == 401:
            raise tmdb_error("Chave de API inválida.")
        if response.status_code == 404:
            raise tmdb_error("Item não encontrado no TMDB.")
        if response.status_code == 429:
            raise tmdb_error("Muitas requisições. Tente novamente em instantes.")
        if not response.ok:
            raise tmdb_error(f"Erro HTTP {response.status_code} do TMDB.")
        return response.json()

    def searchMovies(self, query, page=1):
        data = self.makeRequest("/search/movie", {"query": query, "page": page})
        return [self.normalizeSearchItem(item, 1) for item in data["results"]]

    def searchSeries(self, query, page=1):
        data = self.makeRequest("/search/tv", {"query": query, "page": page})
        return [self.normalizeSearchItem(item, 2) for item in data["results"]]

    @staticmethod
    def normalizeSearchItem(item, kind):
        if kind == 1:
            title, date = item.get("title"), item.get("release_date")
        else:
            title, date = item.get("name"), item.get("first_air_date")
        return {
            "id_tmdb": item["id"],
            "tipo": kind,
            "titulo": title,
            "data_lancamento": date or None,  # "" vira None (NULL no banco)
            "poster_path": item.get("poster_path"),
            "nota": item.get("vote_average") or None,  # 0 = sem votos
        }

    @staticmethod
    def cleanText(value):
        return (value or "").strip() or None

    @staticmethod
    def parseGenres(data):
        return [{"id": g["id"], "nome": g["name"]} for g in data.get("genres", [])]

    def getOverview(self, path, data):
        # Sem sinopse em português, tenta a versão em inglês.
        overview = self.cleanText(data.get("overview"))
        if overview is None:
            english = self.makeRequest(path, {"language": "en-US"})
            overview = self.cleanText(english.get("overview"))
        return overview

    def getMovieDetails(self, tmdb_id):
        path = f"/movie/{tmdb_id}"
        data = self.makeRequest(path)
        return {
            "id_tmdb": data["id"],
            "tipo": 1,
            "titulo": data["title"],
            "titulo_original": self.cleanText(data.get("original_title")),
            "sinopse": self.getOverview(path, data),
            "poster_path": data.get("poster_path"),
            "nota": data.get("vote_average") or None,
            "idioma_original": self.cleanText(data.get("original_language")),
            "data_lancamento": self.cleanText(data.get("release_date")),
            "duracao": data.get("runtime") or None,  # o banco rejeita 0
            "generos": self.parseGenres(data),
        }

    def getSeriesDetails(self, tmdb_id):
        path = f"/tv/{tmdb_id}"
        data = self.makeRequest(path)
        return {
            "id_tmdb": data["id"],
            "tipo": 2,
            "titulo": data["name"],
            "titulo_original": self.cleanText(data.get("original_name")),
            "sinopse": self.getOverview(path, data),
            "poster_path": data.get("poster_path"),
            "nota": data.get("vote_average") or None,
            "idioma_original": self.cleanText(data.get("original_language")),
            "data_lancamento": self.cleanText(data.get("first_air_date")),
            "n_episodios": data.get("number_of_episodes"),
            "n_temporadas": data.get("number_of_seasons"),
            "generos": self.parseGenres(data),
        }

    def getGenres(self):
        # Une os gêneros de filmes e séries, o dicionário evita ids repetidos.
        genres = {}
        for kind in ("movie", "tv"):
            for genre in self.parseGenres(self.makeRequest(f"/genre/{kind}/list")):
                genres[genre["id"]] = genre["nome"]
        return [{"id": key, "nome": name} for key, name in genres.items()]

    def downloadPoster(self, poster_path, folder, filename):
        # Baixa a capa e devolve o caminho local, none caso o não tenha capa
        if not poster_path:
            return None
        os.makedirs(folder, exist_ok=True)
        extension = os.path.splitext(poster_path)[1] or ".jpg"
        destination = os.path.join(folder, filename + extension)
        if os.path.exists(destination):
            return destination

        temp_path = destination + ".part"
        try:
            response = self.session.get(
                f"{IMAGE_URL}{poster_path}", stream=True, timeout=TIMEOUT
            )
            if not response.ok:
                raise tmdb_error(f"Erro HTTP {response.status_code} ao baixar a capa.")
            with open(temp_path, "wb") as file:
                for chunk in response.iter_content(chunk_size=8192):
                    file.write(chunk)
            os.replace(temp_path, destination)
        except (requests.ConnectionError, requests.Timeout) as error:
            raise tmdb_offline_error("Sem conexão ao baixar a capa.") from error
        finally:
            if os.path.exists(temp_path):
                os.remove(temp_path)  # descarta download incompleto
        return destination
