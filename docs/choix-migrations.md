# Choix : comment appliquer les migrations au démarrage

## Réponses aux quatre questions

Les réponses 1 et 2 ont été observées en lançant la pile ; les réponses 3 et 4 sont un
raisonnement, non testé.

**1. Que se passe-t-il au deuxième `docker compose up`, quand la base est déjà à jour ?**
Le service `migrate` est relancé, `alembic upgrade head` compare la table `alembic_version`
(`9f4c3a297376`) à la dernière révision, ne trouve rien à appliquer (aucune ligne « Running
upgrade » dans ses logs) et se termine avec le code 0. Le backend démarre ensuite normalement.

**2. Si une migration échoue, que voit-on ? Le backend démarre-t-il quand même ?**
Non. Avec une commande `migrate` volontairement cassée (`exit 1`), `docker compose ps -a` affiche
`migrate  Exited (1)`, et `backend` et `frontend` restent à l'état `Created` : ils ne démarrent
jamais. `docker compose up` s'arrête sur `service "migrate" didn't complete successfully: exit 1`,
et `docker compose logs migrate` montre le message d'Alembic. L'échec est visible au bon endroit,
et l'API ne tourne jamais sur un schéma à moitié migré.

**3. Trois instances du backend démarrent en même temps sur une base pas encore migrée ?**
Avec le service `migrate`, une seule migration tourne, quel que soit le nombre d'instances : elles
attendent toutes la même fin de `migrate`. Avec un `entrypoint.sh`, chaque instance lancerait
`alembic upgrade head` en même temps : plusieurs `CREATE TABLE` simultanés, dont certains
échoueraient (« relation already exists ») et feraient tomber l'instance concernée.

**4. Le backend tourne en `--reload` : l'option fonctionne-t-elle toujours ?**
Oui. `--reload` ne redémarre qu'`uvicorn` quand le code change : la migration ne se rejoue pas et
n'a pas besoin de le faire. Limite : une nouvelle migration créée pendant que la pile tourne n'est
pas appliquée toute seule, il faut lancer `docker compose up migrate` (le service monte
`backend/alembic` et `backend/app`, donc sans reconstruire l'image).

## Choix : le service `migrate` (option 2)

La migration est une tâche ponctuelle, pas une partie du serveur web : la mettre dans son propre
service la rend visible (`docker compose ps -a`, ses propres logs), empêche le backend de démarrer
si elle échoue (question 2) et évite que plusieurs instances migrent en même temps (question 3).
Le prix est un service de plus dans `docker-compose.yml` et la condition
`service_completed_successfully` dans le `depends_on` du backend.
