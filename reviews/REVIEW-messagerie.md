# Review : feature « messagerie : fil de discussion par réservation »

Agent utilisé : Claude Code, et non GitHub Copilot (Copilot est l'agent par défaut du cours, Claude Code est accepté). Journal des prompts : à compléter par l'auteur (`prompts/`). Pull request : `feature/messagerie` vers `main` (à ouvrir).

Qui a fait quoi, les 2026-12-17 et 2026-12-18 :

- **La fiche** : session Claude Code interactive (skill `fiche-feature`). Le problème, le hors périmètre et les décisions ont été tranchés par moi au fil de l'entretien.
- **Le plan** : agent `planificateur` (`.claude/agents/planificateur.md`), dans un contexte neuf. Les cinq questions ouvertes de sa section 7 ont été tranchées par moi, puis écrites dans le plan.
- **L'implémentation** des huit étapes : une session Claude Code, en un bloc et non étape par étape.
- **Le correctif de la décision 4** (refus du caractère nul `\u0000`) : repéré en relecture avant le relecteur, corrigé par une session Claude Code dédiée.
- **La revue** : agent `relecteur` (`.claude/agents/relecteur.md`), lancé dans un contexte neuf qui n'a vu ni l'écriture du plan ni celle du code. Il a lu la fiche, le plan et `git diff main...feature/messagerie`, et lancé `pytest`.
- **La recette navigateur, la mutation testing et ce document** : une session Claude Code, à ma demande. Ce n'est pas moi qui les ai écrits.
- **La relecture du diff complet par moi** : à faire avant le merge.

## Défauts remontés par le relecteur

Aucun défaut bloquant ni important. La feature est conforme à la fiche et au plan. Deux points mineurs, ni l'un ni l'autre un défaut :

| # | Point | Décision |
|---|---|---|
| 1 | `models/message.py` : la contrainte `CHECK` est nommée `"contenu_longueur"` (la `NAMING_CONVENTION` ajoute le préfixe → `ck_messages_contenu_longueur`), alors que les clés étrangères du même modèle écrivent leur nom complet en dur (`fk_messages_reservation`). Deux styles dans un même fichier. | Écarté. Les deux produisent le nom attendu, vérifié par la migration et par `test_message_hors_bornes_refuse_par_la_base`. Purement cosmétique. |
| 2 | La route `POST` vérifie l'accès deux fois par écriture : via la dépendance `verifier_acces_au_fil`, puis via `MessageService.create` qui rappelle `verifier_acces`. | Écarté. Volontaire et documenté : le contrôle ne doit pas dépendre de la façon dont la route est déclarée. Acceptable à l'échelle d'un fil. |

## Décision repérée avant le relecteur

Relevée pendant la relecture, corrigée avant que le relecteur ne tourne (il a donc vu le code déjà correct).

- **Caractère nul (décision 4).** Un contenu contenant `\u0000` passait la validation de longueur mais était refusé par PostgreSQL, ce qui finissait en `500` (même trou que le commentaire d'un avis). `MessageCreate` le refuse désormais en `422` avec le message de longueur, couvert par `test_message_avec_caractere_nul_renvoie_422` (nul seul et au milieu d'un texte). Le plan (section 7, question 4) est mis à jour.

## Les tests passent-ils au rouge quand on casse la règle ?

Chaque ligne : la règle cassée dans le code, les tests tombés en échec, puis le fichier restauré par `git checkout`. Code monté en volume dans le conteneur, donc vu en direct par `pytest`.

| Règle cassée | Tests passés au rouge |
|---|---|
| Contrôle du participant retiré de `MessageService.verifier_acces` | les 6 tests `test_ac_01_6_*` et `test_ac_02_6` |
| Refus de `\u0000` retiré de `MessageCreate` | `test_message_avec_caractere_nul_renvoie_422` (2 cas) |
| Dépendance `verifier_acces_au_fil` retirée du `POST` | `test_ac_01_6_tiers_avec_message_invalide_renvoie_403_et_non_422` (4 cas) |
| Tri `created_at ASC` inversé en `DESC` | `test_ac_02_1_..._du_plus_ancien_au_plus_recent` |
| `extra="forbid"` passé à `ignore` sur `MessageCreate` | `test_ac_01_13_auteur_dans_le_corps_renvoie_422` |
| Borne du `CHECK` portée de 2000 à 100000 | `test_message_hors_bornes_refuse_par_la_base` |
| `ON DELETE CASCADE` passé à `RESTRICT` sur `fk_messages_reservation` | `test_supprimer_un_objet_supprime_ses_reservations_et_leurs_messages` |

À noter : la règle « l'auteur est un participant » n'est garantie que par le service (elle traverse `reservations` et `items`, pas de `CHECK` possible), et la première ligne le prouve. La longueur, elle, est protégée deux fois : par le schéma (`MessageCreate`) et par le `CHECK` en base.

## Recette

- `grep "def test_ac_" backend/tests/test_messagerie.py` : 28 tests pour les 27 critères (AC-01.6 en a deux).
- `docker compose run --rm backend pytest` : 160 tests réussis (115 avant la feature). Aucun test existant modifié ni affaibli : les diffs de `conftest.py`, `test_reservations.py` et `test_autorisations.py` ne contiennent que des ajouts.
- Recette manuelle de la section 6 du plan : jouée en deux temps. L'implémentation l'a d'abord déroulée par requêtes HTTP. Les trois points qui ne se vérifient qu'à l'écran — rendu visuel, point 12 (cookie supprimé en cours de route, l'envoi redirige vers la connexion et le message n'est pas enregistré), lien « Discussion » sur une ligne « Annulée » — ont ensuite été vérifiés par une session Claude Code pilotant Chrome, avec des comptes de test. L'échappement des balises (AC-02.10) a été confirmé sur le HTML rendu par le frontend : `<script>` ressort échappé en `&lt;script&gt;`, aucune alerte.

## Limites connues

- La route `POST` lit la réservation deux fois par écriture (dépendance puis service). Choix de sûreté assumé.
- Les parties « écran » des critères n'ont pas de test automatisé, seulement la recette (décision 1, pas de tests frontend dans le projet). L'échappement HTML, seul vrai risque de sécurité, ne repose que sur Jinja2 (`{{ }}` sans `|safe`) et la recette.
- Un retour à la ligne d'un `textarea` compte pour deux caractères : un message de 1990 caractères avec 20 retours est refusé (décision 2, assumé).
- La date d'un message s'affiche sans l'heure (décision 3).
- Au-delà de 100 réservations sur un objet, les suivantes ne sont pas listées, donc sans lien vers leur fil (limite héritée du plan des avis).
- `DeprecationWarning` (starlette) et `SAWarning` (rollback après `IntegrityError` attendue) préexistants, sans effet sur les résultats.
- La recette a laissé dans la base de développement des comptes, un objet et des réservations de test ; à nettoyer pour une base propre.

## Écarts au TP

- **Implémentation étape par étape avec relecture entre chaque** : non tenu. Les huit étapes ont été implémentées en un bloc ; la relecture a eu lieu après, sur l'ensemble, avant tout commit.
- **Un commit par étape du plan** : non tenu. Trois commits par couche (docs, backend, frontend).
- **Relecture par un membre du groupe** : je travaille seul.
