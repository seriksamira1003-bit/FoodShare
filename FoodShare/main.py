"""Entry point for FoodShare: run `python main.py` from any directory."""
import sys
from pathlib import Path

from PySide6.QtWidgets import QApplication

from app import FoodShareWindow
from database import Database
from seed_data import prepare_first_launch


def main():
    app=QApplication(sys.argv)
    app.setApplicationName("FoodShare")
    app.setOrganizationName("FoodShare")
    app.setStyle("Fusion")
    db=Database(Path(__file__).resolve().parent/"foodshare.db")
    prepare_first_launch(db)
    app.aboutToQuit.connect(db.close)
    window=FoodShareWindow(db)
    window.show()
    return app.exec()


if __name__=="__main__":
    raise SystemExit(main())
