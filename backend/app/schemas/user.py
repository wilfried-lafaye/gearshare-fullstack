from pydantic import BaseModel, ConfigDict


class OwnerRead(BaseModel):
    """Propriétaire d'un item, tel qu'il apparaît dans la représentation d'un item.

    Volontairement limité à l'identifiant et au nom affiché : ni `email` ni `password_hash`
    ne sortent de l'API par la représentation d'une autre ressource.
    """

    model_config = ConfigDict(from_attributes=True)

    id: int
    display_name: str
