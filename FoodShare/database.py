"""FoodShare базасына кіру нүктесі.

Әр мүмкіндік storage/ бумасындағы жеке файлда орналасқан. Бұрынғы код
`from database import Database` арқылы жұмысын жалғастыра алады.
"""
from storage.accounts import AccountsMixin
from storage.admin import AdminMixin
from storage.analytics import AnalyticsMixin
from storage.common import FoodShareError, now_iso, hash_password as _hash_password
from storage.connection import ConnectionMixin
from storage.favorites import FavoritesMixin
from storage.listings import ListingsMixin
from storage.reservations import ReservationsMixin
from storage.reviews import ReviewsMixin
from storage.support import SupportMixin


class Database(ConnectionMixin, AccountsMixin, AdminMixin, ListingsMixin,
               FavoritesMixin, ReservationsMixin, AnalyticsMixin, ReviewsMixin, SupportMixin):
    """Бизнес модульдерін бір жергілікті SQLite қосылымына біріктіреді."""


__all__ = ["Database", "FoodShareError", "now_iso"]
