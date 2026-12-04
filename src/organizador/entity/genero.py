class Genero:
    def __init__(self, idGenero: int, nomeGenero: str) -> None:
        self._idGenero = idGenero
        self._nomeGenero = nomeGenero

    @property
    def idGenero(self) -> int:
        return self._idGenero

    @property
    def nomeGenero(self) -> str:
        return self._nomeGenero