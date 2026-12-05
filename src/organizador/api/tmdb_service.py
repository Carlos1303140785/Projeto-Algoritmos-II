"""Conexão com a API do TMDB: busca, detalhes, gêneros e capas."""
import os

import requests

BASE_URL = "https://api.themoviedb.org/3"
TIMEOUT = 10  # segundos; sem timeout o programa trava se a rede cair


class tmdb_error(Exception):
    """Erro devolvido pela API (chave inválida, id inexistente...)."""


class tmdb_offline_error(tmdb_error):
    """Sem internet ou TMDB fora do ar."""


class tmdb_service:
    def __init__(self, token=None, language="pt-BR"):
        # O token vem da variável de ambiente TMDB_TOKEN, nunca do código.
        self.token = token or os.environ.get("TMDB_TOKEN")
        if not self.token:
            raise tmdb_error("Defina a variável de ambiente TMDB_TOKEN.")
        self.language = language
        self.session = requests.Session()
        self.session.headers.update({"Authorization": f"Bearer {self.token}"})

    def makeRequest(self, path, params=None):
        # Toda chamada à API passa por aqui: timeout e erros ficam num lugar só.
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
        # Filme usa title/release_date; série usa name/first_air_date.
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
        # Texto vazio vira None para entrar como NULL no banco.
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
