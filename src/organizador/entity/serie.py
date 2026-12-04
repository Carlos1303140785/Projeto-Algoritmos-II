from datetime import datetime
from organizador.entity.midia import Midia
from organizador.entity.genero import Genero

class Serie(Midia):
    def __init__(
            self,
            nTemporadas: int,
            nEpisodios: int,
            idMidia: int,
            tituloOriginal: str,
            titulo: str,
            idTmdb: int,
            nota: float,
            dataLancamento: datetime,
            idiomaOriginal: str,
            sinopse: str,
            caminhoCapa: str,
            autor: str,
            genero: list[Genero] | None = None,
            provedorDisponivel: str | None = None) -> None:
        super().__init__(
            idMidia,
            tituloOriginal,
            titulo,
            idTmdb,
            nota,
            dataLancamento,
            idiomaOriginal,
            sinopse,
            caminhoCapa,
            autor,
            genero,
            provedorDisponivel
        )
        self._nTemporadas = nTemporadas
        self._nEpisodios = nEpisodios

    @property
    def nTemporadas(self) -> int:
        return self._nTemporadas

    @property
    def nEpisodios(self) -> int:
        return self._nEpisodios