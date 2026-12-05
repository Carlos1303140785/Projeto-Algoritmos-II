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
