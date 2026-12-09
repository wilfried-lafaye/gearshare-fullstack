from typing import Annotated

from fastapi import APIRouter, Form, Request
from fastapi.responses import RedirectResponse, Response

from app.api_client import ApiError, api_client
from app.auth import Token
from app.routers.items import render_detail

router = APIRouter()


@router.post("/reservations/{reservation_id}/avis")
def laisser_un_avis(
    request: Request,
    reservation_id: int,
    token: Token,
    item_id: Annotated[int, Form()],
    # Reçus en texte, avec un défaut : un formulaire envoyé sans note doit arriver jusqu'au
    # backend, c'est lui qui le refuse avec son message.
    note: Annotated[str, Form()] = "",
    commentaire: Annotated[str, Form()] = "",
) -> Response:
    """Dépose un avis : 303 vers l'item, ou page de détail avec le message du backend et la
    saisie conservée en 404/409/422."""
    # Un formulaire HTML n'envoie que du texte, et l'API refuse la note "4" : on la convertit
    # si elle n'a que des chiffres. Sinon elle part telle quelle, le backend répondra 422.
    note_envoyee: int | str = int(note) if note.isascii() and note.isdigit() else note
    try:
        # Ni auteur ni prêteur : le backend les déduit du jeton et de l'emprunt.
        # Un commentaire vide est transmis comme une absence de commentaire.
        api_client.create_avis(token, reservation_id, note_envoyee, commentaire or None)
    except ApiError as exc:
        if exc.status_code not in (404, 409, 422):
            raise  # 401 (connexion), 403 (pas l'emprunteur)... : gestionnaire global
        return render_detail(
            request,
            item_id,
            token,
            status_code=exc.status_code,
            erreurs=exc.messages(),
            saisie_avis={
                "reservation_id": reservation_id,
                "note": note,
                "commentaire": commentaire,
            },
        )
    return RedirectResponse(f"/items/{item_id}?avis=ok", status_code=303)
