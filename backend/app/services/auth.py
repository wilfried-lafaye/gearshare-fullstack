from app.core.exceptions import EmailDejaUtilise
from app.core.security import hash_password, verify_password
from app.models.user import User
from app.repositories.user import UserRepository
from app.schemas.user import UserCreate


class AuthService:
    """Règles métier des comptes : inscription et authentification. Ne connaît ni HTTP ni SQL."""

    def __init__(self, users: UserRepository) -> None:
        self.users = users

    def register(self, data: UserCreate) -> User:
        """Crée un compte, ou lève `EmailDejaUtilise` si l'adresse est prise."""
        if self.users.get_by_email(data.email) is not None:
            raise EmailDejaUtilise("Un compte existe déjà avec cette adresse email")
        user = User(
            email=data.email,
            display_name=data.display_name,
            # Le mot de passe en clair s'arrête ici : seul le condensat va en base.
            password_hash=hash_password(data.password),
        )
        return self.users.add(user)

    def authenticate(self, *, email: str, password: str) -> User | None:
        """Renvoie l'utilisateur si l'email et le mot de passe correspondent, sinon None."""
        user = self.users.get_by_email(email)
        # Même réponse pour un email inconnu et un mauvais mot de passe : aucun indice à l'attaquant.
        if user is None or not verify_password(password, user.password_hash):
            return None
        return user
