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
