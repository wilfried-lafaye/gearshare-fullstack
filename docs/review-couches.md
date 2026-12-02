# Review des couches : verticale `reservations`

Relue le 2026-10-27 par l'auteur du code, avec des commandes lancées dans `backend/app` : ce n'est
pas la relecture croisée d'un autre binôme, qui reste à faire.

| Point de contrôle | OK / KO | Ce que j'ai corrigé |
|---|---|---|
| Aucun SQL ni requête SQLAlchemy dans le router | OK | `grep -nE "select\(\|\.execute\|\.query\|Session\|db\." routers/*.py` : aucun résultat. |
| Aucune `HTTPException` dans le service (uniquement les exceptions métier) | OK | `grep -rn HTTPException services` : aucun résultat. |
| Aucun `commit()` dans le repository | OK | `grep -rn commit repositories` : seulement deux docstrings. Les écritures font `flush()`. |
| `response_model` sur les 4 routes | OK | 4 occurrences dans `routers/reservations.py`. |
| Schéma de lecture construit depuis l'objet SQLAlchemy, sans champ interne | OK | `ReservationRead` (`from_attributes=True`) : ni `borrower_id` ni relation. |
| La requête de chevauchement couvre les cinq cas, y compris l'englobant | OK | Les cinq cas, le jointif et un cas « contenu » sont rejoués dans `cas-tests-chevauchement.md`. |
| Pas de f-string dans une requête SQL | OK | `grep -rnE "text\(f\|execute\(f" .` : aucun résultat. Les requêtes utilisent `select()` et des comparaisons. |
| Pas de N+1 sur `GET /reservations` (si la relation `item` est chargée) | OK, sans objet | `ReservationRead` n'expose aucune relation : une seule requête de liste. À revoir si on y ajoute l'item. |
| Migration relue, `downgrade()` testé | OK | Le modèle n'a pas changé : `alembic check` répond « No new upgrade operations detected », donc pas de nouvelle migration. Le `downgrade()` de la migration initiale a été testé à l'étape 3. |
| Aucune dépendance ajoutée sans justification | OK | Aucune dépendance ajoutée à l'étape 7. |

## Défauts trouvés en construisant la verticale

- Les méthodes de listing des repositories s'appelaient `list` : dans la classe, ce nom masquait le
  type `list[...]` des annotations de la méthode suivante (`TypeError: 'function' object is not
  subscriptable` au démarrage). Renommées `find` dans `ItemRepository` et `ReservationRepository`.
