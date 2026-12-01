from datetime import datetime
from organizador.entity.usuario import Usuario

class Lista:
    def __init__(
            self,
            idLista: int,
            nomeLista: str,
            proprietario: Usuario | None = None,
            dataCriacao: datetime | None = None
            ) -> None:

        self._idLista = idLista
        self._proprietario = proprietario
        self._nomeLista = nomeLista
        self._dataCriacao = dataCriacao if dataCriacao is not None else datetime.now()

    @property
    def idLista(self) -> int:
        return self._idLista

    @property
    def proprietario(self) -> Usuario:
        return self._proprietario

    @property
    def nomeLista(self) -> str:
        return self._nomeLista

    @property
    def dataCriacao(self) -> datetime:
        return self._dataCriacao

# lista = Lista(
#     idLista=123456,
#     proprietario='Gabriel',
#     nomeLista='Assistir Depois'
#     dataCriacao=(2026, 12, 24, 10, 0)
# )