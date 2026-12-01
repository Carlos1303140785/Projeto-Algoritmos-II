import shutil
from itertools import count
from pathlib import Path
from organizador.entity.arquivo import Arquivo
from organizador.paths import verificarCaminho, gerarCaminho, criarDiretorio

class GerenciadorArquivo:
    def __init__(self):
        self.id = count(start=1)
        self.arquivos = []

    def importarArquivo(self, caminhoArquivo: Path) -> Arquivo | None:
        validar_caminho = verificarCaminho(caminhoArquivo)

        if not validar_caminho:
            return None
        else: 
            pasta = criarDiretorio()

        if not pasta:
            return None
        else:
            destino = gerarCaminho(caminhoArquivo)

        if destino.exists():
            print(f"Erro: Já existe um arquivo chamado {destino.name} no diretório.")
            return None
        
        try:
            shutil.copy2(caminhoArquivo, destino)
            identificador = next(self.id)

            arquivo_copy = Arquivo(
                idArquivo=identificador,
                nomeArquivo=caminhoArquivo.name,
                formato=caminhoArquivo.suffix,
                tamanho=destino.stat().st_size,
                caminhoArquivo=destino,
                duracao=None
                )
            self.arquivos.append(arquivo_copy)
            
            return arquivo_copy
        
        except FileNotFoundError:
            print(f"Erro: O arquivo {caminhoArquivo} não foi encontrado!")
            return None
        
        except PermissionError:
            print(f"Erro: Sem pesmissão para acessar {caminhoArquivo} ou copiar em {destino}")
            return None
        
        except IsADirectoryError:
            print(f"Erro: Não foi possível copiar {caminhoArquivo}, pois usou outro caminho como origem!")
            return None
        
        except OSError as erro_so:
            print(f"Erro de sistema operacional ao copiar: {erro_so}")
            return None

    def removerArquivo(self, idArquivo: int) -> bool:
        for arquivo in self.arquivos:
            if idArquivo == arquivo.idArquivo:
                self.arquivos.remove(arquivo)
                return True

        return False
