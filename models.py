# models.py
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


# ── Saisies ───────────────────────────────────────────────────

class SaisieCreate(BaseModel):
    id: str
    projet: str
    indicateur: str
    valeur: float
    unite: str = ""
    objectif: float
    zone: str = ""
    gps: Optional[str] = None
    commentaire: Optional[str] = None
    photo_paths: list[str] = Field(default_factory=list)
    photo_count: int = 0
    date_terrain: datetime


class SaisieOut(BaseModel):
    id: str
    projet: str
    indicateur: str
    valeur: float
    unite: str
    objectif: float
    zone: str
    gps: Optional[str]
    commentaire: Optional[str]
    photo_paths: list[str]
    photo_count: int
    date_terrain: datetime
    synced: bool
    synced_at: Optional[datetime]
    created_at: datetime


class StatsOut(BaseModel):
    total_saisies: int
    synced_count: int
    pending_count: int
    projets_actifs: int
    saisies_par_projet: dict[str, int]
    saisies_par_indicateur: dict[str, int]
    taux_sync: float
    cibles_atteintes: int
    cibles_manquees: int


# ── Auth ──────────────────────────────────────────────────────

class LoginRequest(BaseModel):
    telephone: str
    pin: str


class ProfilOut(BaseModel):
    id: str
    matricule: str
    nom_complet: str
    role: str
    statut: str
    direction: Optional[str] = None
    zone_affectee: Optional[str] = None
    telephone: Optional[str] = None
    email: Optional[str] = None
    date_entree_service: Optional[str] = None
    photo_url: Optional[str] = None
    anciennete_annees: Optional[int] = None
    total_saisies: int = 0
    total_zones: int = 0


class LoginResponse(BaseModel):
    success: bool
    message: str
    profil: Optional[ProfilOut] = None
    # Présents uniquement si success=True
    access_token: Optional[str] = None
    refresh_token: Optional[str] = None
    token_type: Optional[str] = None
    expires_in: Optional[int] = None   # secondes


class TokenRefreshRequest(BaseModel):
    refresh_token: str


class TokenRefreshResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "Bearer"
    expires_in: int                    # secondes