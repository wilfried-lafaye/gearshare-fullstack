import os
from datetime import date
from typing import Any

import httpx


class ApiError(Exception):
    """Erreur renvoyée par le backend, ou backend injoignable."""

    def __init__(self, status_code: int, detail: Any) -> None:
        super().__init__(f"{status_code}: {detail}")
        self.status_code = status_code
        self.detail = detail

    def messages(self) -> list[str]:
        """Transforme `detail` en liste de messages affichables."""
        if isinstance(self.detail, str):
            return [self.detail]
        if isinstance(self.detail, list):
            return [self._message_validation(err) for err in self.detail]
        return ["Une erreur est survenue."]

    @staticmethod
    def _message_validation(err: dict[str, Any]) -> str:
        """Met en forme une erreur de validation `422` de FastAPI (`loc` et `msg`)."""
        msg = err["msg"]
        # "Value error, " préfixe les messages de nos validateurs, qui nomment déjà le champ.
        if msg.startswith("Value error, "):
            return msg.removeprefix("Value error, ")
        return f"{err['loc'][-1]} : {msg}"


class ApiClient:
    """Porte d'entrée unique du frontend vers l'API du backend."""

    def __init__(self, base_url: str, timeout: float = 10) -> None:
        self._http = httpx.Client(base_url=base_url, timeout=timeout)

    # Le jeton est un paramètre de chaque appel, jamais un attribut : cette instance est
    # partagée par toutes les requêtes, un jeton rangé ici servirait à l'utilisateur suivant.
    def _send(self, method: str, url: str, *, token: str | None = None, **kwargs: Any) -> Any:
        headers = {"Authorization": f"Bearer {token}"} if token else {}
        try:
            response = self._http.request(method, url, headers=headers, **kwargs)
        except httpx.RequestError as exc:
            raise ApiError(503, "Le service est momentanément indisponible.") from exc
        if response.is_error:
            try:
                detail = response.json().get("detail")
            except ValueError:
                detail = response.text
            raise ApiError(response.status_code, detail)
        return response.json() if response.content else None

    def list_items(self, limit: int = 20) -> list[dict[str, Any]]:
        """Liste les items (`GET /items`)."""
        return self._send("GET", "/items", params={"limit": limit})

    def get_item(self, item_id: int) -> dict[str, Any]:
        """Renvoie un item (`GET /items/{id}`) ; `ApiError` 404 s'il n'existe pas."""
        return self._send("GET", f"/items/{item_id}")

    def get_reputation(self, user_id: int) -> dict[str, Any]:
        """Renvoie la réputation d'un prêteur (`GET /users/{id}/reputation`), sans jeton : elle est publique."""
        return self._send("GET", f"/users/{user_id}/reputation")

    def login(self, email: str, password: str) -> dict[str, Any]:
        """Connecte un utilisateur (`POST /auth/login`) ; `ApiError` 401 si les identifiants sont faux."""
        # Formulaire OAuth2 : data= (encodé comme un formulaire), pas json=.
        return self._send("POST", "/auth/login", data={"username": email, "password": password})

    def register(self, email: str, password: str, display_name: str) -> dict[str, Any]:
        """Crée un compte (`POST /auth/register`) ; `ApiError` 409 si l'email est pris, 422 si invalide."""
        return self._send(
            "POST",
            "/auth/register",
            json={"email": email, "password": password, "display_name": display_name},
        )

    # Les méthodes suivantes acceptent un jeton à None : le backend répondra 401,
    # ce n'est pas au frontend de deviner si l'utilisateur est connecté.

    def get_me(self, token: str | None) -> dict[str, Any]:
        """Renvoie l'utilisateur connecté (`GET /auth/me`) ; `ApiError` 401 sans jeton valide."""
        return self._send("GET", "/auth/me", token=token)

    def create_item(self, token: str | None, data: dict[str, Any]) -> dict[str, Any]:
        """Crée un item (`POST /items`) ; `ApiError` 422 si les données sont invalides."""
        return self._send("POST", "/items", token=token, json=data)

    def list_reservations(self, token: str | None, item_id: int) -> list[dict[str, Any]]:
        """Liste les réservations d'un item (`GET /reservations?item_id=`)."""
        # limit=100 est le maximum de la route : avec le défaut (20), une réservation récente
        # n'aurait aucun bouton à l'écran. Au-delà de 100, limite acceptée (voir le plan des avis).
        return self._send(
            "GET", "/reservations", token=token, params={"item_id": item_id, "limit": 100}
        )

    def create_reservation(
        self, token: str | None, item_id: int, date_debut: date, date_fin: date
    ) -> dict[str, Any]:
        """Crée une réservation (`POST /reservations`) ; `ApiError` 409 si la période est prise, 422 si invalide."""
        return self._send(
            "POST",
            "/reservations",
            token=token,
            json={
                "item_id": item_id,
                "date_debut": date_debut.isoformat(),
                "date_fin": date_fin.isoformat(),
            },
        )

    def update_reservation_statut(
        self, token: str | None, reservation_id: int, statut: str
    ) -> dict[str, Any]:
        """Change le statut d'une réservation (`PATCH /reservations/{id}`) ; `ApiError` 403 si
        l'utilisateur n'y a pas droit, 409 si non active."""
        return self._send(
            "PATCH", f"/reservations/{reservation_id}", token=token, json={"statut": statut}
        )

    def close_reservation(self, token: str | None, reservation_id: int) -> dict[str, Any]:
        """Clôture un prêt (`POST /reservations/{id}/cloture`) ; `ApiError` 403 si l'utilisateur
        n'est pas le propriétaire, 404 si absent, 409 s'il est déjà terminé ou annulé."""
        return self._send("POST", f"/reservations/{reservation_id}/cloture", token=token)

    def list_mes_emprunts_termines(self, token: str | None, item_id: int) -> list[dict[str, Any]]:
        """Liste les emprunts terminés de l'utilisateur connecté pour un item
        (`GET /reservations/mes-emprunts-termines?item_id=`), chacun avec `avis_laisse`."""
        return self._send(
            "GET", "/reservations/mes-emprunts-termines", token=token, params={"item_id": item_id}
        )

    def create_avis(
        self, token: str | None, reservation_id: int, note: int | str, commentaire: str | None
    ) -> dict[str, Any]:
        """Dépose un avis (`POST /reservations/{id}/avis`) ; `ApiError` 404 si l'emprunt est
        absent, 409 s'il n'est pas évaluable ou déjà évalué, 422 si la saisie est invalide."""
        return self._send(
            "POST",
            f"/reservations/{reservation_id}/avis",
            token=token,
            json={"note": note, "commentaire": commentaire},
        )

    def get_reservation(self, token: str | None, reservation_id: int) -> dict[str, Any]:
        """Renvoie une réservation (`GET /reservations/{id}`) ; `ApiError` 404 si elle n'existe pas."""
        return self._send("GET", f"/reservations/{reservation_id}", token=token)

    def list_messages(self, token: str | None, reservation_id: int) -> list[dict[str, Any]]:
        """Renvoie le fil d'une réservation (`GET /reservations/{id}/messages`), du plus ancien
        message au plus récent ; `ApiError` 403 si l'utilisateur n'y participe pas, 404 si la
        réservation est absente."""
        return self._send("GET", f"/reservations/{reservation_id}/messages", token=token)

    def create_message(
        self, token: str | None, reservation_id: int, contenu: str
    ) -> dict[str, Any]:
        """Envoie un message (`POST /reservations/{id}/messages`) ; `ApiError` 403 si
        l'utilisateur ne participe pas à la réservation, 404 si elle est absente, 422 si le
        message ne fait pas de 1 à 2000 caractères."""
        # Pas d'auteur : le backend le déduit du jeton.
        return self._send(
            "POST",
            f"/reservations/{reservation_id}/messages",
            token=token,
            json={"contenu": contenu},
        )


api_client = ApiClient(base_url=os.environ["API_BASE_URL"])
