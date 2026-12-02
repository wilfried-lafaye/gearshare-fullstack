# GearShare

Plateforme de prêt de matériel entre étudiants. Deux applications FastAPI et une base PostgreSQL,
lancées par Docker Compose.

## Arborescence

```text
backend/app/
  routers/        routes HTTP, aucune règle métier
  services/       règles métier, lèvent les exceptions de core/exceptions.py
  repositories/   requêtes SQLAlchemy, flush() seulement
  models/         tables SQLAlchemy 2.0
  schemas/        schémas Pydantic d'entrée et de sortie
  api/deps.py     dépendances (session et son commit, services, CurrentUser)
  core/           config, sécurité, exceptions
backend/alembic/versions/   migrations
backend/tests/              tests pytest, sur la base gearshare_test
frontend/app/               pages Jinja2, parle au backend par api_client.py uniquement
docs/features/<nom>/        fiche.md et plan.md de chaque feature
docs/templates/             modèles de fiche et de plan
```

## Commandes

```bash
docker compose up --build
docker compose run --rm backend pytest
docker compose run --rm backend pytest -k <mot>
docker compose run --rm backend alembic revision --autogenerate -m "<message>"
docker compose run --rm backend alembic upgrade head
docker compose run --rm backend alembic downgrade -1
```

Backend sur http://localhost:8000 (`/docs`), frontend sur http://localhost:8080.

## Conventions

- Une règle métier se vérifie dans un service, jamais dans un router ni dans le frontend.
- La validation de forme (bornes, longueurs, champs inconnus) se fait dans les schémas Pydantic,
  avec `extra="forbid"` sur les schémas d'entrée.
- Un service lève une exception métier. La correspondance vers le code HTTP est dans
  `STATUS_PAR_EXCEPTION` de `backend/app/main.py`, pas de `HTTPException` dans les services.
- Codes : `401` non connecté, `403` connecté sans le droit, `404` ressource absente, `409` règle
  métier ou doublon, `422` donnée invalide.
- Une règle qui peut être garantie par la base l'est aussi (`UNIQUE`, `CHECK`, clé étrangère),
  avec une contrainte nommée. Les noms suivent `NAMING_CONVENTION` de `models/base.py`.
- Tout changement de schéma passe par une nouvelle migration Alembic avec son `downgrade`.
- Les tests d'une feature se nomment `test_ac_<story>_<critère>_<description>`, par exemple
  `test_ac_02_3_avis_en_double_renvoie_409`. Un test par critère d'acceptation.
- Les tests utilisent les fixtures de `tests/conftest.py` (`client`, `client_alice`, `client_bob`,
  `client_carol`, `item_velo`).
- Code, commentaires et messages d'erreur en français. Annotations de type partout.

## Interdits

- Pas de secret dans le code ni dans un fichier versionné. Ne pas lire ni afficher `.env`.
- Ne jamais modifier une migration déjà appliquée : en écrire une nouvelle.
- Ne jamais lire l'identité (`owner_id`, `borrower_id`, auteur) dans le corps d'une requête : elle
  vient du jeton, par `CurrentUser`.
- Ne pas faire vérifier un jeton par le frontend : il le transmet seulement.
- Ne pas modifier un fichier hors de l'étape du plan en cours sans le signaler.
- Ne pas affaiblir ou supprimer un test pour le faire passer.
