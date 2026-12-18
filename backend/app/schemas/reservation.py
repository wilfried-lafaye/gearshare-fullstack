from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class ReservationCreate(BaseModel):
    """Corps d'une demande de réservation."""

    model_config = ConfigDict(extra="forbid")
    item_id: int = Field(ge=1)
    # Pas de borrower_id : l'emprunteur est l'utilisateur connecté, lu dans le jeton.
    date_debut: date
    date_fin: date

    @field_validator("date_debut")
    @classmethod
    def date_debut_pas_dans_le_passe(cls, valeur: date) -> date:
        """Refuse une date de début antérieure à aujourd'hui."""
        if valeur < date.today():
            raise ValueError("date_debut ne peut pas être dans le passé")
        return valeur

    @model_validator(mode="after")
    def date_fin_apres_date_debut(self):
        """Compare les deux dates, une fois toutes deux validées."""
        if self.date_fin <= self.date_debut:
            raise ValueError("date_fin doit être postérieure à date_debut")
        return self


class ReservationUpdate(BaseModel):
    """Corps de modification (PATCH) : la seule transition permise est l'annulation."""

    model_config = ConfigDict(extra="forbid")
    statut: Literal["annulee"]


class ReservationRead(BaseModel):
    """Réservation renvoyée par l'API, construite par le router (`_vers_lecture`)."""

    id: int
    item_id: int
    date_debut: date
    date_fin: date
    statut: Literal["active", "annulee", "terminee"]
    # Vrai si l'utilisateur du jeton est l'emprunteur ou le prêteur. Dépend de qui demande :
    # ce n'est pas un attribut de la réservation, `from_attributes` ne pourrait pas le lire.
    je_participe: bool


class EmpruntTermineRead(BaseModel):
    """Emprunt terminé de l'utilisateur connecté, avec ce qu'il lui reste à faire."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    item_id: int
    date_debut: date
    date_fin: date
    # Pas d'emprunteur : c'est toujours l'utilisateur du jeton.
    avis_laisse: bool
