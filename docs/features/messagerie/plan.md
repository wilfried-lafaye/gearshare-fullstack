# Plan d'implémentation — Messagerie : fil de discussion par réservation

**Fiche** : [fiche.md](fiche.md)
**Statut** : validé

## 1. Rappel du périmètre

- Couvert : US-01 (écrire), US-02 (lire), US-03 (accéder au fil depuis la réservation), précédées des prérequis de la section 6.1 de la fiche.
- Hors plan : tout le « hors périmètre » de la section 5 de la fiche, la V2 et le backlog de la section 8. Les questions ouvertes de la section 9 de la fiche ne sont pas traitées.

## 2. Décisions retenues

### Décisions de la fiche (section 7, toutes en option A)

1. Le fil s'ouvre par un lien à côté de chaque réservation, sur la fiche de l'objet. Pas de page « Mes réservations ».
2. Le frontend reconnaît les réservations de l'utilisateur connecté par un champ calculé « je participe », ajouté à chaque réservation renvoyée, d'après le jeton. Pas de nouvelle route.
3. Une seule table de messages, rattachée à la réservation. Pas de table de fils.
4. Messages du plus ancien au plus récent, formulaire en bas.
5. Le `403` d'un tiers passe avant le `422` : le droit est vérifié dans une dépendance, avant la validation du corps.
6. Un message fait uniquement d'espaces est affiché tel quel, sans mention.

### Sort des trois prérequis de la section 6.1

- **Prérequis 1** (le frontend ne sait pas qu'une réservation est la mienne) : étape 2, champ `je_participe`.
- **Prérequis 2** (aucune page « mes réservations ») : fermé par la décision 1, rien à coder.
- **Prérequis 3** (aucune fixture de réservation annulée) : étape 1.

### État de l'existant vérifié dans le code

- Dernière migration : `backend/alembic/versions/7a1135dffcdd_table_avis.py` (révision `7a1135dffcdd`, qui suit `9f4c3a297376`). La nouvelle migration aura `down_revision = '7a1135dffcdd'`.
- `ReservationService` : `get`, `list_terminees_de`, `list`, `create`, `cancel`, `close`. Le test du participant n'est écrit que dans `cancel` (`borrower_id` ou `item.owner_id`).
- `ReservationRead` : `id`, `item_id`, `date_debut`, `date_fin`, `statut`, par `from_attributes`. Cinq routes le renvoient : `POST /reservations`, `GET /reservations`, `GET /reservations/{id}`, `PATCH /reservations/{id}`, `POST /reservations/{id}/cloture`. Toutes exigent déjà un jeton.
- `frontend/app/api_client.py` : aucune méthode ne lit une réservation seule. `list_reservations` demande `limit=100`.
- `frontend/app/templates/items/detail.html` : le tableau des réservations n'est rendu qu'avec un cookie ; sa dernière colonne ne contient quelque chose que pour une réservation active.
- Le frontend n'a aucun test (ni dossier `frontend/tests`, ni pytest dans `frontend/requirements.txt`).
- `backend/tests/conftest.py` : `reservation_active` et `emprunt_termine` existent, pas de réservation annulée. `test_avis.py` et `test_cloture.py` annulent en ligne dans le test.
- `STATUS_PAR_EXCEPTION` contient déjà `RessourceIntrouvable` (404) et `AccesRefuse` (403) : rien à y ajouter.

### Décisions techniques du plan

- **Routes** : `GET /reservations/{reservation_id}/messages` (`200`, liste de `MessageRead`) et `POST /reservations/{reservation_id}/messages` (`201`, un `MessageRead`). Router `messages` sans préfixe, comme `avis`.
- **Table `messages`** :

  | Colonne | Type | Contrainte |
  |---|---|---|
  | `id` | entier, identité | `pk_messages` |
  | `reservation_id` | entier, non nul | `fk_messages_reservation` (`ON DELETE CASCADE`), `idx_messages_reservation_id` |
  | `auteur_id` | entier, non nul | `fk_messages_auteur` (`ON DELETE RESTRICT`) |
  | `contenu` | `TEXT`, non nul | `ck_messages_contenu_longueur` : `char_length(contenu) BETWEEN 1 AND 2000` |
  | `created_at` | horodatage avec fuseau, non nul | défaut `now()` |

  Pas de contrainte d'unicité (AC-01.12). La règle « l'auteur est un participant » n'a pas de `CHECK` (elle traverse `reservations` et `items`) : elle n'est garantie que par le service.
- **Cascade côté ORM** : relation `Reservation.messages` avec `cascade="all, delete-orphan"` et `passive_deletes=True`. Sans la cascade, SQLAlchemy mettrait `messages.reservation_id` à `NULL` à la suppression d'un objet et celle-ci échouerait (même raison que pour `Reservation.avis`).
- **Test du participant partagé** : méthode `Reservation.a_pour_participant(user_id: int) -> bool` dans `backend/app/models/reservation.py`, à côté de la propriété `avis_laisse`. `ReservationService.cancel` l'appelle au lieu de ses deux comparaisons, sans changer de message ni de comportement. Le service de messagerie et le calcul de `je_participe` l'appellent aussi.
- **Champ `je_participe`** : booléen obligatoire de `ReservationRead`. Il dépend du jeton, `from_attributes` ne peut donc pas le lire sur l'objet. Les cinq routes passent par une seule fonction du router, `_vers_lecture(reservation, current_user) -> ReservationRead`. `EmpruntTermineRead` n'est pas modifié. `ReservationRepository.find` charge les objets par `selectinload(Reservation.item)`, pour éviter une requête par réservation.
- **Service** : `MessageService(messages: MessageRepository, reservations: ReservationRepository)` dans `backend/app/services/message.py`.
  - `verifier_acces(reservation_id: int, *, user_id: int) -> Reservation` : `RessourceIntrouvable` (« Réservation {id} introuvable »), puis `AccesRefuse` (« Seuls l'emprunteur et le prêteur de cette réservation ont accès à son fil »).
  - `lire_fil(reservation_id: int, *, user_id: int) -> list[Message]`.
  - `create(reservation_id: int, data: MessageCreate, *, auteur_id: int) -> Message`.
  - `lire_fil` et `create` appellent eux-mêmes `verifier_acces` : le contrôle est dans le service, à la lecture comme à l'écriture. Aucune règle sur le statut.
- **`403` avant `422`** : dépendance `verifier_acces_au_fil` dans `backend/app/api/deps.py` (`reservation_id` du chemin, `CurrentUser`, `MessageServiceDep`), qui appelle `service.verifier_acces`. Déclarée sur la route `POST` par `dependencies=[Depends(verifier_acces_au_fil)]`. Ordre obtenu : `401` → `404` → `403` → `422`. La règle reste dans le service, la dépendance ne fait que l'appeler plus tôt. Verrouillé par un test dédié (étape 4).
  - **Limite connue** : un corps qui n'est pas du JSON lisible est refusé en `422` par FastAPI avant toute dépendance. C'est déjà vrai de toutes les routes du projet. À constater à l'étape 4, sans le corriger.
- **Schémas** (`backend/app/schemas/message.py`) :
  - `MessageCreate` : `extra="forbid"`, un seul champ `contenu: str`. Un validateur lève `ValueError("Un message fait de 1 à 2000 caractères")` pour un contenu absent, `null`, vide ou de plus de 2000 caractères (`mode="before"` pour l'absence, comme la note des avis). Aucun `strip` : un espace seul passe (AC-01.11). Ni auteur ni réservation dans le corps.
  - `MessageRead` : `id`, `contenu`, `created_at`, `auteur` (`OwnerRead`, donc sans e-mail).
- **Tri** : `created_at ASC, id ASC`. L'`id` départage deux messages créés dans la même transaction (cas des tests).
- **Auteurs chargés en une requête** : `MessageRepository.find_par_reservation` utilise `selectinload(Message.auteur)`.
- **Frontend** :
  - Page du fil : `GET /reservations/{reservation_id}/messages`, template `frontend/app/templates/messages/fil.html`, router `frontend/app/routers/messages.py`.
  - Envoi : `POST /reservations/{reservation_id}/messages`, `303` vers la page du fil.
  - Trois méthodes dans `api_client.py` et non deux comme l'annonce la fiche : `list_messages`, `create_message`, et `get_reservation` (route backend existante), qui donne à la page les dates de la réservation et l'objet vers lequel revenir.
  - La page appelle `list_messages` en premier : c'est le backend qui répond `401`, `403` ou `404`. `401` et `403` vont au gestionnaire global. `404` : `erreur.html` avec le message du backend (« Réservation N introuvable »).
  - `422` à l'envoi : la page du fil est réaffichée en `422`, message à côté du formulaire, saisie conservée. Le champ n'a ni `required` ni `maxlength`, pour que le refus du backend reste visible (même choix que pour les avis).
  - Contenu affiché par `{{ }}`, jamais `|safe`. Une règle CSS `white-space: pre-wrap` garde les espaces et les retours à la ligne.
  - Date d'envoi affichée comme pour les avis : `created_at[:10]` (voir question 3).
  - Le lien « Discussion » est affiché si `reservation.je_participe`, quel que soit le statut. C'est de l'affichage seulement : le backend refuse de toute façon.
- **Fichiers de test** : `backend/tests/test_messagerie.py` (critères) et `backend/tests/test_messagerie_modele.py` (contraintes en base, cascade). Les tests sans critère ne portent pas le préfixe `test_ac_`.
- **Collision de noms avec la feature avis** : `test_avis.py` contient déjà des `test_ac_01_*`, `test_ac_02_*`, `test_ac_03_*`. Les vérifications filtrent donc aussi sur le fichier : `-k "test_messagerie and ac_01"`.
- **Critères d'affichage** : comme pour les avis, chaque critère a un test backend qui vérifie la donnée derrière l'écran, et l'affichage est vérifié en recette (section 6). Choix repris du plan des avis sans avoir été confirmé ici : voir question 1.

### Constats hors périmètre

- Le bouton « Annuler » de `items/detail.html` est affiché à tout utilisateur connecté sur chaque réservation active, y compris à un tiers (le backend refuse en `403`). `je_participe` permettrait de le masquer. Ce plan n'y touche pas.
- Au-delà de 100 réservations sur un objet, les suivantes ne sont pas listées, donc sans lien vers leur fil (limite déjà acceptée dans le plan des avis).

## 3. Étapes

### Étape 1 — Prérequis : fixture de réservation annulée

- **Objectif** : les tests disposent d'une réservation annulée.
- **Fichiers touchés** : `backend/tests/conftest.py`, `backend/tests/test_reservations.py`.
- **Changements** :
  - Fixture `reservation_annulee(client_bob, reservation_active)` : Bob annule sa réservation par `PATCH /reservations/{id}` avec `{"statut": "annulee"}`, la fixture vérifie le `200` et renvoie le corps. Construite sur `reservation_active`, comme `emprunt_termine` : un même test ne peut pas demander les deux à la fois.
  - Les tests existants qui annulent en ligne ne sont pas modifiés.
- **Tests à écrire** : `test_fixture_reservation_annulee_est_annulee` (statut `annulee` dans la fixture et à la relecture).
- **Critères couverts** : aucun directement. Sert AC-01.4 et AC-03.1.
- **Vérification** :

```bash
docker compose run --rm backend pytest -k "fixture_reservation_annulee"
docker compose run --rm backend pytest
```

Le nombre de tests réussis doit être celui d'avant l'étape, plus un.

### Étape 2 — Prérequis : « je participe » sur les réservations (backend, US-03)

- **Objectif** : chaque réservation renvoyée par l'API dit si l'utilisateur du jeton en est l'emprunteur ou le prêteur.
- **Fichiers touchés** : `backend/app/models/reservation.py`, `backend/app/services/reservation.py`, `backend/app/repositories/reservation.py`, `backend/app/schemas/reservation.py`, `backend/app/routers/reservations.py`, `backend/tests/test_messagerie.py` (nouveau).
- **Changements** :
  - `Reservation.a_pour_participant(user_id: int) -> bool`.
  - `ReservationService.cancel` appelle cette méthode. Message d'erreur, ordre des vérifications et codes inchangés.
  - `ReservationRead.je_participe: bool`.
  - `_vers_lecture(reservation, current_user)` dans le router, utilisée par les cinq routes. `get_reservation` et `list_reservations` reçoivent `CurrentUser` en paramètre.
  - `ReservationRepository.find` : `selectinload(Reservation.item)`.
  - Aucun changement de base, aucune migration.
- **Tests à écrire** :
  - `test_ac_03_1_emprunteur_voit_je_participe_vrai_sur_sa_reservation` : paramétré sur les trois fixtures (`request.getfixturevalue`). Bob lit `GET /reservations?item_id=` : vrai.
  - `test_ac_03_2_preteur_voit_je_participe_vrai_sur_chaque_reservation_de_son_objet` : Bob et Carol ont chacun réservé le vélo, Alice lit la liste : vrai sur les deux.
  - `test_ac_03_3_tiers_voit_je_participe_faux_sur_la_reservation_d_un_autre` : Carol lit la liste et `GET /reservations/{id}` : faux.
  - `test_ac_03_4_anonyme_ne_recoit_aucune_reservation_renvoie_401` : `GET /reservations` sans jeton renvoie `401`, et `GET /items/{id}` ne contient aucune réservation.
  - `test_je_participe_present_dans_toutes_les_reponses_de_reservation` : création, lecture, annulation et clôture renvoient le champ.
- **Critères couverts** : AC-03.1 à AC-03.4 (côté API).
- **Vérification** :

```bash
docker compose run --rm backend pytest -k "test_messagerie and (ac_03 or je_participe)"
docker compose run --rm backend pytest
```

Aucun test existant n'est modifié : la suite complète prouve que `cancel` et les réponses existantes n'ont pas changé.

### Étape 3 — Table des messages (modèle et migration)

- **Objectif** : la table `messages` existe, avec ses contraintes nommées et son `downgrade`.
- **Fichiers touchés** : `backend/app/models/message.py` (nouveau), `backend/app/models/__init__.py`, `backend/app/models/reservation.py` (relation `messages`), `backend/alembic/versions/<révision>_table_messages.py` (nouveau), `backend/tests/test_messagerie_modele.py` (nouveau).
- **Changements** :
  - Modèle `Message` selon la section 2, relations `reservation` et `auteur`.
  - `Reservation.messages` avec `cascade="all, delete-orphan"` et `passive_deletes=True`.
  - `Message` importé et exporté dans `models/__init__.py` (sinon l'autogénération ne voit pas la table).
  - Migration autogénérée puis relue : `down_revision = '7a1135dffcdd'`, noms des contraintes, `ondelete`, index, et un `downgrade` qui supprime l'index puis la table. Les migrations existantes ne sont pas touchées.
- **Tests à écrire** (fixture `db`, objets créés par l'ORM) :
  - `test_message_hors_bornes_refuse_par_la_base` : paramétré (vide, 2001 caractères), `IntegrityError` sur `ck_messages_contenu_longueur`.
  - `test_message_de_1_et_de_2000_caracteres_accepte_par_la_base`.
  - `test_deux_messages_identiques_acceptes_par_la_base`.
  - `test_supprimer_un_objet_supprime_ses_reservations_et_leurs_messages`.
- **Critères couverts** : aucun directement. Filet en base de AC-01.8, AC-01.9, AC-01.10 et AC-01.12.
- **Vérification** : pytest crée ses tables par `create_all`, il ne prouve pas la migration. Elle se prouve par un aller-retour, puis par `alembic check`.

```bash
docker compose run --rm backend alembic revision --autogenerate -m "table messages"
docker compose run --rm backend alembic upgrade head
docker compose run --rm backend alembic downgrade -1
docker compose run --rm backend alembic upgrade head
docker compose run --rm backend alembic check
docker compose run --rm backend pytest -k "messagerie_modele"
docker compose run --rm backend pytest
```

### Étape 4 — Écrire un message (backend, US-01)

- **Objectif** : l'emprunteur et le prêteur d'une réservation peuvent y écrire, quel que soit son statut ; personne d'autre.
- **Fichiers touchés** : `backend/app/schemas/message.py` (nouveau), `backend/app/repositories/message.py` (nouveau), `backend/app/services/message.py` (nouveau), `backend/app/routers/messages.py` (nouveau), `backend/app/api/deps.py`, `backend/app/main.py` (`include_router` seulement), `backend/tests/test_messagerie.py`, `backend/tests/test_autorisations.py` (ligne « Écrire dans un fil » ajoutée à la matrice du docstring, aucun test modifié).
- **Changements** :
  - `MessageCreate` et `MessageRead`.
  - `MessageRepository.add` (`flush` puis `refresh`, pas de commit).
  - `MessageService.verifier_acces` et `MessageService.create`. L'auteur est `auteur_id`, reçu de la route, jamais du corps.
  - `get_message_service`, `MessageServiceDep` et `verifier_acces_au_fil` dans `deps.py`.
  - Route `POST /reservations/{reservation_id}/messages`, `status_code=201`, `response_model=MessageRead`, `dependencies=[Depends(verifier_acces_au_fil)]`, identité par `CurrentUser`, `reservation_id: int = Path(ge=1)`.
- **Tests à écrire** (la route de lecture n'existe pas encore : l'état du fil est lu en base par la fixture `db`) :
  - `test_ac_01_1_emprunteur_envoie_un_message_renvoie_201_avec_auteur_et_date`
  - `test_ac_01_2_preteur_ouvre_la_discussion_renvoie_201`
  - `test_ac_01_3_message_sur_une_reservation_terminee_renvoie_201` (Bob puis Alice)
  - `test_ac_01_4_message_sur_une_reservation_annulee_renvoie_201` (Bob puis Alice)
  - `test_ac_01_5_anonyme_ne_peut_pas_ecrire_renvoie_401`
  - `test_ac_01_6_tiers_ne_peut_pas_ecrire_renvoie_403` (fil en base inchangé)
  - `test_ac_01_6_tiers_avec_message_invalide_renvoie_403_et_non_422` : paramétré (vide, 2001 caractères, champ inconnu, corps `{}`). C'est le test de la décision 5.
  - `test_ac_01_7_message_sur_une_reservation_absente_renvoie_404`
  - `test_ac_01_8_message_vide_renvoie_422` : paramétré (`""`, champ absent, `null`)
  - `test_ac_01_9_message_de_2001_caracteres_renvoie_422`
  - `test_ac_01_10_messages_de_1_et_de_2000_caracteres_renvoient_201`
  - `test_ac_01_11_message_d_un_seul_espace_renvoie_201` (contenu `" "` sans retrait)
  - `test_ac_01_12_meme_message_envoye_deux_fois_donne_deux_messages`
  - `test_ac_01_13_auteur_dans_le_corps_renvoie_422` : `{"contenu": "...", "auteur_id": <id d'Alice>}`, aucun message en base.
- **Critères couverts** : AC-01.1 à AC-01.13 (côté API).
- **Vérification** :

```bash
docker compose run --rm backend pytest -k "test_messagerie and ac_01"
docker compose run --rm backend pytest
```

### Étape 5 — Lire le fil (backend, US-02)

- **Objectif** : l'emprunteur et le prêteur lisent tous les messages de leur réservation, du plus ancien au plus récent ; personne d'autre.
- **Fichiers touchés** : `backend/app/repositories/message.py`, `backend/app/services/message.py`, `backend/app/routers/messages.py`, `backend/tests/test_messagerie.py`, `backend/tests/test_autorisations.py` (ligne « Lire un fil » ajoutée à la matrice).
- **Changements** :
  - `MessageRepository.find_par_reservation(reservation_id)` : tri et `selectinload`.
  - `MessageService.lire_fil` : `verifier_acces`, puis la liste.
  - Route `GET /reservations/{reservation_id}/messages`, `response_model=list[MessageRead]`, identité par `CurrentUser`. Pas de pagination.
- **Tests à écrire** :
  - `test_ac_02_1_emprunteur_lit_tous_les_messages_du_plus_ancien_au_plus_recent`
  - `test_ac_02_2_preteur_lit_les_memes_messages_dans_le_meme_ordre`
  - `test_ac_02_3_fil_sans_message_renvoie_une_liste_vide`
  - `test_ac_02_4_messages_toujours_lisibles_apres_cloture_ou_annulation` (paramétré)
  - `test_ac_02_5_anonyme_ne_peut_pas_lire_renvoie_401`
  - `test_ac_02_6_tiers_ne_peut_pas_lire_renvoie_403_sans_message_ni_nombre`
  - `test_ac_02_7_fil_d_une_reservation_absente_renvoie_404`
  - `test_ac_02_8_fil_limite_aux_messages_de_sa_reservation`
  - `test_ac_02_9_aucun_email_dans_le_fil` (ni clé `email` ni `@`, en lecture et à l'envoi)
  - `test_ac_02_10_contenu_avec_balises_rendu_tel_quel` (le backend ne transforme rien ; l'échappement est fait à l'affichage, étape 6, vérifié en recette)
- **Critères couverts** : AC-02.1 à AC-02.10 (côté API).
- **Vérification** :

```bash
docker compose run --rm backend pytest -k "test_messagerie and ac_02"
docker compose run --rm backend pytest
```

### Étape 6 — Page du fil en lecture (frontend, US-02)

- **Objectif** : un participant ouvre la page du fil d'une réservation et y lit les messages.
- **Fichiers touchés** : `frontend/app/api_client.py`, `frontend/app/routers/messages.py` (nouveau), `frontend/app/main.py` (`include_router`), `frontend/app/templates/messages/fil.html` (nouveau), `frontend/app/static/style.css`.
- **Changements** :
  - `ApiClient.list_messages(token, reservation_id)` et `ApiClient.get_reservation(token, reservation_id)`.
  - Fonction `render_fil(request, reservation_id, token, status_code=200, **contexte)` : `list_messages` d'abord, puis `get_reservation`. Réutilisée par l'étape 7.
  - Route `GET /reservations/{reservation_id}/messages` : `404` rendu par `erreur.html` avec le message du backend, `401` et `403` laissés au gestionnaire global.
  - Template : titre avec les dates de la réservation, liste des messages (auteur, date, contenu par `{{ }}`), « Aucun message pour l'instant » si la liste est vide, lien « Retour à la fiche de l'objet ». Pas encore de formulaire.
  - CSS : `white-space: pre-wrap` sur le contenu d'un message.
- **Tests à écrire** : aucun (pas de tests frontend, voir question 1). Recette, points 3, 6, 8, 9 et 11.
- **Critères couverts** : AC-02.1 à AC-02.10, côté écran (le formulaire de AC-02.3 arrive à l'étape 7).
- **Vérification** : sans cookie, la page renvoie vers la connexion en gardant la destination.

```bash
docker compose up --build -d
curl -s -o /dev/null -w "%{http_code} %{redirect_url}\n" \
  http://localhost:8080/reservations/1/messages
# attendu : 303 http://localhost:8080/connexion?suivant=%2Freservations%2F1%2Fmessages
```

### Étape 7 — Formulaire d'envoi sur la page du fil (frontend, US-01)

- **Objectif** : un participant écrit un message depuis la page du fil et voit un refus à côté du formulaire, saisie conservée.
- **Fichiers touchés** : `frontend/app/api_client.py`, `frontend/app/routers/messages.py`, `frontend/app/templates/messages/fil.html`.
- **Changements** :
  - `ApiClient.create_message(token, reservation_id, contenu)` : corps `{"contenu": contenu}`, sans auteur.
  - Route `POST /reservations/{reservation_id}/messages` : champ `contenu` reçu en texte avec un défaut vide, transmis tel quel. `303` vers la page du fil. `422` : `render_fil` en `422` avec `erreurs` et `saisie`. `404` : `erreur.html`. `401` et `403` au gestionnaire global.
  - Template : sous la liste, formulaire avec un `textarea` nommé `contenu`, mention « 1 à 2000 caractères », sans `required` ni `maxlength`, bloc d'erreur juste au-dessus du champ, saisie remise dans le champ après un refus.
- **Tests à écrire** : aucun. Recette, points 3 à 5, 7, 10 et 12.
- **Critères couverts** : AC-01.1 à AC-01.13 et AC-02.3, côté écran.
- **Vérification** : sans cookie, l'envoi renvoie vers la connexion et rien n'est enregistré.

```bash
docker compose up --build -d
curl -s -o /dev/null -w "%{http_code} %{redirect_url}\n" \
  -X POST -d "contenu=bonjour" http://localhost:8080/reservations/1/messages
# attendu : 303 http://localhost:8080/connexion
```

### Étape 8 — Lien vers le fil sur la fiche d'un objet (frontend, US-03)

- **Objectif** : l'emprunteur et le prêteur trouvent le fil à côté de la réservation ; un tiers et un visiteur non.
- **Fichiers touchés** : `frontend/app/templates/items/detail.html`.
- **Changements** :
  - Dans la dernière colonne du tableau des réservations, hors du bloc réservé au statut `active` : lien « Discussion » vers `/reservations/{{ reservation.id }}/messages` si `reservation.je_participe`. Les boutons « Annuler » et « Clôturer le prêt » ne changent pas.
  - `render_detail` et `api_client.list_reservations` ne changent pas : le champ arrive déjà depuis l'étape 2.
- **Tests à écrire** : aucun. Recette, points 1, 2, 6 et 9.
- **Critères couverts** : AC-03.1 à AC-03.4, côté écran.
- **Vérification** : sans cookie, la fiche ne contient aucun lien vers un fil, puis recette complète.

```bash
docker compose up --build -d
curl -s http://localhost:8080/items/1 | grep -c "/messages"
# attendu : 0
docker compose run --rm backend pytest
```

## 4. Traçabilité critères → tests

Tous les tests sont dans `backend/tests/test_messagerie.py`. La colonne « Recette » renvoie au point de la section 6 qui vérifie l'affichage.

| Critère | Test | Étape | Recette |
|---|---|---|---|
| AC-01.1 | `test_ac_01_1_emprunteur_envoie_un_message_renvoie_201_avec_auteur_et_date` | 4 | 3 |
| AC-01.2 | `test_ac_01_2_preteur_ouvre_la_discussion_renvoie_201` | 4 | 7 |
| AC-01.3 | `test_ac_01_3_message_sur_une_reservation_terminee_renvoie_201` | 4 | 8 |
| AC-01.4 | `test_ac_01_4_message_sur_une_reservation_annulee_renvoie_201` | 4 | 8 |
| AC-01.5 | `test_ac_01_5_anonyme_ne_peut_pas_ecrire_renvoie_401` | 4 | 12 |
| AC-01.6 | `test_ac_01_6_tiers_ne_peut_pas_ecrire_renvoie_403`, `test_ac_01_6_tiers_avec_message_invalide_renvoie_403_et_non_422` | 4 |  |
| AC-01.7 | `test_ac_01_7_message_sur_une_reservation_absente_renvoie_404` | 4 |  |
| AC-01.8 | `test_ac_01_8_message_vide_renvoie_422` | 4 | 4 |
| AC-01.9 | `test_ac_01_9_message_de_2001_caracteres_renvoie_422` | 4 | 4 |
| AC-01.10 | `test_ac_01_10_messages_de_1_et_de_2000_caracteres_renvoient_201` | 4 | 5 |
| AC-01.11 | `test_ac_01_11_message_d_un_seul_espace_renvoie_201` | 4 | 5 |
| AC-01.12 | `test_ac_01_12_meme_message_envoye_deux_fois_donne_deux_messages` | 4 | 5 |
| AC-01.13 | `test_ac_01_13_auteur_dans_le_corps_renvoie_422` | 4 |  |
| AC-02.1 | `test_ac_02_1_emprunteur_lit_tous_les_messages_du_plus_ancien_au_plus_recent` | 5 | 7 |
| AC-02.2 | `test_ac_02_2_preteur_lit_les_memes_messages_dans_le_meme_ordre` | 5 | 7 |
| AC-02.3 | `test_ac_02_3_fil_sans_message_renvoie_une_liste_vide` | 5 | 3 |
| AC-02.4 | `test_ac_02_4_messages_toujours_lisibles_apres_cloture_ou_annulation` | 5 | 8 |
| AC-02.5 | `test_ac_02_5_anonyme_ne_peut_pas_lire_renvoie_401` | 5 | 11 |
| AC-02.6 | `test_ac_02_6_tiers_ne_peut_pas_lire_renvoie_403_sans_message_ni_nombre` | 5 | 9 |
| AC-02.7 | `test_ac_02_7_fil_d_une_reservation_absente_renvoie_404` | 5 | 13 |
| AC-02.8 | `test_ac_02_8_fil_limite_aux_messages_de_sa_reservation` | 5 | 14 |
| AC-02.9 | `test_ac_02_9_aucun_email_dans_le_fil` | 5 | 7 |
| AC-02.10 | `test_ac_02_10_contenu_avec_balises_rendu_tel_quel` | 5 | 10 |
| AC-03.1 | `test_ac_03_1_emprunteur_voit_je_participe_vrai_sur_sa_reservation` | 2 | 2 |
| AC-03.2 | `test_ac_03_2_preteur_voit_je_participe_vrai_sur_chaque_reservation_de_son_objet` | 2 | 6 |
| AC-03.3 | `test_ac_03_3_tiers_voit_je_participe_faux_sur_la_reservation_d_un_autre` | 2 | 9 |
| AC-03.4 | `test_ac_03_4_anonyme_ne_recoit_aucune_reservation_renvoie_401` | 2 | 1 |

Les refus sans point de recette (envoi par un tiers, envoi sur une réservation absente, auteur dans le corps) ne sont pas atteignables par les écrans : ils sont prouvés par leur test API seulement.

## 5. Migration et retour arrière

- **Réversible** : oui. `upgrade` crée la table `messages` et son index, `downgrade` les supprime. Aucune table existante modifiée, aucune donnée transformée.
- **Ce que `downgrade` détruit** : tous les messages, sans retour possible. `je_participe` est calculé à chaque réponse, sans trace en base.
- **Annuler la feature après livraison**, dans cet ordre :
  1. Sauvegarder les messages si on veut les garder (`pg_dump` de la seule table `messages`), à protéger comme la base : ils peuvent contenir des coordonnées personnelles.
  2. `docker compose run --rm backend alembic downgrade -1`, avec le code de la feature encore en place (sinon la révision inscrite en base n'est plus connue et le démarrage échoue).
  3. Annuler le merge (`git revert` du commit de merge), puis `docker compose up --build`. Frontend et backend sont à redéployer ensemble : le template de la fiche lit `je_participe`.

## 6. Recette manuelle

Préparation : `docker compose up --build`, trois comptes (Alice, Bob, Carol). Alice crée un vélo.

1. Sans connexion, ouvrir la fiche du vélo : aucun lien « Discussion », seulement l'invitation à se connecter pour voir les réservations.
2. Bob réserve le vélo. Sur la fiche, la ligne de sa réservation porte un lien « Discussion ».
3. Bob ouvre le fil : « Aucun message pour l'instant » et le formulaire. Il envoie « Je peux passer mardi à 18 h devant la BU ? » : le message apparaît avec « Bob » et la date du jour.
4. Bob envoie le formulaire vide, puis un texte de 2001 caractères : chaque fois la page revient avec « Un message fait de 1 à 2000 caractères » à côté du formulaire, la saisie de 2001 caractères est toujours dans le champ, et le fil n'a pas changé.
5. Bob envoie un texte de 2000 caractères, puis un seul espace, puis « ok » deux fois : quatre nouveaux messages, celui d'un espace paraît vide, « ok » figure deux fois.
6. Alice ouvre la fiche de son vélo : un lien « Discussion » sur la réservation de Bob. Carol réserve le vélo sur une autre période : Alice voit un lien sur chacune des deux réservations.
7. Alice ouvre le fil de la réservation de Bob : les mêmes messages que Bob, du plus ancien en haut au plus récent en bas. Elle répond : son message arrive en dernier, avec « Alice ». Chercher « @ » dans le code source de la page : aucune adresse e-mail. Refaire le parcours sur la réservation de Carol, dont le fil est vide : Alice écrit la première.
8. Alice clôture le prêt de Bob : le lien « Discussion » reste sur la ligne « Terminée », le fil montre toujours tous les messages, Bob et Alice peuvent encore y écrire. Carol annule sa réservation : même vérification sur la ligne « Annulée ».
9. Carol ouvre la fiche du vélo : aucun lien « Discussion » sur la réservation de Bob. Elle tape l'adresse du fil de Bob (`/reservations/<id>/messages`) : « Vous n'avez pas le droit de faire cette action. », aucun message, aucun nombre.
10. Bob envoie `<b>mardi</b>` puis `<script>alert(1)</script>` : Alice voit les deux textes tels quels, balises comprises, rien n'est en gras, aucune fenêtre ne s'ouvre.
11. Se déconnecter et ouvrir l'adresse du fil de Bob : redirection vers la connexion ; après connexion de Bob, retour sur le fil.
12. Fil ouvert dans un onglet, supprimer le cookie `access_token`, puis envoyer un message : redirection vers la connexion ; après reconnexion, le message n'est pas dans le fil.
13. Ouvrir `http://localhost:8080/reservations/999999/messages` en étant connecté : la page indique que la réservation est introuvable.
14. Bob réserve le vélo sur une troisième période et écrit dans ce nouveau fil : chaque fil ne montre que ses propres messages.
15. `docker compose run --rm backend pytest` : tous les tests passent, anciens compris.

## 7. Questions ouvertes pour l'auteur

Les cinq questions ont été tranchées par l'auteur ; la décision retenue figure sous chacune. Le plan est validé.

1. **Tests frontend.** Le dépôt n'en a aucun. Le plan reprend la règle des avis (un test backend par critère, affichage en recette). Plusieurs critères ne sont alors prouvés qu'à la main : l'échappement des balises (AC-02.10, un risque de sécurité), la saisie conservée (AC-01.9), « Aucun message pour l'instant » (AC-02.3), la présence ou l'absence du lien (AC-03.1 à AC-03.4). Garde-t-on cette règle, ou ajoute-t-on des tests frontend (pytest dans `frontend/requirements.txt`, un client de test et un faux `api_client`), ce qui ajoute une étape ?

   **Décision :** on garde la règle des avis (un test backend par critère, affichage vérifié en recette). L'échappement, seul vrai risque, est garanti par Jinja2 et contrôlé au point 10 de la recette ; monter une infrastructure de tests frontend pour une seule feature serait incohérent avec le reste du projet.
2. **Retours à la ligne.** Un navigateur envoie chaque retour à la ligne d'un `textarea` sous la forme de deux caractères. Le plan transmet le contenu sans transformation : un message de 1990 caractères avec 20 retours à la ligne est donc refusé. Est-ce voulu, ou le frontend doit-il ramener ces retours à un seul caractère avant l'envoi ?

   **Décision :** transmis tel quel, limite assumée et documentée. Le contenu n'est jamais transformé (principe qui protège toute la chaîne d'échappement), et les messages de coordination sont courts : atteindre 2000 caractères avec des retours à la ligne est improbable.
3. **Date d'envoi.** Le plan affiche le jour seul, comme pour les avis. Faut-il aussi l'heure, utile pour une messagerie ? Si oui, dans quel fuseau ?

   **Décision :** jour seul, comme les avis. Parité avec l'existant et aucun casse-tête de fuseau (l'`created_at` est en UTC) ; l'ordre chronologique du fil donne déjà le déroulé. L'heure est un bon candidat pour une itération suivante.
4. **Caractère nul.** Un contenu contenant `\u0000` passe la validation de longueur, mais PostgreSQL le refuse dans une colonne de texte : la requête finirait vraisemblablement en `500` (non vérifié par exécution ; le commentaire d'un avis est exposé au même cas). Faut-il le refuser en `422` dans `MessageCreate`, ou le laisser hors périmètre ?

   **Décision :** le refuser en `422` dans `MessageCreate` (un contenu contenant `\u0000` est rejeté avec le message de longueur). Coût minime et cela évite un `500` — amélioration par rapport au commentaire d'un avis, resté exposé au même cas. Appliqué : `MessageCreate` rejette `\u0000`, couvert par `test_message_avec_caractere_nul_renvoie_422`.
5. **AC-03.4 côté API.** Le critère parle de la fiche du vélo vue par un visiteur. Le plan le prouve par le `401` de l'API sans jeton et l'absence de réservation dans l'objet public, puis par le `curl` de l'étape 8. Cette lecture convient-elle ?

   **Décision :** oui. Le lien n'apparaît que si `je_participe`, et un visiteur anonyme ne reçoit aucune réservation (`401`) : aucun lien ne peut donc s'afficher. La preuve par l'API plus le `curl` de l'étape 8 suffit.
