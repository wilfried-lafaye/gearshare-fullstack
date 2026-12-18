# Fiche feature — Messagerie : fil de discussion par réservation

**Statut** : validé
**Auteurs** : Wilfried
**Date** : 2026-12-17

## 1. Le problème

- Une fois la réservation créée, l'emprunteur et le prêteur n'ont aucun moyen dans GearShare de
  s'entendre sur les détails pratiques (lieu et heure de remise, retard, état du matériel). Ils
  doivent échanger leurs coordonnées ailleurs, et rien de ce qu'ils se disent n'est rattaché à la
  réservation. Conséquence la plus gênante : la remise du matériel est mal organisée.
- Signal : constat sur le produit, sans donnée chiffrée. La plateforme n'offre aucun moyen
  d'échanger après la réservation, et une réservation ne porte que des dates et un statut : ni
  lieu, ni heure, ni coordonnées.

## 2. L'hypothèse et la métrique

> *Si nous donnons à l'emprunteur et au prêteur d'une réservation un endroit, rattaché à cette
> réservation, où s'écrire, alors ils organiseront la remise du matériel dans GearShare plutôt
> que par un canal extérieur.*

- **Métrique** : part des réservations dont le fil contient au moins un message de chacun des
  deux participants. Le seuil de réussite reste à fixer (voir section 9).

## 3. Les utilisateurs concernés

- **Emprunteur d'une réservation** : veut convenir avec le prêteur du lieu et de l'heure de la
  remise, prévenir d'un retard, poser une question sur le matériel.
- **Prêteur (propriétaire de l'objet réservé)** : veut la même chose dans l'autre sens, et
  retrouver ce qui a été convenu pour chaque réservation de ses objets.

Les deux rôles ont exactement les mêmes droits sur le fil : lire tous les messages, en écrire, et
ouvrir la discussion le premier. Toute autre personne, connectée ou non, n'a aucun accès au fil.

## 4. User stories et critères d'acceptation

Dans les critères, Alice prête son vélo, Bob l'a réservé, Carol est une étudiante connectée sans
lien avec cette réservation.

### US-01 — Écrire un message dans le fil d'une réservation

En tant qu'emprunteur ou prêteur d'une réservation, je veux écrire à l'autre participant afin
d'organiser la remise du matériel.

```text
AC-01.1  Given Bob est connecté et sa réservation du vélo d'Alice est active
         When  il envoie le message « Je peux passer mardi à 18 h devant la BU ? »
         Then  le message est enregistré et apparaît dans le fil avec son nom d'affichage et
               la date d'envoi

AC-01.2  Given Alice est connectée et le fil de la réservation de Bob ne contient aucun message
         When  elle envoie un message
         Then  le message est enregistré : le prêteur peut ouvrir la discussion comme l'emprunteur

AC-01.3  Given la réservation de Bob a été clôturée (prêt terminé)
         When  Bob ou Alice envoie un message dans son fil
         Then  le message est enregistré

AC-01.4  Given la réservation de Bob a été annulée
         When  Bob ou Alice envoie un message dans son fil
         Then  le message est enregistré

AC-01.5  Given un visiteur non connecté
         When  il tente d'envoyer un message dans le fil de la réservation de Bob
         Then  le message n'est pas enregistré et il est invité à se connecter

AC-01.6  Given Carol est connectée
         When  elle tente d'envoyer un message dans le fil de la réservation de Bob
         Then  le message est refusé : seuls l'emprunteur et le prêteur de cette réservation
               peuvent y écrire, et le fil reste inchangé

AC-01.7  Given Bob est connecté
         When  il tente d'envoyer un message dans le fil d'une réservation qui n'existe pas
         Then  il voit que la réservation est introuvable

AC-01.8  Given Bob est connecté et sa réservation du vélo d'Alice existe
         When  il envoie un message sans aucun caractère
         Then  le message est refusé et le formulaire indique qu'un message fait de 1 à
               2000 caractères

AC-01.9  Given Bob est connecté et sa réservation du vélo d'Alice existe
         When  il envoie un message de 2001 caractères
         Then  le message est refusé, le formulaire indique la longueur maximale et sa saisie
               est conservée

AC-01.10 Given Bob est connecté et sa réservation du vélo d'Alice existe
         When  il envoie un message de 1 caractère, puis un message de 2000 caractères
         Then  les deux messages sont enregistrés

AC-01.11 Given Bob est connecté et sa réservation du vélo d'Alice existe
         When  il envoie un message fait d'un seul espace
         Then  le message est enregistré : les caractères sont comptés tels quels

AC-01.12 Given Bob vient d'envoyer « ok » dans le fil de sa réservation
         When  il envoie de nouveau « ok »
         Then  le fil contient deux messages « ok » : il n'y a pas de doublon dans un fil

AC-01.13 Given Bob est connecté et sa réservation du vélo d'Alice existe
         When  il envoie un message en se désignant lui-même comme étant Alice
         Then  le message est refusé et rien n'apparaît dans le fil au nom d'Alice : l'auteur
               est toujours la personne connectée
```

### US-02 — Lire le fil d'une réservation

En tant qu'emprunteur ou prêteur d'une réservation, je veux relire tout ce qui s'est dit sur cette
réservation afin de retrouver ce qui a été convenu.

```text
AC-02.1  Given Bob et Alice ont chacun écrit dans le fil de la réservation de Bob
         When  Bob ouvre le fil
         Then  il voit tous les messages, les siens et ceux d'Alice, chacun avec le nom
               d'affichage de son auteur et sa date d'envoi, du plus ancien au plus récent

AC-02.2  Given Bob et Alice ont chacun écrit dans le fil de la réservation de Bob
         When  Alice ouvre le fil
         Then  elle voit exactement les mêmes messages que Bob, dans le même ordre

AC-02.3  Given personne n'a encore écrit dans le fil de la réservation de Bob
         When  Bob ou Alice ouvre le fil
         Then  il voit « Aucun message pour l'instant » et le formulaire pour écrire

AC-02.4  Given la réservation de Bob a été clôturée ou annulée et son fil contient des messages
         When  Bob ou Alice ouvre le fil
         Then  tous les messages sont toujours visibles

AC-02.5  Given un visiteur non connecté
         When  il tente d'ouvrir le fil de la réservation de Bob
         Then  aucun message ne lui est montré et il est invité à se connecter

AC-02.6  Given Carol est connectée et le fil de la réservation de Bob contient des messages
         When  elle tente d'ouvrir ce fil
         Then  l'accès est refusé et aucun message ne lui est montré, ni leur nombre

AC-02.7  Given Bob est connecté
         When  il tente d'ouvrir le fil d'une réservation qui n'existe pas
         Then  il voit que la réservation est introuvable

AC-02.8  Given Bob a deux réservations du vélo d'Alice, avec des messages dans chaque fil
         When  il ouvre le fil de la première
         Then  il ne voit que les messages de la première : un fil par réservation

AC-02.9  Given le fil de la réservation de Bob contient des messages
         When  Bob ou Alice ouvre le fil
         Then  aucune adresse e-mail n'apparaît, ni la sienne ni celle de l'autre participant

AC-02.10 Given Bob a envoyé un message contenant des balises (« <b>mardi</b> »)
         When  Alice ouvre le fil
         Then  elle voit le texte tel que Bob l'a tapé, balises comprises, sans mise en forme
```

### US-03 — Accéder au fil depuis ma réservation

En tant qu'emprunteur ou prêteur, je veux trouver le fil à partir de la réservation concernée afin
de ne pas avoir à chercher où écrire.

```text
AC-03.1  Given Bob est connecté et a une réservation du vélo d'Alice
         When  il consulte sa réservation
         Then  un accès au fil de cette réservation lui est proposé

AC-03.2  Given Alice est connectée et son vélo a été réservé par Bob
         When  elle consulte les réservations de son vélo
         Then  un accès au fil lui est proposé pour chacune d'elles

AC-03.3  Given Carol est connectée et voit les réservations du vélo d'Alice
         When  elle regarde la réservation de Bob
         Then  aucun accès au fil de cette réservation ne lui est proposé

AC-03.4  Given un visiteur non connecté
         When  il ouvre la fiche du vélo d'Alice
         Then  aucun accès à un fil ne lui est proposé
```

## 5. Hors périmètre

Ce que cette version ne fait **pas**, volontairement.

- Modifier un message envoyé.
- Supprimer un message : ni son auteur ni l'autre participant ne peut l'effacer.
- Notifications (e-mail ou autre), compteur de messages non lus, accusé de lecture.
- Mise à jour en temps réel : il faut recharger la page pour voir un nouveau message.
- Pièces jointes, photos, mise en forme : texte seul.
- Signalement d'un message, blocage d'un utilisateur, accès d'un administrateur aux fils.
- Boîte de réception listant toutes mes conversations : on arrive au fil depuis la réservation.
- Pagination et recherche dans le fil : il s'affiche en entier.
- Écrire avant la réservation (question à un prêteur sur un objet pas encore réservé).

## 6. Évaluation technique

### 6.1. Impacts par couche

| Couche | Impact |
|---|---|
| Base de données (tables, contraintes, migration) | Une nouvelle table de messages rattachée à `reservations` (clé étrangère, `CASCADE` comme pour `avis` : le fil disparaît avec la réservation) et à `users` pour l'auteur (`RESTRICT`, comme partout : un compte est anonymisé, pas supprimé). `CHECK` nommé sur la longueur du contenu (1 à 2000), index sur la réservation pour lire un fil. Une nouvelle migration Alembic avec son `downgrade`, à la suite de `7a1135dffcdd_table_avis`. Aucune table existante modifiée, sauf décision contraire en section 7 (fil comme entité propre). |
| Modèle métier (règles, où elles sont vérifiées) | Nouveau service de messagerie : réservation existante (sinon `RessourceIntrouvable`), utilisateur emprunteur ou propriétaire de l'objet (sinon `AccesRefuse`). C'est le même test que `ReservationService.cancel` (`borrower_id` ou `item.owner_id`), à partager plutôt qu'à recopier. Aucune règle sur le statut : les trois statuts acceptent lecture et écriture. La longueur est une validation de forme (schéma Pydantic, `extra="forbid"`), doublée par le `CHECK`. La règle « l'auteur est un participant » ne peut pas être un `CHECK` simple (elle traverse `reservations` et `items`) : elle n'est garantie que par le service. |
| API (routes, codes de statut) | Deux routes sous une réservation : lire le fil, ajouter un message. `401` sans jeton, `404` réservation absente, `403` tiers, `422` message hors bornes ou champ inconnu. Pas de `409` : aucun doublon ni conflit de statut dans cette feature. Aucune entrée à ajouter dans `STATUS_PAR_EXCEPTION`, les exceptions existantes suffisent. |
| Autorisation (qui a le droit de quoi) | Lecture et écriture : emprunteur de la réservation et propriétaire de son objet, identifiés par `CurrentUser`. Tous les autres : refus. L'auteur d'un message vient du jeton, jamais du corps. |
| Frontend (écrans, formulaires) | Une page du fil (liste des messages, formulaire d'envoi, message d'erreur à côté du formulaire avec saisie conservée, comme pour les avis), deux méthodes dans `api_client.py`, un router, et un accès au fil depuis la réservation. Le contenu est échappé à l'affichage (échappement automatique de Jinja2, à ne pas désactiver). |
| Prérequis absents de l'existant | **1.** Le frontend ne sait pas dire qu'une réservation est celle de l'utilisateur connecté : `ReservationRead` n'expose pas l'emprunteur, et la fiche d'un objet liste toutes ses réservations à tout utilisateur connecté. Seul le prêteur est reconnaissable (`moi.id == item.owner.id`), et l'emprunteur seulement pour ses emprunts terminés (`mes-emprunts-termines`). Sans complément, AC-03.1 et AC-03.3 ne sont pas réalisables pour une réservation active ou annulée. **2.** Il n'existe aucune page « mes réservations » : un emprunteur ne retrouve sa réservation qu'en repassant par la fiche de l'objet. **3.** Aucune fixture de réservation annulée dans `tests/conftest.py` (il existe `reservation_active` et `emprunt_termine`). |

### 6.2. Risques

- Sécurité :
  - Accès au fil d'autrui en changeant le numéro de réservation dans l'adresse : le contrôle du
    participant doit être fait à la lecture comme à l'écriture, dans le service.
  - Le choix « introuvable » distinct du refus d'accès (décidé au cadrage) permet à un
    utilisateur connecté de savoir quels numéros de réservation existent. Ce n'est pas nouveau :
    la consultation d'une réservation le permet déjà.
  - Contenu libre affiché à un autre utilisateur : injection de HTML ou de script si
    l'échappement est contourné (AC-02.10).
  - Aucune limite d'envoi : un participant peut inonder le fil de l'autre, et rien ne permet de
    signaler ou de bloquer (hors périmètre).
  - Les messages peuvent contenir des données personnelles (numéro de téléphone, adresse) : ils
    restent en base tant que la réservation existe, sans suppression possible.
- Données existantes : aucune reprise. Les réservations déjà en base ont simplement un fil vide.
  La migration ne fait que créer une table.
- Performance : le fil est lu en entier, sans pagination. Acceptable à l'échelle d'une
  réservation entre deux personnes ; l'index sur la réservation évite de parcourir toute la table.
  Attention à ne pas charger l'auteur message par message (requête N+1).

### 6.3. Taille estimée

**M**. Une table, une migration, un service court et deux routes, sans règle de statut : le
backend seul serait un S. Ce qui fait passer à M : une nouvelle page côté frontend (la première
qui ne soit ni la fiche ni la liste des objets), le prérequis sur l'identification des
réservations de l'utilisateur connecté, et 27 critères d'acceptation à couvrir par un test chacun.

## 7. Options et compromis

Une ligne par choix structurant. La colonne « Décision » est remplie par vous, pas par l'agent.

| Question | Option A | Option B | Décision et raison |
|---|---|---|---|
| D'où ouvre-t-on le fil ? | Un lien à côté de chaque réservation sur la fiche de l'objet, là où elles sont déjà listées. Peu de travail, mais l'emprunteur doit retrouver l'objet pour retrouver son fil. | Une nouvelle page « Mes réservations » (comme emprunteur et comme prêteur) avec un lien vers chaque fil. Plus naturel, mais c'est une page et une liste de plus, proche de la boîte de réception exclue. | **A** — un lien vers le fil à côté de chaque réservation, là où elles sont déjà listées. On reste minimal et on évite la page « Mes réservations », trop proche de la boîte de réception exclue. |
| Comment le frontend sait-il qu'une réservation est la mienne ? (prérequis 1) | Ajouter à chaque réservation renvoyée une information calculée par le backend d'après le jeton (« je participe »). Pas de nouvelle route, mais on modifie un schéma existant. | Une nouvelle liste « mes réservations » côté backend, filtrée par le jeton. Aucun schéma existant modifié, et sert aussi l'option B de la ligne précédente. | **A** — un champ calculé « je participe » ajouté à chaque réservation renvoyée, d'après le jeton. Pas de nouvelle route ; la modification du schéma existant reste petite et cohérente avec le choix ci-dessus. |
| Le fil est-il une entité à part ? | Non : les messages sont rattachés directement à la réservation, le fil est l'ensemble de ses messages. Une seule table, rien à créer à la réservation. | Oui : une table de fils (un par réservation) et une table de messages. Prépare d'éventuels états du fil (lu, archivé), mais ajoute une table et une création sans besoin actuel. | **A** — les messages sont rattachés directement à la réservation, une seule table. Aucun besoin actuel d'états de fil (YAGNI). |
| Dans quel ordre afficher les messages ? | Du plus ancien au plus récent, formulaire en bas, comme une messagerie (c'est ce que suppose AC-02.1). | Du plus récent au plus ancien, comme la liste des avis. Le dernier message est visible sans défiler, mais la lecture se fait à l'envers. | **A** — du plus ancien au plus récent, formulaire en bas. C'est une messagerie, et AC-02.1 le suppose déjà. |
| Un tiers envoie un message invalide (vide ou trop long) : que voit-il ? | Le refus d'accès passe d'abord : il n'apprend rien sur les règles du fil. Demande de vérifier le droit avant la validation de forme. | L'erreur de saisie passe d'abord : c'est le comportement naturel de la validation des schémas, sans code particulier. | **A** — le refus d'accès (`403`) passe avant la validation de forme : un tiers n'apprend rien des règles du fil. Le droit se vérifie dans une dépendance, avant la lecture du corps. |
| Un message fait uniquement d'espaces est accepté (décidé) : comment l'afficher ? | Tel quel : une ligne avec l'auteur, la date et un contenu qui paraît vide. | Avec une mention visible (« message vide ») pour que le fil reste compréhensible. | **A** — affiché tel quel. Cohérent avec AC-01.11 (les caractères sont comptés tels quels) ; une mention « message vide » ajouterait de la logique inutile. |

## 8. MVP et itérations suivantes

- **MVP** : US-01 (écrire), US-02 (lire) et US-03 (accéder au fil depuis la réservation). Sans
  US-03, le fil n'est atteignable qu'en connaissant le numéro de la réservation, et l'hypothèse
  n'est pas testable.
- **V2** : indicateur de messages non lus et notification du nouveau message ; boîte de réception
  listant mes conversations.
- **Plus tard / backlog** : suppression ou modification d'un message, signalement et modération,
  limite d'envoi, pagination du fil, pièces jointes, mise à jour en temps réel, question à un
  prêteur avant la réservation.

## 9. Questions ouvertes

- Quel seuil de réussite pour la métrique (part des réservations avec un message de chaque
  participant), et sur quelle période ?
- Le signal du problème n'est pas chiffré : faut-il le vérifier (question dans une prochaine
  enquête) avant d'investir dans la V2 ?
- Si l'objet d'une réservation est supprimé, la réservation et son fil disparaissent avec lui
  (cascade en base). Est-ce acceptable de perdre ainsi des échanges sans prévenir l'autre
  participant ?
- Combien de temps conserve-t-on les messages d'une réservation terminée ou annulée, sachant
  qu'ils peuvent contenir des coordonnées personnelles ?
- Quand un compte est anonymisé, sous quel nom apparaissent ses anciens messages ?
