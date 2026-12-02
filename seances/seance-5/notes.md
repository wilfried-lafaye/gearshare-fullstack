# Séance 5 : notes

comptes utilisateurs, connexion par JWT et règles de propriété, dans le backend puis dans le frontend.

## Mots de passe

- Hachage : **PBKDF2-HMAC-SHA256, 600 000 itérations, sel de 16 octets tiré avec `secrets`. Lent exprès (environ 100 ms) pour décourager les essais en masse.**
- Format : **`pbkdf2_sha256$600000$sel$condensat`. Le sel et le coût sont dans la chaîne, pas besoin de colonne à part.**
- Deux hachages du même mot de passe : **différents, car le sel est tiré à chaque appel.**
- Comparaison : **`hmac.compare_digest`, en temps constant. Un `==` renseignerait l'attaquant par sa durée.**
- Condensat malformé (le `x` de l'utilisateur de démonstration) : **`False` et pas d'exception, donc `401` et pas `500`.**
- Longueur : **12 à 128 caractères. Le maximum évite de hacher un texte énorme.**

## Jeton

- Contenu : **`sub`, `iat`, `exp`. Il se lit sans clé, donc rien de confidentiel dedans.**
- Signature : **HS256. Elle ne cache pas le contenu, elle prouve que le jeton vient du backend et n'a pas été modifié.**
- Secret : **dans `.env` seulement, généré avec `openssl rand -hex 32`. Le backend refuse de démarrer s'il est absent ou fait moins de 32 caractères.**

## Routes protégées

- `get_current_user` : **décode le jeton, puis relit l'utilisateur en base, pour refuser un compte supprimé.**
- Un seul `401` : **même message et même en-tête `WWW-Authenticate` quelle que soit la cause. Un message précis aiderait l'attaquant.**
- Identité : **`owner_id` et `borrower_id` viennent du jeton, plus du corps. Envoyés dans le corps, ils sont refusés en `422`.**

## Propriété

- Faille constatée : **avec le jeton de Bob, j'ai supprimé un item d'Alice et reçu `204`.**
- Correction : **vérification dans le service (règle métier), qui lève `AccesRefuse`, traduite en `403` par le gestionnaire de la séance 4.**
- `401` ou `403` : **`401`, on ne sait pas qui tu es. `403`, on le sait et tu n'as pas le droit.**

## Tests

Suite : **68 tests.**

- Matrice : **chaque règle testée par un anonyme, l'ayant droit et un autre utilisateur. Tableau en tête de `test_autorisations.py`.**
- Expérience du TP : **sans `CurrentUser` sur `DELETE /items/{id}`, 2 tests passent au rouge.**

## Frontend

- Jeton : **rangé dans un cookie, recopié dans l'en-tête `Authorization`. Le frontend ne le vérifie pas et n'a pas `JWT_SECRET`.**
- Client d'API : **jeton passé en paramètre, jamais stocké : `api_client` est partagé par tous les utilisateurs.**
- Cookie : **`HttpOnly`, `SameSite=Lax`, `Secure` selon `COOKIE_SECURE`, `Max-Age` égal à `expires_in`.**
- `401` du backend : **un seul gestionnaire supprime le cookie et renvoie vers `/connexion`, avec `suivant` sur un `GET`.**
- `suivant` : **limité aux chemins du site, pour éviter une redirection vers un faux site.**
- Déconnexion : **en `POST`. Elle supprime le cookie, pas le jeton.**

## Expériences de l'étape 8

- Secret faible (`JWT_SECRET=secret`) : **jeton d'Alice re-signé avec le `sub` de Bob, et `/auth/me` répond Bob. Si le vrai secret était commité, n'importe qui pourrait se faire passer pour n'importe quel utilisateur.**
- Jeton expiré (`JWT_EXPIRE_MINUTES=1`) : **`401` une fois la minute passée, retour à la page de connexion.**
- Utilisateur supprimé : **`200` avant la suppression en base, `401` après.**

## Recherche de secrets (étape 9)

- `git grep` sur `secret`, `password` et `token` : **il reste des lignes, mais ce sont des noms de variables et de fonctions, jamais une valeur.**
- `git log --all -- .env` : **rien, le `.env` n'a jamais été commité.**

## Limites connues

- Le login répond plus vite pour un email inconnu (pas de hachage) : fuite par le temps de réponse.
- Un jeton ne se révoque pas : copié, il reste valable jusqu'à son expiration (60 minutes).
- Le propriétaire peut réserver son propre matériel.
- Pas de jeton CSRF : la défense repose sur `SameSite=Lax` et l'absence de modification par `GET`.
