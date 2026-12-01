from itertools import count
from organizador.entity.lista import Lista
from organizador.entity.usuario import Usuario

class GerenciadorListas:
    def __init__(self, favoritos: Lista, user: Usuario) -> None:
        self._favoritos = favoritos
        self._listas = []
        self.identificador = count(start=2)
        self._user = user

    def criarLista(self, nomeLista: str) -> Lista | None:
        if nomeLista == self._favoritos.nomeLista:
            return None
        
        for lista in self._listas:
            if nomeLista == lista.nomeLista:
                """Nome da lista já existe!"""
                return None

        nomeLista = nomeLista.strip()
        if not nomeLista:
            return None
      
        id_novo = next(self.identificador)

        nova_lista = Lista(
                    idLista=id_novo,
                    nomeLista=nomeLista,
                    proprietario=self._user,
                    dataCriacao=None
        )    
        self._listas.append(nova_lista)
        
        return nova_lista

    def removerLista(self, idLista: int) -> bool:
        for lista in self._listas:
            if idLista == lista.idLista:
                self._listas.remove(lista)
                return True

        return False
    
    @property
    def favoritos(self) -> Lista:
        return self._favoritos