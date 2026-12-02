from pydantic import BaseModel, ConfigDict, EmailStr, Field


class OwnerRead(BaseModel):
    """Propriétaire d'un item, tel qu'il apparaît dans la représentation d'un item.

    Volontairement limité à l'identifiant et au nom affiché : ni `email` ni `password_hash`
    ne sortent de l'API par la représentation d'une autre ressource.
    """

    model_config = ConfigDict(from_attributes=True)

    id: int
    display_name: str


class UserCreate(BaseModel):
    """Corps de l'inscription (POST /auth/register)."""

    model_config = ConfigDict(extra="forbid")  # refuse les champs inconnus (422)

    email: EmailStr
    # Maximum : évite de hacher 600 000 fois un mot de passe de plusieurs mégaoctets.
    password: str = Field(min_length=12, max_length=128)
    display_name: str = Field(min_length=1, max_length=80)


class UserRead(BaseModel):
    """Utilisateur renvoyé par l'API : jamais de password_hash."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    display_name: str


class Token(BaseModel):
    """Réponse de la connexion (POST /auth/login)."""

    access_token: str
    token_type: str = "bearer"
    expires_in: int  # durée de validité, en secondes
