from urllib.parse import urlencode

from fastapi import FastAPI, Request
from fastapi.responses import RedirectResponse, Response
from fastapi.staticfiles import StaticFiles

from app.api_client import ApiError
from app.auth import COOKIE_JETON
from app.routers import auth, avis, items, messages, reservations
from app.templating import BASE_DIR, templates

app = FastAPI(title="GearShare — frontend")
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")
app.include_router(auth.router)
app.include_router(items.router)
app.include_router(reservations.router)
app.include_router(avis.router)
app.include_router(messages.router)


@app.get("/")
def accueil() -> RedirectResponse:
    """Redirige l'accueil vers la liste du matériel."""
    return RedirectResponse(url="/items")


@app.exception_handler(ApiError)
def api_error_page(request: Request, exc: ApiError) -> Response:
    """Traite toute `ApiError` non traitée par une route : connexion sur 401, page d'erreur sinon."""
    # 401 : pas de cookie, jeton expiré, trafiqué ou compte supprimé. Le backend a tranché,
    # on nettoie le cookie et on renvoie vers la connexion.
    if exc.status_code == 401:
        cible = "/connexion"
        if request.method == "GET":
            # Pour revenir sur la page demandée une fois connecté.
            cible += "?" + urlencode({"suivant": request.url.path})
        response = RedirectResponse(cible, status_code=303)
        response.delete_cookie(COOKIE_JETON)
        return response
    messages = {
        # 403 : l'utilisateur est bien connecté, il n'a simplement pas le droit. On ne le déconnecte pas.
        403: "Vous n'avez pas le droit de faire cette action.",
        404: "Cette page n'existe pas ou plus.",
        503: "Le service est momentanément indisponible. Réessayez dans un instant.",
    }
    message = messages.get(exc.status_code, "Une erreur est survenue.")
    return templates.TemplateResponse(
        request, "erreur.html", {"message": message}, status_code=exc.status_code
    )
