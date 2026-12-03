# Trecho responsável por fazer a conexão com a API do The Movei Database

import os
import requests

BASE_URL = "https://api.themoviedb.org/3"
TIMEOUT = 10


class tmdb_error(Exception):
    pass


class tmdb_offline_error(tmdb_error):
    pass


class tmdb_service:
    def __init__(self, token=None, language="pt-BR"):
        self.token = token or os.environ.get("TMDB_TOKEN")
        if not self.token:
            raise tmdb_error("Defina a variavel de ambiente TMDB_TOKEN.")
        self.language = language
        self.session = requests.Session()
        self.session.headers.update({"Authorization": f"Bearer {self.token}"})

    def makeRequest(self, path, params=None): # Faz as requisições
        params = dict(params or {})
        params.setdefault("language", self.language)
        try:
            response = self.session.get(f"{BASE_URL}{path}", params=params, timeout=TIMEOUT)
        except (requests.ConnectionError, requests.Timeout) as error:
            raise tmdb_offline_error("Sem conexao com o TMDB.") from error

        if response.status_code == 401:
            raise tmdb_error("Chave de API invalida.")
        if response.status_code == 404:
            raise tmdb_error("Item nao encontrado no TMDB.")
        response.raise_for_status()
        return response.json()
