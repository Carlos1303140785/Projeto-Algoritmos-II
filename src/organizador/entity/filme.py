from organizador.entity.midia import Midia
from organizador.entity.genero import Genero
from datetime import datetime

class Filme(Midia):
    def __init__(
            self,
            duracao: int,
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
        
        self._duracao = duracao

    @property
    def duracao(self) -> int:
        return self._duracao