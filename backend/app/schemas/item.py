from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.user import OwnerRead


class ItemCreate(BaseModel):
    """Corps de création (POST) d'un item."""

    model_config = ConfigDict(extra="forbid")  # refuse les champs inconnus (422)
    # TODO séance 5 : le propriétaire sera l'utilisateur connecté, ce champ disparaîtra.
    owner_id: int = Field(ge=1)
    titre: str = Field(min_length=3, max_length=120)
    description: str | None = Field(default=None, max_length=1000)
    # Mêmes limites que Numeric(8, 2) : un tarif trop précis est refusé (422), pas arrondi.
    tarif_jour: Decimal = Field(gt=0, max_digits=8, decimal_places=2)
    disponible: bool = True


class ItemUpdate(BaseModel):
    """Corps de modification partielle (PATCH) : tous les champs sont optionnels."""

    titre: str | None = Field(default=None, min_length=3, max_length=120)
    description: str | None = Field(default=None, max_length=1000)
    tarif_jour: Decimal | None = Field(default=None, gt=0, max_digits=8, decimal_places=2)
    disponible: bool | None = None


class ItemRead(BaseModel):
    """Item renvoyé par l'API, construit depuis l'objet SQLAlchemy."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    titre: str
    description: str | None
    tarif_jour: Decimal
    disponible: bool
    owner: OwnerRead
