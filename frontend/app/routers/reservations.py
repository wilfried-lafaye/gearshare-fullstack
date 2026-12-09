from datetime import date
from typing import Annotated

from fastapi import APIRouter, Form, Request
from fastapi.responses import RedirectResponse, Response

from app.api_client import ApiError, api_client
from app.auth import Token
from app.routers.items import render_detail

router = APIRouter()


@router.post("/items/{item_id}/reservations")
def reserver(
    request: Request,
    item_id: int,
    token: Token,
    date_debut: Annotated[date, Form()],
    date_fin: Annotated[date, Form()],
) -> Response:
    """Crée une réservation : 303 vers l'item, ou page de détail réaffichée en 409/422."""
    try:
        # L'emprunteur n'est pas transmis : le backend le déduit du jeton.
        api_client.create_reservation(token, item_id, date_debut, date_fin)
    except ApiError as exc:
        if exc.status_code not in (409, 422):
            raise  # 401, 404, 503... : le gestionnaire global s'en charge
        return render_detail(
            request,
            item_id,
            token,
            status_code=exc.status_code,
            erreurs=exc.messages(),
            saisie={"date_debut": date_debut, "date_fin": date_fin},
        )
    return RedirectResponse(f"/items/{item_id}?reservation=ok", status_code=303)


# Un formulaire HTML ne sait pas faire de PATCH : il envoie un POST au frontend,
# qui appelle l'API du backend.
@router.post("/reservations/{reservation_id}")
def annuler(
    request: Request,
    reservation_id: int,
    token: Token,
    item_id: Annotated[int, Form()],
    statut: Annotated[str, Form()],
) -> Response:
    """Change le statut d'une réservation : 303 vers l'item, ou page de détail avec le message en 409."""
    try:
        api_client.update_reservation_statut(token, reservation_id, statut)
    except ApiError as exc:
        if exc.status_code != 409:
            raise  # 401 (connexion), 403 (ni emprunteur ni propriétaire)... : gestionnaire global
        return render_detail(
            request,
            item_id,
            token,
            status_code=409,
            erreurs=["Cette réservation est déjà annulée."],
        )
    return RedirectResponse(f"/items/{item_id}?annulation=ok", status_code=303)


@router.post("/reservations/{reservation_id}/cloture")
def cloturer(
    request: Request,
    reservation_id: int,
    token: Token,
    item_id: Annotated[int, Form()],
) -> Response:
    """Clôture un prêt : 303 vers l'item, ou page de détail avec le message du backend en 404/409."""
    try:
        api_client.close_reservation(token, reservation_id)
    except ApiError as exc:
        if exc.status_code not in (404, 409):
            raise  # 401 (connexion), 403 (pas le propriétaire)... : gestionnaire global
        return render_detail(
            request,
            item_id,
            token,
            status_code=exc.status_code,
            erreurs=exc.messages(),
        )
    return RedirectResponse(f"/items/{item_id}?cloture=ok", status_code=303)
