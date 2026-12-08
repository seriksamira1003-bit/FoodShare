"""Compatibility entrypoint; screen implementations live in ui/."""
from ui.window import FoodShareWindow
from ui.widgets import FoodPhoto, photo_path

__all__ = ["FoodShareWindow", "FoodPhoto", "photo_path"]
