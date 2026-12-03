# Módulo Paths
# Responsabilidade: obter diretório do arquivo local, 
# criar diretório, gera o caminho do arquivo local e 
# verificar se o caminho é válido.

from pathlib import Path

def obterDiretorio():
    dir_midia = Path.home() / 'MediaOrganizer'

    return dir_midia

def criarDiretorio():
    novo_diretorio = obterDiretorio()
    
    try:
        novo_diretorio.mkdir(parents=True, exist_ok=True)
        return novo_diretorio.is_dir()
    except PermissionError:
        return False
    except OSError as erro:
        return False

def gerarCaminho(arquivo: Path):
    path_file = obterDiretorio()
    path_file =  path_file / arquivo.name

    return path_file
    
def verificarCaminho(caminho: Path):
    if caminho.exists() and caminho.suffix == ".mp4" and caminho.is_file():
        return True
    else:
        return False