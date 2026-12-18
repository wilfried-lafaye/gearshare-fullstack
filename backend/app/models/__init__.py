# Importer tous les modèles ici les enregistre dans `Base.metadata` : Alembic ne voit
# que les tables dont le modèle a été importé, sinon l'autogénération produit une migration vide.
from app.models.avis import Avis
from app.models.base import Base
from app.models.item import Item
from app.models.message import Message
from app.models.reservation import Reservation
from app.models.user import User

__all__ = ["Avis", "Base", "Item", "Message", "Reservation", "User"]
