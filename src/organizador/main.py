# Ponto de entrada: cria o banco, a API e a janela e liga tudo no main_presenter.
# Execute com: python3 src/organizador/main.py
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # pasta src

from PySide6.QtWidgets import QApplication  # noqa: E402

from organizador.api.tmdb_service import tmdb_error, tmdb_service  # noqa: E402
from organizador.data.database import database  # noqa: E402
from organizador.paths import criarDiretorio, obterDiretorio  # noqa: E402
from organizador.presenters.main_presenter import main_presenter  # noqa: E402
from organizador.views.main_window import MainWindow  # noqa: E402


def main():
    app = QApplication(sys.argv)

    if not criarDiretorio():
        print("Não foi possível criar a pasta da biblioteca:", obterDiretorio())
        return 1
    folder = obterDiretorio()
    script = Path(__file__).resolve().parent / "data" / "script.sql"
    db = database(str(folder / "biblioteca.db"), str(script))
    app.aboutToQuit.connect(db.close)

    try:
        service = tmdb_service()
    except tmdb_error as error:  # sem TMDB_TOKEN só a busca no TMDB fica indisponível
        print("Aviso:", error)
        service = None

    window = MainWindow()
    presenter = main_presenter(window, db, service, folder / "capas")
    presenter.refresh()
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
