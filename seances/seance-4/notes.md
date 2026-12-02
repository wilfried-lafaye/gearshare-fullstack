# Séance 4 : notes

Deux TP : un frontend FastAPI qui sert du HTML (TP 1), puis un backend en couches sur PostgreSQL (TP 2).

## TP 1 : le frontend

Frontière : **le frontend ne parle au backend que par l'API REST, via un seul module, `api_client.py` ; il ne contient ni SQL, ni règle métier, ni `httpx` ailleurs.**

- Adresse du backend : **`API_BASE_URL` dans l'environnement ; dans le conteneur du frontend, `localhost` désigne le frontend lui-même (essayé : `ApiError` 503).**
- Erreurs : **toute `ApiError` non traitée par une route est rendue par un gestionnaire global (404, 503), jamais une stack trace.**
- Formulaires : **Post/Redirect/Get : un `303` après le `POST`, donc recharger la page ne recrée rien.**
- Pièges rencontrés : **une case décochée n'envoie rien (défaut `False`), `/items/new` doit être déclarée avant `/items/{item_id}`.**
- XSS : **Jinja2 échappe `{{ ... }}` ; un titre `<b>…</b>` s'affiche en texte (pas de `|safe`).**
- Arrêt du backend : **page « service indisponible » en 503 ; les données en mémoire disparaissaient au redémarrage.**

## TP 2 : le backend sur PostgreSQL

- Architecture : **routers, services (règles métier), repositories (requêtes), models, schemas ; les exceptions métier sont traduites en codes HTTP à un seul endroit.**
- Migrations : **Alembic, une migration `schema_initial` relue, `downgrade()` testé ; appliquée au démarrage par un service Compose `migrate` (choix justifié dans `docs/choix-migrations.md`).**
- N+1 sur `GET /items` : **22 requêtes `SELECT` avant, 2 après `selectinload(Item.owner)`.**
- Persistance : **après `docker compose restart`, les items et les réservations sont toujours là.**
- Démarrage depuis zéro : **`docker compose down -v` puis un seul `up --build` suffit.**

## Changements de contrat

Le contrat de l'API a changé (propriétaire et emprunteur obligatoires, `PATCH` pour l'annulation, plus de `PUT`). Conséquences sur le frontend et sur les tests : voir `docs/review-migrations.md`.

## Tests

Suite de la séance 2 réparée : **29 tests sur une base `gearshare_test`, chaque test dans une transaction annulée ; un garde-fou refuse de tourner si la base de test est absente ou identique à la base de développement.**

## Limites connues

- `owner_id` et `borrower_id` sont fixés à 1 par le frontend (`# TODO séance 5`) : l'utilisateur connecté les remplacera.
- L'utilisateur de démonstration est inséré à la main après un `down -v`.
- Base en PostgreSQL 16 (la stack indique 17).
