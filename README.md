# Mini-projet 3 : pipeline CI/CD avec GitHub Actions

[![CI/CD - build & push Docker Hub](https://github.com/spidermiriki/github-actions-cicd/actions/workflows/docker-publish.yml/badge.svg)](https://github.com/spidermiriki/github-actions-cicd/actions/workflows/docker-publish.yml)

HEH · Bac 3 · Q1 · Programmation réseau

À chaque `git push`, un workflow GitHub Actions :

1. **teste** l'application (pytest) ;
2. **construit** automatiquement son image Docker ;
3. **publie** (push) l'image sur **Docker Hub** ;
4. **vérifie** l'image publiée : il la retélécharge, la lance et interroge `/health`.

Les identifiants Docker Hub ne sont jamais écrits dans le code : ils viennent des **secrets GitHub** du dépôt (`DOCKERHUB_USERNAME`, `DOCKERHUB_TOKEN`).

![Application](docs/screenshots/app.png)

## Consignes et réalisation

| Consigne | Où c'est fait |
|---|---|
| Construire automatiquement une image Docker de l'application | job `build-and-push`, action `docker/build-push-action` + [Dockerfile](Dockerfile) |
| Publier (push) l'image sur Docker Hub | `push: true` après `docker/login-action` |
| Déclencher le workflow à chaque push | `on: push` dans [.github/workflows/docker-publish.yml](.github/workflows/docker-publish.yml) |
| Utiliser des secrets GitHub pour les identifiants Docker Hub | `${{ secrets.DOCKERHUB_USERNAME }}` et `${{ secrets.DOCKERHUB_TOKEN }}` |

En plus : tests avant le build (une image n'est publiée que si les tests passent), cache des couches Docker entre deux runs, tags multiples et vérification de l'image publiée.

## Architecture du pipeline

```mermaid
flowchart LR
    dev[git push] --> gh[GitHub]
    gh -->|déclenche| t
    subgraph wf[Workflow GitHub Actions sur un runner ubuntu-latest]
        t[Job test<br/>pytest] -->|needs| b[Job build-and-push<br/>login · build · push]
        b --> s[Test de l'image publiée<br/>docker run + /health]
    end
    sec[(Secrets GitHub<br/>DOCKERHUB_USERNAME<br/>DOCKERHUB_TOKEN)] -.-> b
    b -->|docker push| hub[(Docker Hub<br/>utilisateur/heh-cicd-app)]
    hub -->|docker pull| s
```

## Contenu du dépôt

| Fichier | Rôle |
|---|---|
| [app/main.py](app/main.py) | Application web Flask : page d'accueil, `/api/info`, `/health` |
| [app/templates/index.html](app/templates/index.html) | Page qui affiche la version, le commit, le conteneur et son IP |
| [tests/test_app.py](tests/test_app.py) | Tests pytest lancés par le pipeline |
| [requirements.txt](requirements.txt) | Dépendances de l'application (Flask, Gunicorn) |
| [requirements-dev.txt](requirements-dev.txt) | + pytest pour les tests |
| [Dockerfile](Dockerfile) | Image `python:3.13-slim`, utilisateur non-root, `HEALTHCHECK`, Gunicorn |
| [.dockerignore](.dockerignore) | Fichiers exclus du contexte de build |
| [.github/workflows/docker-publish.yml](.github/workflows/docker-publish.yml) | Le pipeline CI/CD |

L'application affiche le **commit** et le **numéro de run** qui ont produit l'image : on voit tout de suite quelle version tourne.

## Le workflow, étape par étape

| Étape | Action | Ce qu'elle fait |
|---|---|---|
| Déclencheur | `on: push`, `workflow_dispatch` | Chaque push, sur toutes les branches, ou à la main |
| Job `test` | `actions/checkout`, `actions/setup-python` | Récupère le code, installe Python 3.13 et les dépendances, lance `pytest` |
| Job `build-and-push` | `needs: test` | Ne démarre que si les tests passent |
| Connexion | `docker/login-action` | Se connecte à Docker Hub avec les secrets |
| Buildx | `docker/setup-buildx-action` | Active BuildKit (cache, build moderne) |
| Tags | `docker/metadata-action` | Calcule les tags et les labels OCI |
| Build & push | `docker/build-push-action` | Construit l'image, injecte commit/version/date, la pousse sur Docker Hub |
| Vérification | script shell | `docker pull` de l'image publiée, `docker run`, `curl /health` |

### Résultat d'un run

![Run GitHub Actions réussi](docs/screenshots/actions-run.png)

Les deux jobs s'enchaînent : `Build & push de l'image` ne démarre que si `Tests unitaires` a réussi. La dernière étape retélécharge l'image publiée et l'interroge :

```text
Status: Downloaded newer image for ***/heh-cicd-app:sha-a8d4b13
{"status":"ok"}
{"app":"heh-cicd-app","build_date":"2026-12-24T15:24:07.221Z","commit":"a8d4b13f0bb2af0521b98e4ecea3392811ceadb5","hostname":"1f8d96c1b744","ip":"172.17.0.3","python":"3.13.18","uptime_seconds":0,"version":"2"}
```

Le nom d'utilisateur Docker Hub apparaît en `***` : GitHub masque la valeur des secrets dans les logs.

### Tags publiés

| Tag | Quand | Exemple |
|---|---|---|
| `latest` | push sur la branche par défaut (`main`) | `utilisateur/heh-cicd-app:latest` |
| nom de branche | chaque push | `utilisateur/heh-cicd-app:main` |
| `sha-<commit>` | chaque push | `utilisateur/heh-cicd-app:sha-1a2b3c4` |

Le tag `sha-…` est **immuable** : il désigne exactement un commit, utile pour revenir à une version précise.

## Mise en place

### 1. Créer un jeton d'accès Docker Hub

Sur [hub.docker.com](https://hub.docker.com) : **Account settings → Personal access tokens → Generate new token**, avec les droits **Read & Write**. On utilise un jeton plutôt que le mot de passe : il peut être révoqué à tout moment et ses droits sont limités.

### 2. Ajouter les secrets dans le dépôt GitHub

**Settings → Secrets and variables → Actions → New repository secret** :

| Nom | Valeur |
|---|---|
| `DOCKERHUB_USERNAME` | le nom d'utilisateur Docker Hub |
| `DOCKERHUB_TOKEN` | le jeton créé à l'étape 1 |

Ou en ligne de commande (la valeur est demandée sans s'afficher) :

```bash
gh secret set DOCKERHUB_USERNAME
gh secret set DOCKERHUB_TOKEN
```

### 3. Pousser

```bash
git push
```

Le run apparaît dans l'onglet **Actions** du dépôt ; l'image apparaît ensuite sur Docker Hub dans le dépôt `heh-cicd-app` (créé automatiquement au premier push).

### 4. Utiliser l'image publiée

```bash
docker run -d -p 8000:8000 <utilisateur-dockerhub>/heh-cicd-app:latest
```

Puis ouvrir http://localhost:8000.

## Tester en local (sans GitHub)

```bash
# Tests
python -m venv .venv && . .venv/bin/activate      # Windows : .venv\Scripts\activate
pip install -r requirements-dev.txt
pytest -v

# Image
docker build -t heh-cicd-app:local .
docker run --rm -p 8000:8000 heh-cicd-app:local
curl http://localhost:8000/health                 # {"status":"ok"}
```

## Sécurité

- Les secrets sont **chiffrés** par GitHub, **masqués** (`***`) dans les logs, et ne sont pas transmis aux workflows lancés depuis un fork.
- Le workflow n'a que la permission `contents: read` sur le dépôt.
- L'image tourne avec un utilisateur **non-root** (`appuser`).
- Jeton Docker Hub plutôt que mot de passe : révocable, droits limités.

## Limites et améliorations possibles

- Image pour `linux/amd64` seulement : ajouter `docker/setup-qemu-action` et `platforms: linux/amd64,linux/arm64` pour une image multi-architecture.
- Publier aussi sur les pull requests sans pousser (`push: false`) pour valider le build.
- Scanner l'image (Trivy, Docker Scout) avant de la publier.
- Tags de version sémantique (`v1.2.0`) déclenchés par un `git tag`.
- Étape de déploiement (CD complet) : mettre à jour un cluster Kubernetes avec la nouvelle image.
