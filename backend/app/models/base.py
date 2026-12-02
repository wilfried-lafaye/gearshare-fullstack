from sqlalchemy import MetaData
from sqlalchemy.orm import DeclarativeBase

# Noms des contraintes et des index, identiques à ceux du schéma SQL de la séance 3
# (pk_users, uq_users_email, ck_items_tarif_positif, idx_items_owner_id...). Sans cela,
# Alembic laisserait PostgreSQL choisir des noms, ou générerait des `ix_...` différents.
NAMING_CONVENTION = {
    "pk": "pk_%(table_name)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "ix": "idx_%(table_name)s_%(column_0_name)s",
}


class Base(DeclarativeBase):
    """Classe mère de tous les modèles ; ses métadonnées sont lues par Alembic."""

    metadata = MetaData(naming_convention=NAMING_CONVENTION)
