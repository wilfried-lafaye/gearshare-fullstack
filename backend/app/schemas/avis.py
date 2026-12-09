from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, field_validator, model_validator

from app.schemas.user import OwnerRead

LONGUEUR_MAX_COMMENTAIRE = 500


class AvisCreate(BaseModel):
    """Corps du dépôt d'un avis sur un emprunt."""

    model_config = ConfigDict(extra="forbid")
    # Ni auteur ni prêteur : l'auteur est l'utilisateur connecté, lu dans le jeton, et le
    # prêteur est le propriétaire de l'objet emprunté.
    note: int
    commentaire: str | None = None

    # mode="before" : la valeur est examinée telle qu'elle arrive du JSON, avant que Pydantic
    # ne convertisse "4" ou 4.0 en 4. Un seul message, en français, pour tous les cas.
    @model_validator(mode="before")
    @classmethod
    def note_entier_de_1_a_5(cls, donnees: Any) -> Any:
        """Refuse une note absente, hors de 1 à 5, ou qui n'est pas un entier JSON."""
        if isinstance(donnees, dict):
            note = donnees.get("note")
            # bool est une sous-classe de int en Python : `true` passerait pour 1.
            if isinstance(note, bool) or not isinstance(note, int) or not 1 <= note <= 5:
                raise ValueError("note doit être un entier de 1 à 5")
        return donnees

    @field_validator("commentaire")
    @classmethod
    def commentaire_pas_trop_long(cls, valeur: str | None) -> str | None:
        """Refuse un commentaire plus long que la colonne `VARCHAR(500)`."""
        if valeur is not None and len(valeur) > LONGUEUR_MAX_COMMENTAIRE:
            raise ValueError(
                f"commentaire ne doit pas dépasser {LONGUEUR_MAX_COMMENTAIRE} caractères"
            )
        return valeur


class AvisRead(BaseModel):
    """Avis renvoyé par l'API. L'auteur est un `OwnerRead` : son e-mail ne sort pas."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    note: int
    commentaire: str | None
    created_at: datetime
    auteur: OwnerRead


class ReputationRead(BaseModel):
    """Réputation d'un prêteur : sa moyenne, son nombre d'avis et les avis reçus."""

    model_config = ConfigDict(from_attributes=True)

    preteur: OwnerRead
    # `None` tant qu'il n'y a aucun avis. Un nombre, pas un texte : la virgule (« 4,5 ») est
    # mise par le template du frontend.
    note_moyenne: float | None
    nombre_avis: int
    avis: list[AvisRead]
