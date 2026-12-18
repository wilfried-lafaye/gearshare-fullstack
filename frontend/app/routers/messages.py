from typing import Annotated, Any

from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response

from app.api_client import ApiError, api_client
from app.auth import Token
from app.templating import templates

router = APIRouter()


def render_fil(
    request: Request, reservation_id: int, token: str | None, status_code: int = 200, **contexte: Any
) -> Response:
    """Rend la page du fil de discussion d'une réservation."""
    # Le fil est lu en premier : c'est le backend qui dit si l'utilisateur est connecté (401),
    # s'il participe à la réservation (403) et si elle existe (404). Rien n'est décidé ici.
    messages = api_client.list_messages(token, reservation_id)
    # La réservation donne ses dates au titre et l'objet vers lequel revenir.
    reservation = api_client.get_reservation(token, reservation_id)
    return templates.TemplateResponse(
        request,
        "messages/fil.html",
        {"reservation": reservation, "messages": messages, **contexte},
        status_code=status_code,
    )


def _reservation_introuvable(request: Request, exc: ApiError) -> Response:
    """Page d'erreur avec le message du backend (« Réservation N introuvable »), plus précis
    que le message général du gestionnaire global."""
    return templates.TemplateResponse(
        request, "erreur.html", {"message": exc.messages()[0]}, status_code=404
    )


@router.get("/reservations/{reservation_id}/messages", response_class=HTMLResponse)
def fil(request: Request, reservation_id: int, token: Token) -> Response:
    """Page du fil de discussion d'une réservation, pour son emprunteur et son prêteur."""
    try:
        return render_fil(request, reservation_id, token)
    except ApiError as exc:
        if exc.status_code != 404:
            raise  # 401 (connexion), 403 (ni emprunteur ni prêteur)... : gestionnaire global
        return _reservation_introuvable(request, exc)


@router.post("/reservations/{reservation_id}/messages")
def envoyer_un_message(
    request: Request,
    reservation_id: int,
    token: Token,
    # Reçu en texte, avec un défaut : un formulaire envoyé vide doit arriver jusqu'au backend,
    # c'est lui qui le refuse avec son message.
    contenu: Annotated[str, Form()] = "",
) -> Response:
    """Envoie un message : 303 vers le fil, ou fil réaffiché en 422 avec le message du backend
    et la saisie conservée."""
    try:
        # Ni auteur ni transformation du texte : le backend déduit l'auteur du jeton et compte
        # les caractères tels qu'ils ont été saisis.
        api_client.create_message(token, reservation_id, contenu)
    except ApiError as exc:
        if exc.status_code == 404:
            return _reservation_introuvable(request, exc)
        if exc.status_code != 422:
            raise  # 401 (connexion), 403 (ni emprunteur ni prêteur)... : gestionnaire global
        return render_fil(
            request,
            reservation_id,
            token,
            status_code=422,
            erreurs=exc.messages(),
            saisie=contenu,
        )
    # 303 : le navigateur refait un GET, recharger la page ne renvoie pas le message.
    return RedirectResponse(f"/reservations/{reservation_id}/messages", status_code=303)
