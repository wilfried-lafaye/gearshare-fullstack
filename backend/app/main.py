from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.core.exceptions import (
    AccesRefuse,
    ConflitMetier,
    DomainError,
    EmailDejaUtilise,
    RessourceIntrouvable,
)
from app.routers import auth, avis, items, messages, reservations

app = FastAPI(title="GearShare API", version="0.1.0")
app.include_router(auth.router)
app.include_router(items.router)
app.include_router(reservations.router)  # ajoute les routes à l'app et à /docs
app.include_router(avis.router)
app.include_router(messages.router)

STATUS_PAR_EXCEPTION: dict[type[DomainError], int] = {
    RessourceIntrouvable: 404,
    ConflitMetier: 409,
    EmailDejaUtilise: 409,
    AccesRefuse: 403,
}


# Un seul endroit fait la correspondance exception métier -> code HTTP : les codes restent
# cohérents dans toute l'API, sans répéter un try/except dans chaque route.
@app.exception_handler(DomainError)
def handle_domain_error(request: Request, exc: DomainError) -> JSONResponse:
    """Traduit une exception métier en réponse JSON `{"detail": ...}`."""
    status = STATUS_PAR_EXCEPTION.get(type(exc), 400)
    return JSONResponse(status_code=status, content={"detail": exc.message})


@app.get("/health", tags=["monitoring"])
def health() -> dict[str, str]:
    """Vérifie que l'API répond."""
    return {"status": "ok"}
