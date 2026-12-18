# GearShare

Plateforme de prêt de matériel entre étudiants (module E5 — Fullstack data application).

> Projet réalisé en solo, avec l'accord oral de l'enseignant.

## Agent IA utilisé

Claude Code (Anthropic), et non GitHub Copilot : choix assumé, un second LLM étant autorisé. Les échanges sont dans `prompts/`, les contrôles dans `reviews/`.

## Fonctionnalités

Chaque feature suit le même flux : fiche (`docs/features/<nom>/fiche.md`), plan validé (`plan.md`), implémentation, recette, puis revue (`reviews/`).

- **Avis sur les prêteurs** — clôture d'un prêt, dépôt d'un avis noté, réputation d'un prêteur sur la fiche d'un objet. `docs/features/avis/`, `reviews/REVIEW-avis.md`.
- **Messagerie** — fil de discussion rattaché à une réservation, entre l'emprunteur et le prêteur, pour organiser la remise. `docs/features/messagerie/`, `reviews/REVIEW-messagerie.md`.

## Démarrage

```bash
git clone https://github.com/wilfried-lafaye/gearshare-fullstack
cd gearshare-fullstack
cp .env.example .env
docker compose up
```


