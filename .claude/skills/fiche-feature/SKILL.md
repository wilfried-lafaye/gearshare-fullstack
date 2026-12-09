---
name: fiche-feature
description: Rédige la fiche d'une nouvelle fonctionnalité de GearShare dans
  docs/features/<nom>/fiche.md. À utiliser quand on demande de cadrer, spécifier,
  décrire, écrire la spec ou rédiger la PRD d'une feature, avant tout plan ou tout code.
---

# Rédiger une fiche feature

1. Ne rédige rien tout de suite. Pose d'abord des questions, une série à la fois, sur :
   le problème, les utilisateurs, les cas de refus, ce qui est hors périmètre.
2. Lis le code concerné (modèles, services, routers) pour remplir l'évaluation technique.
   Signale explicitement tout prérequis absent de l'existant.
3. Remplis docs/templates/fiche-feature.md et écris le résultat dans
   docs/features/<nom>/fiche.md.
4. Dans la section « Options et compromis », propose des options mais laisse la colonne
   « Décision » vide : c'est à moi de trancher.
5. Chaque user story a au moins un critère de refus (non connecté, pas le droit, ressource
   absente, doublon, donnée invalide, selon ce qui s'applique).
6. Les critères d'acceptation décrivent ce que voit l'utilisateur. Ils ne mentionnent ni route,
   ni code HTTP, ni nom de table : cela relève du plan.
7. Numérote les stories `US-01`, `US-02`... et les critères `AC-01.1`, `AC-01.2`... Ces numéros
   servent ensuite à nommer les tests.
8. Le problème de la section 1 est formulé sans solution. Si ma demande contient déjà une
   solution, reformule le problème et fais-le-moi confirmer.
9. Laisse le statut à « brouillon ». N'écris ni plan ni code, et ne modifie aucun autre fichier
   que la fiche.
