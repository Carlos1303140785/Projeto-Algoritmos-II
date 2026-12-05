# Conexão com o banco SQLite.
import sqlite3
import unicodedata


def normalizeText(text):
    # Minúsculas e sem acentos: "Ação" e "acao" ficam iguais ao ordenar e buscar.
    text = unicodedata.normalize("NFKD", text or "")
    return "".join(c for c in text if not unicodedata.combining(c)).casefold()


def compareText(first, second):
    a, b = normalizeText(first), normalizeText(second)
    return (a > b) - (a < b)


class database:
    def __init__(self, db_path, script_path=None):
        # Use a conexão só na thread que a criou (a da interface).
        self.connection = sqlite3.connect(db_path)
        self.connection.row_factory = sqlite3.Row  # acesso às colunas pelo nome
        # O SQLite não guarda esta opção no arquivo: ligar em toda conexão.
        self.connection.execute("PRAGMA foreign_keys = ON")
        # O SQLite só ignora acento e caixa em ASCII; estas duas cobrem o português.
        self.connection.create_function("normalize", 1, normalizeText, deterministic=True)
        self.connection.create_collation("ptbr", compareText)
        if script_path:
            self.createTables(script_path)

    def createTables(self, script_path):
        # Seguro repetir: o script usa CREATE ... IF NOT EXISTS.
        with open(script_path, encoding="utf-8") as file:
            self.connection.executescript(file.read())

    def close(self):
        self.connection.close()

    def insertGenres(self, genres):
        # genres = [{"id": 28, "nome": "Ação"}]; repetir atualiza o nome, não duplica.
        with self.connection:
            for genre in genres:
                self.connection.execute(
                    "INSERT INTO Genero (id_genero, nome) VALUES (?, ?) "
                    "ON CONFLICT(id_genero) DO UPDATE SET nome = excluded.nome",
                    (genre["id"], genre["nome"]),
                )
                self.mergeManualGenre(genre["id"], genre["nome"])

    def mergeManualGenre(self, genre_id, name):
        # Gênero criado à mão (id negativo) com o mesmo nome passa a usar o id do TMDB.
        row = self.connection.execute(
            "SELECT id_genero FROM Genero WHERE id_genero < 0 AND normalize(nome) = ?",
            (normalizeText(name),),
        ).fetchone()
        if row is None:
            return
        manual_id = row["id_genero"]
        self.connection.execute(
            "UPDATE OR IGNORE Possuir SET id_genero = ? WHERE id_genero = ?",
            (genre_id, manual_id),
        )
        self.connection.execute("DELETE FROM Possuir WHERE id_genero = ?", (manual_id,))
        self.connection.execute("DELETE FROM Genero WHERE id_genero = ?", (manual_id,))

    def insertDirectory(self, name):
        # Cria o diretório se não existir e devolve o id (nome é único).
        with self.connection:
            self.connection.execute(
                "INSERT OR IGNORE INTO Diretorio (nome) VALUES (?)", (name,)
            )
        row = self.connection.execute(
            "SELECT id_diretorio FROM Diretorio WHERE nome = ?", (name,)
        ).fetchone()
        return row["id_diretorio"]

    def mediaExists(self, tmdb_id, kind):
        if tmdb_id is None:  # cadastro manual não tem id do TMDB
            return False
        row = self.connection.execute(
            "SELECT 1 FROM Midia WHERE id_tmdb = ? AND tipo = ?", (tmdb_id, kind)
        ).fetchone()
        return row is not None

    def getOrCreateGenreId(self, genre):
        # Aceita {"id": 28, "nome": "Ação"} (TMDB) ou só o nome (cadastro manual).
        # Sem "with": roda dentro da transação de insertMedia.
        if isinstance(genre, dict):
            self.connection.execute(
                "INSERT OR IGNORE INTO Genero (id_genero, nome) VALUES (?, ?)",
                (genre["id"], genre["nome"]),
            )
            return genre["id"]
        row = self.connection.execute(
            "SELECT id_genero FROM Genero WHERE normalize(nome) = ? ORDER BY id_genero DESC",
            (normalizeText(genre),),
        ).fetchone()
        if row:
            return row["id_genero"]
        # Gêneros manuais usam ids negativos para nunca colidir com os do TMDB.
        new_id = self.connection.execute(
            "SELECT MIN(COALESCE(MIN(id_genero), 0), 0) - 1 FROM Genero"
        ).fetchone()[0]
        self.connection.execute(
            "INSERT INTO Genero (id_genero, nome) VALUES (?, ?)", (new_id, genre.strip())
        )
        return new_id

    # Grava a mídia numa transação e devolve o id_midia. Aceita o dict do tmdb_service
    # ou do formulário (sem id_tmdb; generos como dicts do TMDB ou só nomes).
    def insertMedia(self, media, directory_id=None):
        # "with connection": commit se der certo, rollback se qualquer passo falhar.
        with self.connection:
            cursor = self.connection.execute(
                "INSERT INTO Midia (id_tmdb, tipo, titulo, titulo_original, sinopse, "
                "caminho_capa, nota, idioma_original, data_lancamento) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    media.get("id_tmdb"), media["tipo"], media["titulo"],
                    media.get("titulo_original") or None, media.get("sinopse") or None,
                    media.get("caminho_capa") or None,  # "" da interface vira NULL
                    media.get("nota"),
                    media.get("idioma_original") or media.get("idioma"),
                    media.get("data_lancamento"),
                ),
            )
            media_id = cursor.lastrowid

            if media["tipo"] == 1:
                self.connection.execute(
                    "INSERT INTO Filme (id_midia, duracao) VALUES (?, ?)",
                    (media_id, media.get("duracao")),
                )
            else:
                self.connection.execute(
                    "INSERT INTO Serie (id_midia, n_episodios, n_temporadas) "
                    "VALUES (?, ?, ?)",
                    (media_id, media.get("n_episodios"), media.get("n_temporadas")),
                )

            for genre in media.get("generos", []):
                genre_id = self.getOrCreateGenreId(genre)
                self.connection.execute(  # OR IGNORE: gênero repetido na lista
                    "INSERT OR IGNORE INTO Possuir (id_genero, id_midia) VALUES (?, ?)",
                    (genre_id, media_id),
                )

            if directory_id is not None:
                self.connection.execute(
                    "INSERT INTO Conter (id_diretorio, id_midia) VALUES (?, ?)",
                    (directory_id, media_id),
                )
        return media_id

    @staticmethod
    def rowToDict(row, genres):
        # Formato que a interface usa: "idioma" e "generos" como lista de nomes.
        media = dict(row)
        media["idioma"] = media["idioma_original"]
        media["generos"] = genres
        return media

    def getGenresByMedia(self, media_id=None):
        # {id_midia: ["Ação", "Drama"]} numa só consulta (evita uma por mídia).
        sql = ("SELECT p.id_midia, g.nome FROM Possuir p "
               "JOIN Genero g ON g.id_genero = p.id_genero")
        params = ()
        if media_id is not None:
            sql += " WHERE p.id_midia = ?"
            params = (media_id,)
        result = {}
        for row in self.connection.execute(sql + " ORDER BY g.nome COLLATE ptbr", params):
            result.setdefault(row["id_midia"], []).append(row["nome"])
        return result

    def getMediaList(self, kind=None, search=None, descending=False):
        # kind: 1 filmes, 2 séries, None todas. A busca olha título e título original,
        # sem diferenciar maiúsculas nem acentos.
        conditions, params = [], []
        if kind in (1, 2):
            conditions.append("tipo = ?")
            params.append(kind)
        text = normalizeText(search).strip() if search else ""
        if text:
            text = text.replace("!", "!!").replace("%", "!%").replace("_", "!_")
            conditions.append(
                "(normalize(titulo) LIKE ? ESCAPE '!' "
                "OR normalize(titulo_original) LIKE ? ESCAPE '!')"
            )
            params += [f"%{text}%", f"%{text}%"]

        sql = "SELECT * FROM vw_midia"
        if conditions:
            sql += " WHERE " + " AND ".join(conditions)
        sql += " ORDER BY titulo COLLATE ptbr " + ("DESC" if descending else "ASC")

        genres = self.getGenresByMedia()
        return [
            self.rowToDict(row, genres.get(row["id_midia"], []))
            for row in self.connection.execute(sql, params)
        ]

    def getMediaById(self, media_id):
        row = self.connection.execute(
            "SELECT * FROM vw_midia WHERE id_midia = ?", (media_id,)
        ).fetchone()
        if row is None:
            return None
        return self.rowToDict(row, self.getGenresByMedia(media_id).get(media_id, []))

    def deleteMedia(self, media_id):
        # O ON DELETE CASCADE do script remove Filme/Serie, Possuir e Conter.
        with self.connection:
            cursor = self.connection.execute(
                "DELETE FROM Midia WHERE id_midia = ?", (media_id,)
            )
        return cursor.rowcount > 0

    def isCoverUsed(self, path):
        row = self.connection.execute(
            "SELECT 1 FROM Midia WHERE caminho_capa = ?", (str(path),)
        ).fetchone()
        return row is not None

    # ---------- Arquivos de vídeo vinculados à mídia ----------
    def insertFile(self, media_id, path, label=None):
        # Repetir o mesmo caminho na mesma mídia não duplica: devolve o id existente.
        with self.connection:
            self.connection.execute(
                "INSERT OR IGNORE INTO Arquivo (id_midia, caminho, rotulo) VALUES (?, ?, ?)",
                (media_id, path, label),
            )
        row = self.connection.execute(
            "SELECT id_arquivo FROM Arquivo WHERE id_midia = ? AND caminho = ?",
            (media_id, path),
        ).fetchone()
        return row["id_arquivo"]

    def getFilesByMedia(self, media_id):
        rows = self.connection.execute(
            "SELECT id_arquivo, caminho, rotulo FROM Arquivo WHERE id_midia = ? "
            "ORDER BY id_arquivo", (media_id,)
        )
        return [dict(row) for row in rows]

    def deleteFile(self, file_id):
        with self.connection:
            cursor = self.connection.execute(
                "DELETE FROM Arquivo WHERE id_arquivo = ?", (file_id,)
            )
        return cursor.rowcount > 0

    def setLastFile(self, media_id, file_id):
        # Guarda qual arquivo (filme ou episódio) foi reproduzido por último.
        with self.connection:
            self.connection.execute(
                "INSERT INTO Progresso (id_midia, id_arquivo) VALUES (?, ?) "
                "ON CONFLICT(id_midia) DO UPDATE SET id_arquivo = excluded.id_arquivo",
                (media_id, file_id),
            )

    def getLastFileId(self, media_id):
        row = self.connection.execute(
            "SELECT id_arquivo FROM Progresso WHERE id_midia = ?", (media_id,)
        ).fetchone()
        return row["id_arquivo"] if row else None
