# Outra abordagem seria usar @dataclass:
    # 
    # @dataclass(frozen=True)   <--    Torna o objeto imutável
    #     class Arquivo: 
    #         nomeArquivo: str
    #         formato: str
    #         tamanho: int
    #         duracao: int
    #         caminhoArquivo: Path

from pathlib import Path

class Arquivo:
    def __init__(
            self,
            idArquivo: int,
            nomeArquivo: str,
            formato: str,
            tamanho: int,
            caminhoArquivo: Path,
            duracao: int | None = None
            ) -> None:

        self._nomeArquivo = nomeArquivo
        self._formato = formato
        self._tamanho = tamanho
        self._duracao = duracao
        self._caminhoArquivo = caminhoArquivo
        self._idArquivo = idArquivo

    @property
    def nomeArquivo(self) -> str:
        return self._nomeArquivo

    @property
    def formato(self) -> str:
        return self._formato

    @property
    def caminhoArquivo(self) -> Path:
        return self._caminhoArquivo

    @property
    def duracao(self) -> int | None:    # Atributo opcional deste objeto
        return self._duracao

    @property
    def tamanho(self) -> int:
        return self._tamanho

    @property
    def idArquivo(self) -> int:
        return self._idArquivo

# arquivo = Arquivo(
#     nomeArquivo="OsSeteSamurais.mp4",
#     formato=".mp4",
#     tamanho=20340000,
#     caminhoArquivo=Path.home() / "MediaOrganizer" / "OsSeteSamurais.mp4"
#     )

# Teste da classe
# print(arquivo.nomeArquivo)
# print(arquivo.formato)
# print(arquivo.tamanho)
# print(arquivo.duracao)
# print(arquivo.caminhoArquivo)