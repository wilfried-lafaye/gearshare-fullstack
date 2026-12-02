# Cas de test : chevauchement de réservations

Créneau existant : item 2, du **2026-12-10** au **2026-12-15**, statut `active`.

**Décision : deux réservations jointives ne sont pas en conflit.** Les périodes sont à fin
exclusive : une réservation qui finit le 10 et une autre qui commence le 10 se suivent sans se
recouvrir. La requête (`ReservationRepository.find_chevauchements`) est donc
`date_debut_existant < fin_demandee AND date_fin_existant > debut_demande`, en strict : elle
renvoie « vrai » exactement quand les deux périodes ont au moins un jour en commun.

| # | Cas | Créneau demandé | Attendu | Obtenu |
|---|---|---|---|---|
| 1 | Avant | 2026-12-01 → 2026-12-05 | `201` | `201` |
| 2 | Après | 2026-12-20 → 2026-12-25 | `201` | `201` |
| 3 | Chevauchement partiel au début | 2026-12-08 → 2026-12-12 | `409` | `409` |
| 4 | Chevauchement partiel à la fin | 2026-12-12 → 2026-12-18 | `409` | `409` |
| 5 | Englobant | 2026-12-05 → 2026-12-20 | `409` | `409` |
| 6a | Jointif, avant | 2026-12-05 → 2026-12-10 | `201` | `201` |
| 6b | Jointif, après | 2026-12-15 → 2026-12-18 | `201` | `201` |
| 7 | Contenu dans l'existant (bonus) | 2026-12-11 → 2026-12-13 | `409` | `409` |

## Autres codes du contrat

| Cas | Attendu | Obtenu |
|---|---|---|
| Item inexistant (`item_id` 9999) | `404` | `404` `Item 9999 introuvable` |
| Item indisponible (`disponible = false`) | `409` | `409` `Item 2 indisponible` |
| `date_fin` antérieure à `date_debut` | `422` | `422` |
| `PATCH` `{"statut": "annulee"}` sur une réservation active | `200` | `200`, statut `annulee` |
| Même `PATCH` une seconde fois | `409` | `409` `non annulable (statut : annulee)` |
| `PATCH` sur une réservation absente | `404` | `404` |
| `PATCH` `{"statut": "active"}` (statut non permis) | `422` | `422` |
| Recréer le créneau d'une réservation annulée | `201` | `201` (une annulée libère la période) |

Rejoué avec `curl` sur `http://localhost:8000/reservations` le 2026-10-27, sur un item créé pour
l'occasion puis supprimé (les réservations partent avec lui, `ON DELETE CASCADE`).
