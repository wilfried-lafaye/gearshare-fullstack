# Plan d'implémentation — Avis sur les prêteurs

**Fiche** : [fiche.md](fiche.md)
**Statut** : validé

## 1. Rappel du périmètre

- User stories couvertes par ce plan : US-04 (prérequis, livrée en premier), US-01, US-02, US-03.
- Hors plan (renvoyé à une itération suivante) : tout le « hors périmètre » de la section 5 de la
  fiche, la V2 (évaluation de l'emprunteur, page publique du prêteur, note dans la liste des
  objets) et le backlog de la section 8. L'anonymisation d'un compte n'est pas codée : les clés
  étrangères vers `users` sont seulement choisies pour ne pas la gêner.

## 2. Décisions retenues

### Décisions de la fiche (section 7)

1. Un emprunt est terminé quand le prêteur le clôture (statut `terminee`).
2. Les avis disparaissent avec la réservation quand l'objet est supprimé (cascade).
3. La moyenne est calculée à chaque lecture, jamais stockée.
4. L'auto-évaluation est refusée côté avis, les réservations ne sont pas modifiées.
5. Les emprunts de l'utilisateur connecté viennent d'une lecture dédiée, `ReservationRead` n'expose
   toujours pas l'emprunteur.
6. Tous les avis sont affichés, du plus récent au plus ancien, sans pagination.

### Précisions demandées à l'auteur pendant la rédaction du plan (2026-12-09)

- **Critères d'affichage** : le dépôt n'a pas de tests frontend. Chaque critère a un test backend
  qui vérifie la donnée derrière l'écran, et l'affichage est vérifié dans la recette (section 6).
- **Avis sur soi-même** : si l'auteur est le prêteur (Alice a réservé son propre vélo), l'avis est
  refusé en `403`. AC-01.5 a deux tests : le scénario de la fiche et l'auto-emprunt.
- **Lecture de US-03** : elle renvoie tous les emprunts terminés de l'utilisateur connecté, chacun
  avec un booléen `avis_laisse`, et non les seuls emprunts « à évaluer ». Sans cela, AC-03.2
  (« Avis laissé ») ne peut pas s'afficher à chaque visite.
- **Note envoyée en texte** : `{"note": "4"}` est refusé en `422`. Seul un entier JSON de 1 à 5
  passe ; `"4"`, `4.0`, `true` et `"abc"` reçoivent le même message. C'est plus strict que les
  autres schémas du projet, qui convertissent. Le frontend convertit donc la saisie du formulaire
  avant l'appel (étape 8).
- **Inscription en double** : hors plan, voir le constat en fin de section.

### Décisions techniques du plan

- **Clôture : route dédiée `POST /reservations/{reservation_id}/cloture`**, sans corps, `200` avec
  un `ReservationRead`. On n'étend pas `PATCH /reservations/{id}` : le test existant
  `test_modifier_vers_un_statut_autre_qu_annulee_renvoie_422` exige que `{"statut": "terminee"}`
  y soit refusé, et les droits diffèrent (annuler : emprunteur ou propriétaire ; clôturer :
  propriétaire seul). `ReservationUpdate` reste inchangé.
- **Dépôt d'avis : `POST /reservations/{reservation_id}/avis`**, `201` avec un `AvisRead`.
- **Réputation : `GET /users/{user_id}/reputation`**, publique, `404` si l'utilisateur n'existe pas.
- **Mes emprunts terminés : `GET /reservations/mes-emprunts-termines?item_id=`**, déclarée avant
  `/{reservation_id}` dans le router (sinon le texte est lu comme un identifiant, `422`). Sans
  pagination, comme la liste des avis.
- **Table `avis`** :

  | Colonne | Type | Contrainte |
  |---|---|---|
  | `id` | entier, identité | `pk_avis` |
  | `reservation_id` | entier, non nul | `fk_avis_reservation` (`ON DELETE CASCADE`), `uq_avis_reservation_id` |
  | `auteur_id` | entier, non nul | `fk_avis_auteur` (`ON DELETE RESTRICT`) |
  | `preteur_id` | entier, non nul | `fk_avis_preteur` (`ON DELETE RESTRICT`), `idx_avis_preteur_id` |
  | `note` | entier, non nul | `ck_avis_note` : `note BETWEEN 1 AND 5` |
  | `commentaire` | `VARCHAR(500)`, nul permis | longueur garantie par le type |
  | `created_at` | horodatage avec fuseau, non nul | défaut `now()` |

  Plus `ck_avis_auteur_pas_preteur` : `auteur_id <> preteur_id`. `RESTRICT` vers `users` comme
  pour `items` et `reservations` : un compte est anonymisé, jamais supprimé.
- **Cascade côté ORM** : la relation `Reservation.avis` (un seul avis, `uselist=False`) porte
  `cascade="all, delete-orphan"`. Sans cela, quand SQLAlchemy supprime les réservations d'un objet,
  il tente de mettre `avis.reservation_id` à `NULL` et la suppression de l'objet échoue.
- **Ordre des vérifications au dépôt** (du plus général au plus précis, comme `cancel`) :
  emprunt absent `404` → l'auteur est le prêteur `403` → l'auteur n'est pas l'emprunteur `403` →
  emprunt `active` `409` (« pas terminé ») ou `annulee` `409` (« n'a pas eu lieu ») → avis déjà
  présent `409`. Même logique pour la clôture : `404` → pas propriétaire `403` → déjà `terminee`
  `409` ou `annulee` `409`, avec un message distinct par statut. Ordre des deux `403` inversé
  après la revue (2026-12-09) : le prêteur est vérifié en premier, pour que le scénario de
  AC-01.5 (Alice sur l'emprunt de Bob) reçoive le message « ne peut pas s'évaluer lui-même ».
- **Deux avis simultanés sur le même emprunt** : la vérification « avis déjà présent » ne suffit
  pas, les deux requêtes peuvent la passer avant que l'une n'insère. La seconde bute alors sur
  `uq_avis_reservation_id`. `AvisRepository.add` fait l'insertion dans un point de sauvegarde
  (`begin_nested`), rattrape l'`IntegrityError` de cette contrainte précise (toute autre est
  relancée) et renvoie `None`. Le service traduit ce `None` en `ConflitMetier` (« Cet emprunt
  est déjà évalué »), donc `409` et non `500`. L'erreur SQL reste dans le repository, l'exception
  métier dans le service. Le point de sauvegarde n'annule que l'insertion ratée : la session
  reste utilisable.
- **Tableau des réservations limité à 20 lignes** : le frontend appelle `GET /reservations` sans
  `limit`, il ne reçoit que les 20 plus anciennes réservations de l'objet. Une réservation
  récente n'aurait ni bouton « Annuler » (défaut déjà présent) ni bouton « Clôturer ». L'étape 2
  demande `limit=100`, le maximum que la route accepte. **Limite acceptée** : au-delà de 100
  réservations sur un même objet, les suivantes ne peuvent plus être clôturées depuis l'écran
  (elles le restent par l'API). Une vraie correction (pagination, ou filtre sur le statut)
  modifie la feature réservations et sort du périmètre.
- **Messages de validation en français** : les messages par défaut de Pydantic sont en anglais.
  `AvisCreate` porte donc deux validateurs qui lèvent `ValueError` (le frontend retire déjà le
  préfixe `Value error, `) : un validateur de modèle `mode="before"` pour la note (absente, hors
  de 1 à 5, non entière, booléen : « note doit être un entier de 1 à 5 ») et un validateur de
  champ pour le commentaire (« commentaire ne doit pas dépasser 500 caractères »). Le validateur
  de la note n'accepte qu'un `int` Python qui n'est pas un `bool` : c'est lui qui écarte `"4"`
  et `4.0`, que Pydantic convertirait sinon.
- **Moyenne** : `round(avg(note), 1)` calculé en SQL avec le nombre d'avis, dans une requête
  d'agrégat. L'API renvoie un nombre (ou `null` sans avis), la virgule est mise par le template.
- **Tri des avis** : `created_at DESC, id DESC`. Le second critère départage deux avis créés dans
  la même transaction (c'est le cas dans les tests, où `now()` ne bouge pas).
- **Qui voit quoi sur la fiche d'un objet** : le frontend appelle `GET /auth/me` pour n'afficher
  le bouton « Clôturer » qu'au propriétaire. C'est de l'affichage seulement, le backend refuse de
  toute façon (`403`). Les formulaires d'avis sont rendus dans un bloc à part, à partir de la
  lecture « mes emprunts terminés », et non dans le tableau des réservations (limité à 20 lignes).
- **Erreurs `404` des formulaires** : les routes frontend de clôture et d'avis réaffichent la
  fiche de l'objet avec le message du backend pour `404`, `409` et `422`. La page d'erreur
  générale dirait « Cette page n'existe pas », ce qui ne répond pas à AC-01.12 ni AC-04.6.
- **Fichiers de test** : `backend/tests/test_cloture.py`, `test_avis_modele.py`, `test_avis.py`.
  Les tests qui ne correspondent à aucun critère (contraintes en base, cascade) ne portent pas le
  préfixe `test_ac_`.

### Constat hors périmètre

`AuthService.register` vérifie `get_by_email` avant d'insérer mais ne rattrape pas
l'`IntegrityError` de `uq_users_email` : deux inscriptions simultanées avec le même e-mail
donnent un `500`. Ce plan n'y touche pas (décision de l'auteur, 2026-12-09). À corriger dans une
branche à part, avec le même traitement que pour les avis.

## 3. Étapes

### Étape 1 — Clôturer un prêt (backend)

- **Objectif** : le propriétaire d'un objet peut passer une réservation active à `terminee`.
- **Fichiers touchés** :
  - `backend/app/services/reservation.py`
  - `backend/app/routers/reservations.py`
  - `backend/tests/conftest.py`
  - `backend/tests/test_cloture.py` (nouveau)
  - `backend/tests/test_reservations.py` (fixture locale `reservation_active` retirée)
  - `backend/tests/test_autorisations.py` (fixture locale `reservation_de_bob` retirée, ses
    usages renommés ; ligne « Clôturer un prêt » ajoutée à la matrice en tête)
- **Changements** :
  - `ReservationService.close(reservation_id, *, current_user_id)` : `RessourceIntrouvable`,
    puis `AccesRefuse` si l'utilisateur n'est pas le propriétaire de l'objet, puis `ConflitMetier`
    si le statut n'est pas `active` (message selon le statut), sinon statut `terminee` et `save`.
  - Route `POST /reservations/{reservation_id}/cloture`, `response_model=ReservationRead`.
  - Une seule fixture de réservation active, `reservation_active`, dans `conftest.py` : Bob a
    réservé le vélo d'Alice du jour +10 au jour +15. Elle remplace les deux fixtures locales
    identiques (`reservation_active` de `test_reservations.py`, `reservation_de_bob` de
    `test_autorisations.py`). Dans ces deux fichiers, seuls la définition de la fixture et son
    nom en paramètre changent : aucune assertion n'est modifiée, aucun test n'est retiré. Les
    fonctions `_corps` et `_reservation` restent, d'autres tests s'en servent.
- **Tests à écrire** :
  - `test_ac_04_1_proprietaire_cloture_un_pret_actif_renvoie_200_et_statut_terminee` : statut
    `terminee` dans la réponse et à la relecture.
  - `test_ac_04_2_anonyme_ne_peut_pas_cloturer_renvoie_401` : `401`, le prêt reste `active`.
  - `test_ac_04_3_emprunteur_ne_peut_pas_cloturer_renvoie_403` : `403`, le prêt reste `active`.
  - `test_ac_04_4_cloturer_un_pret_deja_termine_renvoie_409` : message « déjà terminé ».
  - `test_ac_04_5_cloturer_une_reservation_annulee_renvoie_409` : message « annulée ».
  - `test_ac_04_6_cloturer_un_pret_absent_renvoie_404`.
- **Critères d'acceptation couverts** : AC-04.1 à AC-04.6 (côté API).
- **Vérification** :

  ```bash
  docker compose run --rm backend pytest -k "ac_04"
  docker compose run --rm backend pytest
  ```

  Le déplacement de la fixture se prouve par la suite complète : relever le nombre de tests
  réussis avant l'étape, il doit être le même plus les six nouveaux.

### Étape 2 — Clôturer un prêt (frontend)

- **Objectif** : Alice clôture un prêt depuis la fiche de son objet et voit une confirmation.
- **Fichiers touchés** :
  - `frontend/app/api_client.py`
  - `frontend/app/routers/items.py` (`render_detail`)
  - `frontend/app/routers/reservations.py`
  - `frontend/app/templates/items/detail.html`
- **Changements** :
  - `ApiClient.get_me(token)` (`GET /auth/me`) et `ApiClient.close_reservation(token, id)`.
  - `ApiClient.list_reservations` demande `limit=100` (voir section 2). Effet sur l'existant : le
    tableau des réservations peut afficher jusqu'à 100 lignes au lieu de 20.
  - `render_detail` passe `moi` au template (appel fait seulement s'il y a un cookie).
  - Route frontend `POST /reservations/{reservation_id}/cloture` (champ caché `item_id`) : `303`
    vers `/items/{item_id}?cloture=ok`, fiche réaffichée avec le message du backend sur `404` et
    `409`, le reste (`401`, `403`) au gestionnaire global.
  - Template : bouton « Clôturer le prêt » sur les réservations actives si
    `moi.id == item.owner.id`, message « Le prêt est clôturé. » sur `?cloture=ok`.
- **Tests à écrire** : aucun (pas de tests frontend, voir section 2). Recette, points 2 à 4.
- **Critères d'acceptation couverts** : AC-04.1 (confirmation), AC-04.2 (invitation à se
  connecter), côté écran.
- **Vérification** : sans cookie, la clôture renvoie vers la connexion.

  ```bash
  docker compose up --build -d
  curl -s -o /dev/null -w "%{http_code} %{redirect_url}\n" \
    -X POST -d "item_id=1" http://localhost:8080/reservations/1/cloture
  # attendu : 303 http://localhost:8080/connexion
  ```

### Étape 3 — Table des avis (modèle et migration)

- **Objectif** : la table `avis` existe, avec ses contraintes nommées et son `downgrade`.
- **Fichiers touchés** :
  - `backend/app/models/avis.py` (nouveau)
  - `backend/app/models/__init__.py`
  - `backend/app/models/reservation.py` (relation `avis`)
  - `backend/alembic/versions/<révision>_table_avis.py` (nouveau)
  - `backend/tests/test_avis_modele.py` (nouveau)
- **Changements** :
  - Modèle `Avis` selon le tableau de la section 2, relations `reservation`, `auteur`, `preteur`.
  - `Reservation.avis` avec `uselist=False` et `cascade="all, delete-orphan"`.
  - Migration autogénérée puis relue : noms des contraintes, `ondelete`, index, et un `downgrade`
    qui supprime l'index puis la table. La migration `9f4c3a297376` n'est pas touchée.
- **Tests à écrire** (sur la fixture `db`, attendent `IntegrityError`) :
  - `test_avis_avec_note_hors_bornes_refuse_par_la_base` : paramétré, notes 0 et 6 (un cas par
    exécution, la transaction est inutilisable après une `IntegrityError`).
  - `test_second_avis_sur_la_meme_reservation_refuse_par_la_base`.
  - `test_avis_dont_l_auteur_est_le_preteur_refuse_par_la_base`.
  - `test_supprimer_un_objet_supprime_ses_reservations_et_leurs_avis` : objet, réservation et
    avis créés par l'ORM, puis `db.delete(item)` et `flush` : aucune erreur, plus aucun avis.
    C'est ce test qui prouve la cascade de `Reservation.avis` dans cette étape.
- **Critères d'acceptation couverts** : aucun directement. Filet en base de AC-01.5, AC-01.8 et
  AC-01.10.
- **Vérification** : pytest crée ses tables avec `create_all`, il ne prouve donc pas la migration.
  Elle se prouve par un aller-retour, puis par `alembic check` (aucun écart modèles/migrations).

  ```bash
  docker compose run --rm backend alembic revision --autogenerate -m "table avis"
  docker compose run --rm backend alembic upgrade head
  docker compose run --rm backend alembic downgrade -1
  docker compose run --rm backend alembic upgrade head
  docker compose run --rm backend alembic check
  docker compose run --rm backend pytest -k "avis_modele"
  ```

### Étape 4 — Laisser un avis (backend, US-01)

- **Objectif** : l'emprunteur d'un emprunt terminé peut déposer un avis, une seule fois.
- **Fichiers touchés** :
  - `backend/app/schemas/avis.py` (nouveau)
  - `backend/app/repositories/avis.py` (nouveau)
  - `backend/app/services/avis.py` (nouveau)
  - `backend/app/routers/avis.py` (nouveau)
  - `backend/app/api/deps.py`
  - `backend/app/main.py` (`include_router` seulement, `STATUS_PAR_EXCEPTION` inchangé)
  - `backend/tests/conftest.py`
  - `backend/tests/test_avis.py` (nouveau)
- **Changements** :
  - `AvisCreate` (`extra="forbid"`, `note`, `commentaire` optionnel, validateurs de la section 2).
    Ni auteur ni prêteur dans le corps.
  - `AvisRead` : `id`, `note`, `commentaire`, `created_at`, `auteur` (`OwnerRead`, donc sans
    e-mail).
  - `AvisRepository` : `get_par_reservation`, et `add` (`flush` dans un point de sauvegarde, pas
    de commit) qui renvoie `None` si `uq_avis_reservation_id` refuse l'insertion.
  - `AvisService.create(reservation_id, data, *, auteur_id)` : vérifications dans l'ordre de la
    section 2, `preteur_id` lu sur le propriétaire de l'objet, `ConflitMetier` si `add` renvoie
    `None`.
  - `get_avis_service` et `AvisServiceDep` dans `deps.py`.
  - Router `avis` sans préfixe : `POST /reservations/{reservation_id}/avis`, `status_code=201`,
    identité par `CurrentUser`.
  - Fixture `emprunt_termine` : `reservation_active` clôturée par Alice.
- **Tests à écrire** :
  - `test_ac_01_1_avis_avec_note_et_commentaire_renvoie_201` : note, commentaire, auteur « Bob ».
  - `test_ac_01_2_avis_sans_commentaire_renvoie_201`.
  - `test_ac_01_3_anonyme_ne_peut_pas_laisser_d_avis_renvoie_401` : aucun avis en base.
  - `test_ac_01_4_tiers_ne_peut_pas_evaluer_l_emprunt_d_un_autre_renvoie_403`.
  - `test_ac_01_5_preteur_ne_peut_pas_evaluer_l_emprunt_de_son_objet_renvoie_403` : Alice sur
    l'emprunt de Bob.
  - `test_ac_01_5_preteur_emprunteur_de_son_propre_objet_renvoie_403` : Alice a réservé et
    clôturé son propre vélo.
  - `test_ac_01_6_avis_sur_un_emprunt_en_cours_renvoie_409` : message « pas terminé ».
  - `test_ac_01_7_avis_sur_une_reservation_annulee_renvoie_409` : message « n'a pas eu lieu ».
  - `test_ac_01_8_second_avis_sur_le_meme_emprunt_renvoie_409` : un seul avis en base, note du
    premier inchangée (lu par la fixture `db`).
  - `test_ac_01_8_avis_simultane_refuse_par_la_contrainte_renvoie_409` : la course est simulée
    en remplaçant `AvisRepository.get_par_reservation` par une fonction qui renvoie `None`
    (`monkeypatch`), comme si la vérification était passée avant l'insertion de l'autre requête.
    Le second dépôt renvoie `409` et non `500`, un seul avis en base, le premier inchangé.
  - `test_ac_01_9_deux_emprunts_distincts_recoivent_chacun_un_avis` : deux périodes disjointes.
  - `test_ac_01_10_note_absente_hors_bornes_ou_non_entiere_renvoie_422` : paramétré (absente,
    `null`, 0, 6, 4.5, `4.0`, `"4"`, `"abc"`, `true`), message « note doit être un entier de 1 à
    5 » dans tous les cas.
  - `test_ac_01_11_commentaire_de_plus_de_500_caracteres_renvoie_422` : 501 refusé, 500 accepté.
  - `test_ac_01_12_avis_sur_un_emprunt_absent_renvoie_404`.
- **Critères d'acceptation couverts** : AC-01.1 à AC-01.12 (côté API).
- **Vérification** :

  ```bash
  docker compose run --rm backend pytest -k "ac_01"
  docker compose run --rm backend pytest
  ```

### Étape 5 — Réputation d'un prêteur (backend, US-02)

- **Objectif** : n'importe qui peut lire la moyenne, le nombre et la liste des avis d'un prêteur.
- **Fichiers touchés** :
  - `backend/app/schemas/avis.py`
  - `backend/app/repositories/avis.py`
  - `backend/app/services/avis.py`
  - `backend/app/routers/avis.py`
  - `backend/app/api/deps.py` (`AvisService` reçoit aussi `UserRepository`)
  - `backend/tests/test_avis.py`
- **Changements** :
  - `ReputationRead` : `preteur` (`OwnerRead`), `note_moyenne: float | None` (`None` sans avis ;
    le service convertit en `float` le `Decimal` rendu par l'agrégat SQL), `nombre_avis`,
    `avis` (liste d'`AvisRead`).
  - `AvisRepository.find_par_preteur` (tri de la section 2, auteurs chargés par `selectinload`)
    et `AvisRepository.statistiques` (nombre et moyenne arrondie, une requête).
  - `AvisService.reputation(preteur_id)` : `RessourceIntrouvable` si l'utilisateur n'existe pas.
  - Route publique `GET /users/{user_id}/reputation`.
- **Tests à écrire** (client anonyme) :
  - `test_ac_02_1_reputation_donne_le_nom_la_moyenne_et_le_nombre` : notes 4 et 5, moyenne 4.5,
    nombre 2, nom « Alice ».
  - `test_ac_02_2_avis_du_plus_recent_au_plus_ancien_avec_auteur_et_date`.
  - `test_ac_02_3_avis_sur_un_autre_objet_du_preteur_est_compte` : avis sur la tente d'Alice.
  - `test_ac_02_4_preteur_sans_avis_moyenne_nulle_et_liste_vide`.
  - `test_ac_02_5_aucun_email_dans_la_reputation_ni_dans_l_item` : ni clé `email` ni `@` dans
    les deux réponses.
  - `test_ac_02_6_objet_absent_renvoie_404` : `GET /items/999999`.
  - `test_reputation_d_un_preteur_absent_renvoie_404` : `GET /users/999999/reputation`. Sans
    préfixe `test_ac_` : AC-02.6 ne parle que de l'objet absent, ce `404` est une décision du
    plan (section 2).
  - `test_supprimer_un_objet_supprime_ses_avis` (décision 2) : `204`, puis réputation à 0 avis.
- **Critères d'acceptation couverts** : AC-02.1 à AC-02.6 (côté API).
- **Vérification** :

  ```bash
  docker compose run --rm backend pytest -k "ac_02 or supprime_ses_avis or preteur_absent"
  docker compose run --rm backend pytest
  ```

### Étape 6 — Mes emprunts terminés (backend, US-03)

- **Objectif** : l'utilisateur connecté obtient ses emprunts terminés et sait lesquels sont notés.
- **Fichiers touchés** :
  - `backend/app/models/reservation.py` (propriété `avis_laisse`)
  - `backend/app/schemas/reservation.py`
  - `backend/app/repositories/reservation.py`
  - `backend/app/services/reservation.py`
  - `backend/app/routers/reservations.py`
  - `backend/tests/test_avis.py`
- **Changements** :
  - `EmpruntTermineRead` : `id`, `item_id`, `date_debut`, `date_fin`, `avis_laisse`. Pas
    d'emprunteur : c'est toujours l'utilisateur du jeton.
  - `ReservationRepository.find_terminees_de(borrower_id, item_id=None)`, avis chargés par
    `selectinload`.
  - `ReservationService.list_terminees_de`, route `GET /reservations/mes-emprunts-termines`
    placée avant `/{reservation_id}`.
- **Tests à écrire** :
  - `test_ac_03_1_emprunt_termine_sans_avis_est_a_evaluer` : `avis_laisse` faux. Un emprunt
    actif et un emprunt annulé de Bob n'apparaissent pas.
  - `test_ac_03_2_emprunt_deja_evalue_est_marque_avis_laisse`.
  - `test_ac_03_3_tiers_ne_recoit_aucun_emprunt_a_evaluer` : liste vide pour Carol.
  - `test_ac_03_4_anonyme_ne_recoit_aucun_emprunt_renvoie_401`.
- **Critères d'acceptation couverts** : AC-03.1 à AC-03.4 (côté API).
- **Vérification** :

  ```bash
  docker compose run --rm backend pytest -k "ac_03"
  docker compose run --rm backend pytest
  ```

### Étape 7 — Réputation sur la fiche d'un objet (frontend, US-02)

- **Objectif** : un visiteur, connecté ou non, voit la réputation du prêteur sur la fiche.
- **Fichiers touchés** :
  - `frontend/app/api_client.py`
  - `frontend/app/routers/items.py` (`render_detail`)
  - `frontend/app/templates/items/detail.html`
  - `frontend/app/static/style.css` (si besoin)
- **Changements** :
  - `ApiClient.get_reputation(user_id)`, sans jeton.
  - `render_detail` lit la réputation de `item.owner.id` après l'objet : si l'objet est absent,
    le `404` part avant et aucune réputation n'est demandée (AC-02.6).
  - Template : « Prêté par Alice », « 4,5 sur 5 (2 avis) » ou « Pas encore d'avis », puis la
    liste (note, commentaire, date, nom de l'auteur). Commentaire affiché par `{{ }}`, jamais
    `|safe`.
- **Tests à écrire** : aucun. Recette, points 1, 7 et 8.
- **Critères d'acceptation couverts** : AC-02.1 à AC-02.6, côté écran.
- **Vérification** : la fiche répond sans cookie et contient le bloc.

  ```bash
  curl -s http://localhost:8080/items/1 | grep -E "Prêté par|Pas encore d'avis|sur 5"
  ```

### Étape 8 — Formulaire d'avis sur la fiche d'un objet (frontend, US-01 et US-03)

- **Objectif** : Bob voit ses emprunts terminés de l'objet, note ceux qui ne le sont pas encore.
- **Fichiers touchés** :
  - `frontend/app/api_client.py`
  - `frontend/app/routers/items.py` (`render_detail`)
  - `frontend/app/routers/avis.py` (nouveau)
  - `frontend/app/main.py` (`include_router`)
  - `frontend/app/templates/items/detail.html`
- **Changements** :
  - `ApiClient.list_mes_emprunts_termines(token, item_id)` et
    `ApiClient.create_avis(token, reservation_id, note, commentaire)`.
  - `render_detail` passe `mes_emprunts` (liste vide sans cookie).
  - Route frontend `POST /reservations/{reservation_id}/avis` : champs `item_id`, `note` et
    `commentaire` reçus en texte. Un formulaire HTML n'envoie que du texte et l'API refuse
    `"4"` : la note est convertie en entier si elle n'a que des chiffres, sinon transmise telle
    quelle pour que le backend la refuse (`422`). Commentaire vide transmis comme absent. `303` vers
    `/items/{item_id}?avis=ok`. Fiche réaffichée avec le message du backend et la saisie
    (`saisie_avis`) sur `404`, `409` et `422`. `401` et `403` au gestionnaire global.
  - Template : bloc « Vos emprunts terminés de cet objet ». Pour chaque emprunt, ses dates, puis
    « Avis laissé » ou le formulaire (note de 1 à 5, commentaire, mention « 500 caractères au
    plus », sans attribut `maxlength` pour que le refus du backend reste visible). Pas de
    formulaire si l'utilisateur est le propriétaire de l'objet. Message « Votre avis est
    enregistré. » sur `?avis=ok`.
- **Tests à écrire** : aucun. Recette, points 5, 6 et 9 à 12.
- **Critères d'acceptation couverts** : AC-01.1, AC-01.3, AC-01.10, AC-01.11, AC-01.12 et
  AC-03.1 à AC-03.4, côté écran.
- **Vérification** : sans cookie, le dépôt renvoie vers la connexion, puis recette complète.

  ```bash
  curl -s -o /dev/null -w "%{http_code} %{redirect_url}\n" \
    -X POST -d "item_id=1" -d "note=4" http://localhost:8080/reservations/1/avis
  # attendu : 303 http://localhost:8080/connexion
  docker compose run --rm backend pytest
  ```

## 4. Traçabilité critères → tests

La colonne « Recette » renvoie au point de la section 6 qui vérifie l'affichage.

| Critère | Test | Étape | Recette |
|---|---|---|---|
| AC-01.1 | `test_ac_01_1_avis_avec_note_et_commentaire_renvoie_201` | 4 | 6 |
| AC-01.2 | `test_ac_01_2_avis_sans_commentaire_renvoie_201` | 4 | 12 |
| AC-01.3 | `test_ac_01_3_anonyme_ne_peut_pas_laisser_d_avis_renvoie_401` | 4 | 11 |
| AC-01.4 | `test_ac_01_4_tiers_ne_peut_pas_evaluer_l_emprunt_d_un_autre_renvoie_403` | 4 | |
| AC-01.5 | `test_ac_01_5_preteur_ne_peut_pas_evaluer_l_emprunt_de_son_objet_renvoie_403`, `test_ac_01_5_preteur_emprunteur_de_son_propre_objet_renvoie_403` | 4 | |
| AC-01.6 | `test_ac_01_6_avis_sur_un_emprunt_en_cours_renvoie_409` | 4 | |
| AC-01.7 | `test_ac_01_7_avis_sur_une_reservation_annulee_renvoie_409` | 4 | |
| AC-01.8 | `test_ac_01_8_second_avis_sur_le_meme_emprunt_renvoie_409`, `test_ac_01_8_avis_simultane_refuse_par_la_contrainte_renvoie_409` | 4 | |
| AC-01.9 | `test_ac_01_9_deux_emprunts_distincts_recoivent_chacun_un_avis` | 4 | 12 |
| AC-01.10 | `test_ac_01_10_note_absente_hors_bornes_ou_non_entiere_renvoie_422` | 4 | 5 |
| AC-01.11 | `test_ac_01_11_commentaire_de_plus_de_500_caracteres_renvoie_422` | 4 | 5 |
| AC-01.12 | `test_ac_01_12_avis_sur_un_emprunt_absent_renvoie_404` | 4 | |
| AC-02.1 | `test_ac_02_1_reputation_donne_le_nom_la_moyenne_et_le_nombre` | 5 | 12 |
| AC-02.2 | `test_ac_02_2_avis_du_plus_recent_au_plus_ancien_avec_auteur_et_date` | 5 | 7, 12 |
| AC-02.3 | `test_ac_02_3_avis_sur_un_autre_objet_du_preteur_est_compte` | 5 | 8 |
| AC-02.4 | `test_ac_02_4_preteur_sans_avis_moyenne_nulle_et_liste_vide` | 5 | 1 |
| AC-02.5 | `test_ac_02_5_aucun_email_dans_la_reputation_ni_dans_l_item` | 5 | 7 |
| AC-02.6 | `test_ac_02_6_objet_absent_renvoie_404` | 5 | 13 |
| AC-03.1 | `test_ac_03_1_emprunt_termine_sans_avis_est_a_evaluer` | 6 | 5 |
| AC-03.2 | `test_ac_03_2_emprunt_deja_evalue_est_marque_avis_laisse` | 6 | 6 |
| AC-03.3 | `test_ac_03_3_tiers_ne_recoit_aucun_emprunt_a_evaluer` | 6 | 10 |
| AC-03.4 | `test_ac_03_4_anonyme_ne_recoit_aucun_emprunt_renvoie_401` | 6 | 7 |
| AC-04.1 | `test_ac_04_1_proprietaire_cloture_un_pret_actif_renvoie_200_et_statut_terminee` | 1 | 3 |
| AC-04.2 | `test_ac_04_2_anonyme_ne_peut_pas_cloturer_renvoie_401` | 1 | 11 |
| AC-04.3 | `test_ac_04_3_emprunteur_ne_peut_pas_cloturer_renvoie_403` | 1 | 2 |
| AC-04.4 | `test_ac_04_4_cloturer_un_pret_deja_termine_renvoie_409` | 1 | 4 |
| AC-04.5 | `test_ac_04_5_cloturer_une_reservation_annulee_renvoie_409` | 1 | |
| AC-04.6 | `test_ac_04_6_cloturer_un_pret_absent_renvoie_404` | 1 | |

Les refus sans point de recette (`403`, `409` sur statut, `404`) ne sont pas atteignables par les
boutons de l'écran : ils sont prouvés par leur test API seulement.

## 5. Migration et retour arrière

- **Réversible** : oui. `upgrade` crée la table `avis` et son index, `downgrade` les supprime.
  Aucune table existante n'est modifiée et aucune donnée existante n'est transformée.
- **Ce que `downgrade` détruit** : tous les avis déposés, sans retour possible. Les réservations
  passées à `terminee` par la clôture le restent : ce statut était déjà permis par
  `ck_reservations_statut` et déjà affiché par le frontend.
- **Annuler la feature après livraison**, dans cet ordre :
  1. Sauvegarder les avis si on veut les garder (`pg_dump` de la seule table `avis`).
  2. `docker compose run --rm backend alembic downgrade -1`, avec le code de la feature encore
     en place. Si le code est retiré d'abord, le service `migrate` ne connaît plus la révision
     inscrite en base et le démarrage échoue.
  3. Annuler le merge de la branche (`git revert` du commit de merge), puis
     `docker compose up --build`.

## 6. Recette manuelle

Préparation : `docker compose up --build`, trois comptes (Alice, Bob, Carol). Alice crée un vélo
et une tente.

1. Sans connexion, ouvrir la fiche du vélo : « Prêté par Alice » et « Pas encore d'avis », aucune
   note moyenne, aucun formulaire d'avis.
2. Bob réserve le vélo. Sur la fiche, Bob voit sa réservation active sans bouton « Clôturer ».
3. Alice ouvre la fiche du vélo, clique sur « Clôturer le prêt » : message de confirmation, la
   réservation est « Terminée », plus de bouton sur cette ligne.
4. Alice revient en arrière dans le navigateur et renvoie le formulaire de clôture : la fiche
   s'affiche avec un message indiquant que le prêt est déjà terminé.
5. Bob ouvre la fiche du vélo : le bloc de ses emprunts terminés montre un formulaire. Il
   l'envoie sans note, puis avec un commentaire de 501 caractères : chaque fois le formulaire
   revient avec le message attendu et la saisie conservée.
6. Bob envoie la note 4 et « Ponctuelle et arrangeante » : message de confirmation, l'emprunt
   est marqué « Avis laissé », plus de formulaire. Après rechargement, c'est toujours le cas.
7. Se déconnecter et ouvrir la fiche du vélo : « 4,0 sur 5 (1 avis) », l'avis de Bob avec sa
   note, son commentaire, sa date et le nom « Bob ». Aucune adresse e-mail dans la page (chercher
   « @ » dans le code source), aucun formulaire.
8. Toujours déconnecté, ouvrir la fiche de la tente : le même avis y apparaît.
9. Bob réserve la tente, Alice clôture, Bob laisse en commentaire `<script>alert(1)</script>` :
   le texte s'affiche tel quel, aucune fenêtre ne s'ouvre.
10. Carol se connecte et ouvre la fiche du vélo : elle voit la réputation, aucun formulaire.
11. Supprimer le cookie `access_token`, puis renvoyer un formulaire de clôture ou d'avis resté
    ouvert dans un autre onglet : redirection vers la connexion, rien n'est enregistré.
12. Bob réserve le vélo sur une autre période, Alice clôture, Bob met 5 sans commentaire : les
    deux avis de Bob sur le vélo sont listés, le plus récent en premier, avec la moyenne
    recalculée.
13. Ouvrir `http://localhost:8080/items/999999` : page « introuvable », aucune réputation.
14. `docker compose run --rm backend pytest` : tous les tests passent, anciens compris.
