from datetime import datetime
from organizador.entity.genero import Genero

class Midia():
    def __init__(
            self,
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
            provedorDisponivel: str | None = None 
            ) -> None:
        
        self._idMidia = idMidia
        self._tituloOriginal = tituloOriginal
        self._titulo = titulo
        self._idTmdb = idTmdb
        self._nota = nota
        self._dataLancamento = dataLancamento
        self._idiomaOriginal = idiomaOriginal
        self._sinopse = sinopse
        self._caminhoCapa = caminhoCapa
        self._autor = autor
        self._provedorDisponivel = provedorDisponivel
        self._genero = list(Genero) if genero is not None else []

    @property
    def idMidia(self) -> int:
        return self._idMidia

    @property
    def tituloOriginal(self) -> str:
        return self._tituloOriginal

    @property
    def titulo(self) -> str:
        return self._titulo

    @property
    def idTmdb(self) -> int:
        return self._idTmdb

    @property
    def nota(self) -> float:
        return self._nota

    @property
    def dataLancamento(self) -> datetime:
        return self._dataLancamento

    @property
    def idiomaOriginal(self) -> str:
        return self._idiomaOriginal

    @property
    def sinopse(self) -> str:
        return self._sinopse

    @property
    def caminhoCapa(self) -> str:
        return self._caminhoCapa

    @property
    def autor(self) -> str:
        return self._autor

    @property
    def provedorDisponivel(self) -> str | None:
        return self._provedorDisponivel

    @property
    def genero(self) -> list[Genero]:
        return self._genero.copy()