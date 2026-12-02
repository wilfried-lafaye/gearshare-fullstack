from typing import Annotated, Any

from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response

from app.api_client import ApiError, api_client
from app.auth import Token
from app.templating import templates

router = APIRouter()


@router.get("/items", response_class=HTMLResponse)
def list_items(request: Request) -> Response:
    """Page « liste du matériel »."""
    items = api_client.list_items()
    return templates.TemplateResponse(request, "items/list.html", {"items": items})


# Déclarée avant /items/{item_id}, sinon "new" serait lu comme un item_id (422).
@router.get("/items/new", response_class=HTMLResponse)
def new_item_form(request: Request) -> Response:
    """Affiche le formulaire de création d'un item."""
    return templates.TemplateResponse(request, "items/form.html", {})


def render_detail(
    request: Request, item_id: int, token: str | None, status_code: int = 200, **contexte: Any
) -> Response:
    """Rend la page de détail d'un item avec ses réservations (partagée avec le router reservations)."""
    item = api_client.get_item(item_id)
    # L'item est public, les réservations non : sans cookie on ne les demande pas, pour que
    # la page reste lisible par un visiteur. Avec un cookie, c'est le backend qui tranche (401).
    reservations = api_client.list_reservations(token, item_id) if token else []
    return templates.TemplateResponse(
        request,
        "items/detail.html",
        {"item": item, "reservations": reservations, **contexte},
        status_code=status_code,
    )


@router.get("/items/{item_id}", response_class=HTMLResponse)
def item_detail(request: Request, item_id: int, token: Token) -> Response:
    """Page de détail d'un item, avec ses réservations si l'utilisateur est connecté."""
    return render_detail(request, item_id, token)


@router.post("/items")
def create_item(
    request: Request,
    token: Token,
    titre: Annotated[str, Form()],
    tarif_jour: Annotated[float, Form()],
    description: Annotated[str, Form()] = "",
    # Une case décochée n'envoie rien : sans défaut, FastAPI répondrait 422.
    disponible: Annotated[bool, Form()] = False,
) -> Response:
    """Reçoit le formulaire de création : 303 vers le détail, ou formulaire réaffiché en 422."""
    # Pas de owner_id : le backend déduit le propriétaire du jeton.
    data = {
        "titre": titre,
        # Un champ vide arrive en "" : on le transmet comme une absence de description.
        "description": description or None,
        "tarif_jour": tarif_jour,
        "disponible": disponible,
    }
    try:
        item = api_client.create_item(token, data)
    except ApiError as exc:
        if exc.status_code != 422:
            raise  # 401, 503, etc. : le gestionnaire global s'en charge
        return templates.TemplateResponse(
            request,
            "items/form.html",
            {
                "erreurs": exc.messages(),
                "saisie": {
                    "titre": titre,
                    "description": description,
                    "tarif_jour": tarif_jour,
                    "disponible": disponible,
                },
            },
            status_code=422,
        )
    # 303 : le navigateur refait un GET, recharger la page ne recrée pas l'item.
    return RedirectResponse(f"/items/{item['id']}", status_code=303)
