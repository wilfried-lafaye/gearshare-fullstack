class DomainError(Exception):
    """Erreur métier de base : un message lisible, aucune notion de HTTP."""

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class RessourceIntrouvable(DomainError):
    """La ressource demandée n'existe pas."""


class ConflitMetier(DomainError):
    """L'action est refusée par une règle métier (créneau pris, statut incompatible...)."""


class EmailDejaUtilise(DomainError):
    """Un compte existe déjà avec cette adresse email."""


class AccesRefuse(DomainError):
    """L'utilisateur n'a pas le droit de faire cette action."""
