# ForêtTrack API — FastAPI + Supabase

## Structure
```
foret_track_api/
├── main.py                    # Point d'entrée FastAPI
├── config.py                  # Variables d'environnement
├── models.py                  # Schémas Pydantic
├── requirements.txt
├── supabase_schema.sql        # À exécuter dans Supabase SQL Editor
├── flutter_api_service.dart   # Service Flutter (à copier dans lib/data/)
├── routers/
│   ├── saisies.py             # Endpoints saisies
│   └── stats.py               # Endpoint dashboard
└── services/
    └── supabase_service.py    # Logique DB + Storage
```

## 1. Supabase — Setup

### Base de données
1. Aller sur https://supabase.com > ton projet > SQL Editor
2. Coller et exécuter le contenu de `supabase_schema.sql`

### Storage (bucket photos)
1. Supabase > Storage > New bucket
2. Nom : `photos`
3. Public : **OUI** ✅

### Récupérer les clés
- `SUPABASE_URL` : Settings > API > Project URL
- `SUPABASE_SERVICE_KEY` : Settings > API > service_role (secret) ⚠️

---

## 2. Lancer en local

```bash
# Cloner / aller dans le dossier
cd foret_track_api

# Installer les dépendances
pip install -r requirements.txt

# Créer le fichier .env
cp .env.example .env
# → Remplir SUPABASE_URL et SUPABASE_SERVICE_KEY

# Lancer l'API
uvicorn main:app --reload --port 8000
```

Documentation interactive : http://localhost:8000/docs

---

## 3. Déploiement Railway (recommandé, gratuit)

```bash
# Installer Railway CLI
npm install -g @railway/cli

# Login
railway login

# Créer le projet
railway init

# Ajouter les variables d'env dans Railway Dashboard :
# SUPABASE_URL, SUPABASE_SERVICE_KEY, SUPABASE_STORAGE_BUCKET

# Déployer
railway up
```

Ou via GitHub : connecter le repo sur https://railway.app, 
les variables d'env se configurent dans Settings > Variables.

---

## 4. Endpoints

| Méthode | URL                        | Description                  |
|---------|----------------------------|------------------------------|
| GET     | `/`                        | Health check                 |
| POST    | `/saisies`                 | Créer une saisie             |
| GET     | `/saisies`                 | Lister (filtres optionnels)  |
| GET     | `/saisies/{id}`            | Détail d'une saisie          |
| PATCH   | `/saisies/{id}/sync`       | Marquer comme synced         |
| POST    | `/saisies/{id}/photos`     | Uploader une photo           |
| GET     | `/stats`                   | Stats dashboard              |

### Filtres GET /saisies
```
?projet=Bois de vène — Pale / Boundiali
?synced=false
?limit=50&offset=0
```

---

## 5. Flutter — intégration

1. Copier `flutter_api_service.dart` dans `lib/data/`
2. Ajouter `http` dans `pubspec.yaml` :
   ```yaml
   dependencies:
     http: ^1.2.0
   ```
3. Remplacer `_baseUrl` par ton URL Railway/Render
4. Ajouter `getPending()` dans `SaisieRepository` :
   ```dart
   Future<List<Saisie>> getPending() async {
     final db = await _db.database;
     final rows = await db.query('saisies', where: 'synced = 0');
     return rows.map(_rowToSaisie).toList();
   }
   ```
5. Appeler `SyncService().syncPending()` au démarrage de l'app ou 
   quand la connexion revient (écouter `Connectivity().onConnectivityChanged`)
