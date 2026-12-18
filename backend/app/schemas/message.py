from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, model_validator

from app.schemas.user import OwnerRead

LONGUEUR_MAX_MESSAGE = 2000
MESSAGE_LONGUEUR = f"Un message fait de 1 à {LONGUEUR_MAX_MESSAGE} caractères"


class MessageCreate(BaseModel):
    """Corps de l'envoi d'un message dans le fil d'une réservation."""

    model_config = ConfigDict(extra="forbid")
    # Ni auteur ni réservation : l'auteur est l'utilisateur connecté, lu dans le jeton, et la
    # réservation est dans le chemin. Un champ `auteur_id` est donc un champ inconnu (422).
    contenu: str

    # mode="before" : la valeur est examinée telle qu'elle arrive du JSON, y compris quand le
    # champ est absent. Un seul message, en français, pour tous les cas.
    @model_validator(mode="before")
    @classmethod
    def contenu_de_1_a_2000_caracteres(cls, donnees: Any) -> Any:
        """Refuse un contenu absent, qui n'est pas un texte, vide, trop long, ou qui contient
        le caractère nul."""
        if isinstance(donnees, dict):
            contenu = donnees.get("contenu")
            # Aucun `strip` : les caractères sont comptés tels quels, un espace seul passe.
            if not isinstance(contenu, str) or not 1 <= len(contenu) <= LONGUEUR_MAX_MESSAGE:
                raise ValueError(MESSAGE_LONGUEUR)
            # PostgreSQL refuse le caractère nul dans une colonne de texte : sans ce refus,
            # l'INSERT échouerait et la requête finirait en 500.
            if "\x00" in contenu:
                raise ValueError(MESSAGE_LONGUEUR)
        return donnees


class MessageRead(BaseModel):
    """Message renvoyé par l'API. L'auteur est un `OwnerRead` : son e-mail ne sort pas."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    contenu: str
    created_at: datetime
    auteur: OwnerRead
