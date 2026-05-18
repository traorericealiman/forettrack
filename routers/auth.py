# routers/auth.py
from datetime import datetime, date, timedelta, timezone
from fastapi import APIRouter, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import JWTError, jwt
from models import LoginRequest, LoginResponse, ProfilOut, TokenRefreshRequest, TokenRefreshResponse
from config import settings
from supabase import create_client

router = APIRouter(prefix="/auth", tags=["Auth"])
bearer = HTTPBearer()

# ── Helpers JWT ───────────────────────────────────────────────

def _make_tokens(user_id: str, role: str) -> tuple[str, str]:
    """Génère access token (15 min) + refresh token (30 jours)."""
    now = datetime.now(timezone.utc)

    access_payload = {
        "sub": user_id,
        "role": role,
        "type": "access",
        "iat": now,
        "exp": now + timedelta(minutes=settings.jwt_access_minutes),
    }
    refresh_payload = {
        "sub": user_id,
        "type": "refresh",
        "iat": now,
        "exp": now + timedelta(days=settings.jwt_refresh_days),
    }

    access_token  = jwt.encode(access_payload,  settings.jwt_secret, algorithm=settings.jwt_algorithm)
    refresh_token = jwt.encode(refresh_payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)
    return access_token, refresh_token


def _decode_token(token: str, expected_type: str) -> dict:
    """Décode et valide un JWT. Lève HTTPException si invalide."""
    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
    except JWTError:
        raise HTTPException(status_code=401, detail="Token invalide ou expiré")

    if payload.get("type") != expected_type:
        raise HTTPException(status_code=401, detail=f"Type de token incorrect (attendu: {expected_type})")

    return payload


def _normalize_phone(raw: str) -> str:
    """Normalise un numéro ivoirien → 10 chiffres locaux."""
    tel = raw.strip().replace(" ", "").replace("-", "")
    if tel.startswith("+225"):
        tel = tel[4:]
    elif tel.startswith("225"):
        tel = tel[3:]
    return tel


def _build_profil(row: dict, total_saisies: int) -> ProfilOut:
    anciennete = None
    if row.get("date_entree_service"):
        entree = date.fromisoformat(row["date_entree_service"])
        anciennete = (date.today() - entree).days // 365

    return ProfilOut(
        id=str(row["id"]),
        matricule=row["matricule"],
        nom_complet=row["nom_complet"],
        role=row["role"],
        statut=row["statut"],
        direction=row.get("direction"),
        zone_affectee=row.get("zone_affectee"),
        telephone=row.get("telephone"),
        email=row.get("email"),
        date_entree_service=row.get("date_entree_service"),
        photo_url=row.get("photo_url"),
        anciennete_annees=anciennete,
        total_saisies=total_saisies,
        total_zones=0,
    )


# ── POST /auth/login ──────────────────────────────────────────

@router.post("/login", response_model=LoginResponse)
def login(data: LoginRequest):
    client = create_client(settings.supabase_url, settings.supabase_service_key)

    telephone = _normalize_phone(data.telephone)

    # 1. Récupérer tous les utilisateurs (table petite — OK)
    res = client.table("utilisateurs").select("*").execute()
    utilisateur = None
    for row in res.data:
        tel_row = _normalize_phone(row.get("telephone") or "")
        if tel_row == telephone:
            utilisateur = row
            break

    if not utilisateur:
        # Réponse générique pour ne pas révéler si le numéro existe
        return LoginResponse(success=False, message="Identifiants incorrects")

    if utilisateur.get("statut") != "actif":
        return LoginResponse(success=False, message="Compte désactivé. Contactez l'administrateur.")

    # 2. Vérifier le PIN via la fonction pgcrypto Supabase
    check = client.rpc("verify_pin", {
        "input_pin":   data.pin,
        "stored_hash": utilisateur["password_hash"],
    }).execute()

    if check.data is not True:
        return LoginResponse(success=False, message="PIN incorrect")

    # 3. Compter les saisies de cet agent
    saisies_res = client.table("saisies") \
        .select("id", count="exact") \
        .execute()
    total_saisies = saisies_res.count or 0

    # 4. Générer les tokens JWT
    access_token, refresh_token = _make_tokens(
        user_id=str(utilisateur["id"]),
        role=utilisateur["role"],
    )

    profil = _build_profil(utilisateur, total_saisies)

    return LoginResponse(
        success=True,
        message="Connexion réussie",
        profil=profil,
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="Bearer",
        expires_in=settings.jwt_access_minutes * 60,
    )


# ── POST /auth/refresh ────────────────────────────────────────

@router.post("/refresh", response_model=TokenRefreshResponse)
def refresh_token(body: TokenRefreshRequest):
    payload = _decode_token(body.refresh_token, expected_type="refresh")
    user_id = payload["sub"]

    # Vérifier que l'utilisateur existe encore et est actif
    client = create_client(settings.supabase_url, settings.supabase_service_key)
    res = client.table("utilisateurs").select("id, role, statut").eq("id", user_id).execute()

    if not res.data:
        raise HTTPException(status_code=401, detail="Utilisateur introuvable")

    user = res.data[0]
    if user["statut"] != "actif":
        raise HTTPException(status_code=403, detail="Compte désactivé")

    access_token, new_refresh = _make_tokens(user_id=user_id, role=user["role"])

    return TokenRefreshResponse(
        access_token=access_token,
        refresh_token=new_refresh,
        token_type="Bearer",
        expires_in=settings.jwt_access_minutes * 60,
    )


# ── POST /auth/logout ─────────────────────────────────────────

@router.post("/logout", status_code=200)
def logout():
    # Stateless JWT — la révocation se fait côté client (suppression du token)
    # Pour une révocation serveur, ajouter une blacklist Redis.
    return {"message": "Déconnexion réussie"}


# ── GET /auth/me ──────────────────────────────────────────────

@router.get("/me", response_model=ProfilOut)
def get_me(credentials: HTTPAuthorizationCredentials = Depends(bearer)):
    payload = _decode_token(credentials.credentials, expected_type="access")
    user_id = payload["sub"]

    client = create_client(settings.supabase_url, settings.supabase_service_key)
    res = client.table("utilisateurs").select("*").eq("id", user_id).execute()

    if not res.data:
        raise HTTPException(status_code=404, detail="Profil introuvable")

    user = res.data[0]
    if user["statut"] != "actif":
        raise HTTPException(status_code=403, detail="Compte désactivé")

    saisies_res = client.table("saisies").select("id", count="exact").execute()
    total_saisies = saisies_res.count or 0

    return _build_profil(user, total_saisies)