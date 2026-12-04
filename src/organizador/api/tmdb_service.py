# Trecho responsável por fazer a conexão com a API do The Movei Database
import os

import requests

BASE_URL = "https://api.themoviedb.org/3"
TIMEOUT = 10  


class tmdb_error(Exception):


class tmdb_offline_error(tmdb_error):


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
            "data_lancamento": date or None,  
            "poster_path": item.get("poster_path"),
            "nota": item.get("vote_average") or None,  # 0 = sem votos
        }
