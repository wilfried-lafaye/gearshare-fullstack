# Fiche feature — Avis sur les prêteurs

**Statut** : validée
**Auteurs** : Wilfried
**Date** : 2026-12-02

## 1. Le problème

- Un emprunteur n'a aucun moyen de savoir si un prêteur qu'il ne connaît pas est fiable
  (ponctualité, respect du rendez-vous, comportement), et un prêteur sérieux n'a aucun moyen de
  le montrer.
- Signal : dans l'enquête utilisateurs, 6 répondants sur 10 hésitent à emprunter à quelqu'un
  qu'ils ne connaissent pas, et les prêteurs regrettent de ne pas pouvoir se faire une réputation.
  L'hésitation porte sur la personne, pas sur l'état du matériel.

## 2. L'hypothèse et la métrique

> *Si nous permettons aux emprunteurs de laisser un avis sur le prêteur après un emprunt terminé,
> et que nous affichons ces avis sur la fiche de ses objets, alors les emprunteurs laisseront des
> avis et les prêteurs sérieux accumuleront une réputation visible avant tout emprunt.*

- **Métrique** : part des emprunts terminés qui ont reçu un avis. Seuil de réussite : 30 % sur un
  semestre.

## 3. Les utilisateurs concernés

- **Emprunteur ayant terminé un emprunt** : veut témoigner de la façon dont le prêt s'est passé.
- **Visiteur ou emprunteur potentiel** (avec ou sans compte) : veut juger de la fiabilité d'un
  prêteur inconnu avant de réserver.
- **Prêteur** : veut que son sérieux soit visible. Il consulte sa réputation comme tout le monde,
  sans pouvoir répondre ni contester dans cette version.

## 4. User stories et critères d'acceptation

### US-01 — Laisser un avis sur le prêteur après un emprunt

En tant qu'emprunteur, je veux noter le prêteur une fois mon emprunt terminé afin de dire aux
autres étudiants s'il est fiable.

```text
AC-01.1  Given Bob est connecté et son emprunt du vélo d'Alice est terminé
         When  il donne la note 4 et le commentaire « Ponctuelle et arrangeante »
         Then  son avis est enregistré et il voit un message de confirmation

AC-01.2  Given Bob est connecté et son emprunt du vélo d'Alice est terminé
         When  il donne la note 5 sans commentaire
         Then  son avis est enregistré

AC-01.3  Given un visiteur non connecté
         When  il tente de laisser un avis sur un emprunt
         Then  l'avis n'est pas enregistré et il est invité à se connecter

AC-01.4  Given Carol est connectée et l'emprunt terminé du vélo d'Alice est celui de Bob
         When  Carol tente de laisser un avis sur cet emprunt
         Then  l'avis est refusé : seul l'emprunteur de cet emprunt peut l'évaluer

AC-01.5  Given Alice est connectée et l'emprunt terminé de son vélo est celui de Bob
         When  Alice tente de laisser un avis sur cet emprunt
         Then  l'avis est refusé : un prêteur ne peut pas s'évaluer lui-même

AC-01.6  Given Bob est connecté et son emprunt du vélo d'Alice est encore en cours
         When  il tente de laisser un avis sur cet emprunt
         Then  l'avis est refusé avec un message indiquant que l'emprunt n'est pas terminé

AC-01.7  Given Bob est connecté et sa réservation du vélo d'Alice a été annulée
         When  il tente de laisser un avis sur cette réservation
         Then  l'avis est refusé avec un message indiquant que l'emprunt n'a pas eu lieu

AC-01.8  Given Bob a déjà laissé un avis sur son emprunt terminé du vélo d'Alice
         When  il tente d'en laisser un second sur le même emprunt
         Then  le second avis est refusé avec un message indiquant que cet emprunt est déjà évalué
               et le premier avis reste inchangé

AC-01.9  Given Bob a terminé deux emprunts distincts auprès d'Alice
         When  il laisse un avis sur chacun
         Then  les deux avis sont enregistrés

AC-01.10 Given Bob est connecté et son emprunt du vélo d'Alice est terminé
         When  il envoie un avis sans note, ou avec une note hors de 1 à 5, ou non entière
         Then  l'avis est refusé et le formulaire indique que la note doit être un entier de 1 à 5

AC-01.11 Given Bob est connecté et son emprunt du vélo d'Alice est terminé
         When  il envoie un commentaire de plus de 500 caractères
         Then  l'avis est refusé et le formulaire indique la longueur maximale, sa saisie conservée

AC-01.12 Given Bob est connecté
         When  il tente de laisser un avis sur un emprunt qui n'existe pas
         Then  il voit que l'emprunt est introuvable
```

### US-02 — Voir la réputation du prêteur sur la fiche d'un objet

En tant que visiteur, je veux voir ce que les emprunteurs précédents disent du prêteur afin de
décider si je peux lui emprunter en confiance.

```text
AC-02.1  Given Alice a reçu deux avis, notés 4 et 5
         When  un visiteur non connecté ouvre la fiche du vélo d'Alice
         Then  il voit le nom d'affichage d'Alice, sa note moyenne (4,5 sur 5) et le nombre d'avis (2)

AC-02.2  Given Alice a reçu un avis de Bob avec un commentaire
         When  un visiteur ouvre la fiche du vélo d'Alice
         Then  il voit la note, le commentaire, la date de l'avis et le nom d'affichage de Bob,
               les avis les plus récents en premier

AC-02.3  Given Alice a reçu un avis pour un emprunt de sa tente
         When  un visiteur ouvre la fiche du vélo d'Alice
         Then  cet avis apparaît : la réputation est celle du prêteur, tous objets confondus

AC-02.4  Given Alice n'a reçu aucun avis
         When  un visiteur ouvre la fiche du vélo d'Alice
         Then  il voit « Pas encore d'avis », et aucune note moyenne n'est affichée

AC-02.5  Given des avis existent sur Alice
         When  un visiteur ouvre la fiche d'un de ses objets
         Then  aucune adresse e-mail, ni d'Alice ni des auteurs des avis, n'apparaît

AC-02.6  Given aucun objet ne porte le numéro demandé
         When  un visiteur ouvre la fiche de cet objet
         Then  il voit la page « introuvable », sans réputation affichée
```

### US-03 — Repérer mes emprunts à évaluer

En tant qu'emprunteur, je veux voir sur la fiche d'un objet lequel de mes emprunts attend un avis
afin de ne pas oublier de l'évaluer.

```text
AC-03.1  Given Bob est connecté et son emprunt terminé du vélo d'Alice n'a pas encore d'avis
         When  il ouvre la fiche du vélo
         Then  il voit le formulaire d'avis (note, commentaire) associé à cet emprunt

AC-03.2  Given Bob a déjà évalué son emprunt terminé du vélo d'Alice
         When  il ouvre la fiche du vélo
         Then  l'emprunt est marqué « Avis laissé » et aucun formulaire n'est proposé pour lui

AC-03.3  Given Carol est connectée et n'a jamais emprunté le vélo d'Alice
         When  elle ouvre la fiche du vélo
         Then  aucun formulaire d'avis ne lui est proposé, y compris pour l'emprunt terminé de Bob

AC-03.4  Given un visiteur non connecté
         When  il ouvre la fiche du vélo d'Alice
         Then  aucun formulaire d'avis ne lui est proposé
```

### US-04 — Clôturer un prêt

En tant que prêteur, je veux indiquer que mon objet m'a été rendu afin que l'emprunt soit terminé
et que l'emprunteur puisse l'évaluer.

```text
AC-04.1  Given Alice est connectée et Bob a une réservation active sur son vélo
         When  elle clôture ce prêt depuis la fiche du vélo
         Then  le prêt est marqué « terminé » et elle voit un message de confirmation

AC-04.2  Given un visiteur non connecté
         When  il tente de clôturer un prêt
         Then  le prêt reste actif et il est invité à se connecter

AC-04.3  Given Bob est connecté et a une réservation active sur le vélo d'Alice
         When  Bob tente de clôturer lui-même ce prêt
         Then  la clôture est refusée : seul le propriétaire de l'objet peut clôturer, et le prêt
               reste actif

AC-04.4  Given Alice est connectée et le prêt de son vélo à Bob est déjà terminé
         When  elle tente de le clôturer à nouveau
         Then  la clôture est refusée avec un message indiquant que le prêt est déjà terminé

AC-04.5  Given Alice est connectée et la réservation de Bob sur son vélo a été annulée
         When  elle tente de clôturer ce prêt
         Then  la clôture est refusée avec un message indiquant que la réservation est annulée

AC-04.6  Given Alice est connectée
         When  elle tente de clôturer un prêt qui n'existe pas
         Then  elle voit que le prêt est introuvable
```

## 5. Hors périmètre

Ce que cette version ne fait **pas**, volontairement.

- Évaluation de l'emprunteur par le prêteur (réciprocité).
- Avis sur l'objet lui-même (état, conformité à l'annonce) : on n'évalue que la personne.
- Modification ou suppression d'un avis par son auteur : un avis publié est définitif.
- Réponse du prêteur à un avis.
- Modération, signalement et retrait d'un avis abusif (pas de rôle modérateur).
- Notifications ou rappels invitant à laisser un avis.
- Tri ou filtre de la liste des objets par réputation, et affichage de la note dans la liste.
- Page publique de profil du prêteur : la réputation n'est visible que sur la fiche de ses objets.

## 6. Évaluation technique

### 6.1. Impacts par couche

| Couche | Impact |
|---|---|
| Base de données (tables, contraintes, migration) | Nouvelle table des avis : emprunt évalué, auteur, prêteur évalué, note, commentaire, date. `UNIQUE` sur l'emprunt (un avis par emprunt), `CHECK` note entre 1 et 5, clés étrangères nommées selon `NAMING_CONVENTION`. Index sur le prêteur évalué (lecture de la réputation). Deuxième migration Alembic du projet, avec `downgrade`. Modèle à importer dans `models/__init__.py`. |
| Modèle métier (règles, où elles sont vérifiées) | Nouveau service et nouveau repository d'avis. Clôture d'un prêt dans `ReservationService` : réservée au propriétaire de l'objet, sur une réservation `active` seulement. Règles de l'avis dans son service : l'auteur est l'emprunteur de l'emprunt, l'emprunt est terminé, pas d'avis existant, l'auteur n'est pas le prêteur. Bornes de la note et longueur du commentaire dans le schéma Pydantic d'entrée (`extra="forbid"`). Calcul de la moyenne et du nombre d'avis d'un prêteur. |
| API (routes, codes de statut) | La clôture d'un prêt (`200`, `401`, `403`, `404`, `409`), une lecture « mes emprunts à évaluer » pour l'utilisateur connecté, une route de dépôt d'avis sur un emprunt (`201`, `401`, `403`, `404`, `409`, `422`) et une lecture publique de la réputation d'un prêteur (moyenne, nombre, avis). Les exceptions existantes (`RessourceIntrouvable`, `AccesRefuse`, `ConflitMetier`) suffisent : pas de nouvelle entrée dans `STATUS_PAR_EXCEPTION`. |
| Autorisation (qui a le droit de quoi) | Dépôt : utilisateur connecté, emprunteur de l'emprunt visé, identité lue par `CurrentUser` (jamais d'auteur dans le corps). Clôture : utilisateur connecté, propriétaire de l'objet réservé. Mes emprunts à évaluer : utilisateur connecté, seulement les siens. Lecture de la réputation : publique, comme `GET /items/{id}`. |
| Frontend (écrans, formulaires) | `items/detail.html` : bloc réputation du prêteur (moyenne, nombre, liste des avis) visible sans connexion, bouton de clôture sur les réservations actives pour le propriétaire, formulaire d'avis sur les emprunts terminés de l'utilisateur connecté, messages de succès et d'erreur. Nouvelles méthodes dans `api_client.py`, nouvelles routes POST côté frontend (clôture, avis), `render_detail` étendu. |
| Prérequis absents de l'existant | **(1)** Aucun emprunt ne peut devenir « terminé » : le statut `terminee` existe dans le `CHECK` et dans `ReservationRead`, mais `ReservationService` ne code que l'annulation et `ReservationUpdate` n'accepte que `annulee`. C'est l'objet de US-04, à livrer en premier. **(2)** Le frontend ne sait pas quelles réservations sont celles de l'utilisateur connecté : `GET /auth/me` donne son identité, mais `ReservationRead` n'expose pas l'emprunteur. US-03 passe donc par une lecture dédiée (décision 5). **(3)** La fiche d'un objet n'affiche pas le nom du prêteur aujourd'hui, bien que `ItemRead.owner` le fournisse déjà. |

### 6.2. Risques

- Sécurité :
  - Auto-promotion : `ReservationService.create` n'empêche pas un prêteur de réserver son propre
    objet, il pourrait donc s'attribuer des avis. AC-01.5 le refuse côté avis (décision 4).
  - Blocage d'un avis par le prêteur : tant qu'il ne clôture pas, l'emprunt n'est pas évaluable.
    Il peut aussi annuler la réservation au lieu de la clôturer. Limite acceptée (décision 1).
  - Effacement d'avis : la suppression d'un objet supprime ses réservations en cascade
    (`fk_reservations_item`), et leurs avis avec. Un prêteur peut donc supprimer un objet pour
    faire disparaître ses mauvais avis. Limite acceptée (décision 2).
  - Clôture avant la date de fin : rien n'empêche le prêteur de clôturer un prêt qui n'a pas
    encore commencé. Sans gravité : cela ouvre seulement le droit à un avis de l'emprunteur.
  - Fausse réputation par complicité : deux comptes peuvent s'échanger des emprunts et des avis.
    Non traité dans cette version.
  - Commentaire en texte libre : il doit rester échappé à l'affichage (comportement par défaut de
    Jinja2) et ne jamais faire sortir l'e-mail de l'auteur (réutiliser un schéma limité au nom
    d'affichage, comme `OwnerRead`).
- Données existantes : nouvelle table seulement, aucune donnée existante à transformer. Les
  réservations existantes restent `active` tant que leur prêteur ne les clôture pas.
- Performance : la moyenne et le nombre d'avis sont calculés à chaque affichage d'une fiche
  d'objet. Négligeable au volume actuel avec un index sur le prêteur évalué (décision 3).

### 6.3. Taille estimée

**M.** Une table, une migration, un service, un repository, quatre routes et une page à enrichir :
c'est le périmètre d'une feature classique du projet. Ce qui la sort du S : la clôture d'un
prêt, absente de l'existant, et une quinzaine de cas de refus à tester.

## 7. Options et compromis

| Question | Option A | Option B | Décision et raison |
|---|---|---|---|
| 1. Quand un emprunt est-il « terminé » ? | Automatiquement, dès que la date de fin d'une réservation non annulée est passée. Aucune action, aucune story en plus, mais on peut évaluer un emprunt qui n'a jamais eu lieu en vrai, et le prêteur peut annuler après coup. | Le prêteur confirme le retour de l'objet, ce qui passe la réservation à `terminee`. Fidèle à la réalité, mais ajoute une story et un prêteur peut bloquer un avis en ne confirmant jamais. | **B.** Un emprunt terminé doit être un objet réellement rendu. Limite acceptée : le prêteur peut ne jamais clôturer. |
| 2. Que deviennent les avis quand le prêteur supprime l'objet emprunté ? | Ils disparaissent avec la réservation (cascade actuelle prolongée). Simple, mais permet d'effacer une mauvaise réputation. | Ils sont conservés : l'avis reste rattaché au prêteur même sans l'emprunt. Réputation durable, mais la garantie « un avis par emprunt » en base est plus délicate. | **A.** La contrainte « un avis par emprunt » reste simple. Limite acceptée : supprimer un objet efface ses avis. |
| 3. Comment obtenir la note moyenne ? | Calculée à chaque lecture à partir des avis. Toujours juste, une requête d'agrégat par affichage. | Stockée sur le prêteur et mise à jour à chaque avis. Lecture immédiate, mais deux données à garder cohérentes. | **A.** Une seule source de vérité, rien à resynchroniser. Le volume est faible. |
| 4. Comment empêcher un prêteur de s'évaluer lui-même ? | Refuser seulement l'avis (AC-01.5), sans toucher aux réservations. | Interdire aussi de réserver son propre objet. Plus propre, mais modifie une feature existante et ses tests, hors du périmètre des avis. | **A.** Modifier les réservations sort du périmètre de la feature. |
| 5. Comment la fiche d'un objet reconnaît-elle les emprunts de l'utilisateur connecté ? | Exposer l'emprunteur dans la représentation d'une réservation. Simple, mais rend visible qui a emprunté quoi à tout utilisateur connecté. | Une lecture dédiée « mes emprunts à évaluer » pour l'utilisateur connecté. Rien d'exposé en plus, une route supplémentaire. | **B.** On n'expose pas qui a emprunté quoi aux autres utilisateurs. |
| 6. Combien d'avis afficher sur la fiche d'un objet ? | Tous, du plus récent au plus ancien. | Les plus récents seulement (nombre à fixer), la moyenne et le total restant calculés sur tous. | **A.** Pas de pagination à écrire, le volume est faible. |

Précision apportée à la rédaction du plan (2026-12-09), sur la décision 5 : la lecture dédiée
renvoie tous les emprunts terminés de l'utilisateur connecté, chacun avec un indicateur
`avis_laisse`, et non les seuls emprunts « à évaluer ». Sans cela, AC-03.2 (« Avis laissé ») ne
peut pas s'afficher à chaque visite.

## 8. MVP et itérations suivantes

- **MVP** : US-04 (prérequis, livrée en premier), US-01, US-02 et US-03. Sans US-03, l'emprunteur n'a aucun accès au formulaire et la
  métrique ne peut pas bouger.
- **V2** : évaluation de l'emprunteur par le prêteur, page publique du prêteur, note visible dans
  la liste des objets.
- **Plus tard / backlog** : réponse du prêteur, signalement et modération, rappel après un
  emprunt, tri et filtre par réputation, avis sur l'objet, modification ou suppression d'un avis.

## 9. Questions ouvertes

Toutes fermées à la validation de la fiche :

- Seuil : l'hypothèse est validée si 30 % des emprunts terminés reçoivent un avis, sur un
  semestre.
- Longueur du commentaire : 500 caractères au plus (AC-01.11), confirmé.
- Moyenne affichée avec une décimale (« 4,5 sur 5 »), dès le premier avis.
- Aucun délai maximal pour laisser un avis après la fin de l'emprunt.
- Compte anonymisé (voir `tp-db/ETAPE2.md`) : ses avis écrits et reçus sont conservés, signés du
  nom d'affichage du compte anonymisé.
