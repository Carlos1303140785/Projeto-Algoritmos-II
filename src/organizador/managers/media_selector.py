# Módulo media_selector
# Responsabilidade: vincular arquivos de vídeo às mídias da biblioteca e dizer
# quais deles podem ser reproduzidos. Não importa Qt: os diálogos (escolher
# arquivo, escolher episódio) e o ato de abrir o player ficam na view.
import re
from pathlib import Path

VIDEO_EXTENSIONS = {".mp4", ".mkv", ".avi", ".mov", ".webm", ".m4v"}


def naturalKey(text):
    # "ep2" vem antes de "ep10": números dentro do texto são comparados como números.
    parts = re.split(r"(\d+)", (text or "").casefold())
    return [int(p) if p.isdigit() else p for p in parts]


class media_selector:
    def __init__(self, db):
        self.db = db

    def validateFile(self, path):
        # Devolve (True, "") ou (False, motivo).
        file = Path(path)
        if not file.is_file():
            return False, "o arquivo não existe."
        if file.suffix.lower() not in VIDEO_EXTENSIONS:
            return False, f"formato '{file.suffix or 'sem extensão'}' não suportado."
        return True, ""

    def linkFile(self, media_id, path):
        # Vincula um vídeo à mídia (não copia o arquivo, só guarda o caminho).
        # Devolve (dict do arquivo, "") ou (None, motivo).
        valid, reason = self.validateFile(path)
        if not valid:
            return None, reason
        file = Path(path).resolve()
        file_id = self.db.insertFile(media_id, str(file), file.stem)
        return {"id_arquivo": file_id, "caminho": str(file), "rotulo": file.stem}, ""

    def unlinkFile(self, file_id):
        return self.db.deleteFile(file_id)

    def listFiles(self, media_id):
        # Todos os vínculos, em ordem natural de rótulo, com "existe" para
        # avisar quando o arquivo foi movido ou apagado fora do programa.
        files = self.db.getFilesByMedia(media_id)
        for file in files:
            file["existe"] = Path(file["caminho"]).is_file()
        return sorted(files, key=lambda f: naturalKey(f["rotulo"]))

    def listPlayable(self, media_id):
        return [f for f in self.listFiles(media_id) if f["existe"]]

    def markPlayed(self, media_id, file_id):
        self.db.setLastFile(media_id, file_id)

    def getLastPlayed(self, media_id):
        # Último arquivo reproduzido, se ainda existir no disco; senão None.
        last_id = self.db.getLastFileId(media_id)
        for file in self.listPlayable(media_id):
            if file["id_arquivo"] == last_id:
                return file
        return None

    def suggestIndex(self, media_id, files):
        # Índice a vir pré-selecionado no seletor: o episódio seguinte ao último assistido.
        last_id = self.db.getLastFileId(media_id)
        for i, file in enumerate(files):
            if file["id_arquivo"] == last_id:
                return min(i + 1, len(files) - 1)
        return 0
