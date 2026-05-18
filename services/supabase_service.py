import uuid
from datetime import datetime, timezone
from typing import Optional

from supabase import create_client, Client
from config import settings
from models import SaisieCreate, SaisieOut, StatsOut

TABLE = "saisies"


def get_client() -> Client:
    return create_client(settings.supabase_url, settings.supabase_service_key)


def _row_to_saisie(row: dict) -> SaisieOut:
    return SaisieOut(
        id=row["id"],
        projet=row["projet"],
        indicateur=row["indicateur"],
        valeur=row["valeur"],
        unite=row.get("unite") or "",
        objectif=row["objectif"],
        zone=row.get("zone") or "",
        gps=row.get("gps"),
        commentaire=row.get("commentaire"),
        photo_paths=row.get("photo_paths") or [],
        photo_count=row.get("photo_count") or 0,
        date_terrain=row["date_terrain"],
        synced=bool(row.get("synced", False)),
        synced_at=row.get("synced_at"),
        created_at=row["created_at"],
    )


# ── CREATE ────────────────────────────────────────────────────
def create_saisie(data: SaisieCreate) -> SaisieOut:
    client = get_client()
    now = datetime.now(timezone.utc).isoformat()

    payload = {
        "id":           data.id,
        "projet":       data.projet,
        "indicateur":   data.indicateur,
        "valeur":       data.valeur,
        "unite":        data.unite,
        "objectif":     data.objectif,
        "zone":         data.zone,
        "gps":          data.gps,
        "commentaire":  data.commentaire,
        "photo_paths":  data.photo_paths,
        "photo_count":  data.photo_count,
        "date_terrain": data.date_terrain.isoformat(),
        "synced":       False,
        "synced_at":    None,
        "created_at":   now,
    }

    res = client.table(TABLE).insert(payload).execute()
    return _row_to_saisie(res.data[0])


# ── GET ALL ───────────────────────────────────────────────────
def get_all_saisies(
    projet: Optional[str] = None,
    synced: Optional[bool] = None,
    limit: int = 100,
    offset: int = 0,
) -> list[SaisieOut]:
    client = get_client()
    query = client.table(TABLE).select("*").order("date_terrain", desc=True)

    if projet:
        query = query.eq("projet", projet)
    if synced is not None:
        query = query.eq("synced", synced)

    query = query.range(offset, offset + limit - 1)
    res = query.execute()
    return [_row_to_saisie(r) for r in res.data]


# ── GET BY ID ─────────────────────────────────────────────────
def get_saisie_by_id(saisie_id: str) -> Optional[SaisieOut]:
    client = get_client()
    res = client.table(TABLE).select("*").eq("id", saisie_id).execute()
    if not res.data:
        return None
    return _row_to_saisie(res.data[0])


# ── MARK SYNCED ───────────────────────────────────────────────
def mark_synced(saisie_id: str) -> Optional[SaisieOut]:
    client = get_client()
    now = datetime.now(timezone.utc).isoformat()
    res = (
        client.table(TABLE)
        .update({"synced": True, "synced_at": now})
        .eq("id", saisie_id)
        .execute()
    )
    if not res.data:
        return None
    return _row_to_saisie(res.data[0])


# ── UPLOAD PHOTO ──────────────────────────────────────────────
def upload_photo(saisie_id: str, filename: str, file_bytes: bytes, content_type: str) -> str:
    client = get_client()
    bucket = settings.supabase_storage_bucket

    ext = filename.rsplit(".", 1)[-1] if "." in filename else "jpg"
    storage_path = f"{saisie_id}/{uuid.uuid4()}.{ext}"

    client.storage.from_(bucket).upload(
        path=storage_path,
        file=file_bytes,
        file_options={"content-type": content_type},
    )

    public_url = client.storage.from_(bucket).get_public_url(storage_path)

    row = client.table(TABLE).select("photo_paths, photo_count").eq("id", saisie_id).execute()
    if not row.data:
        raise ValueError(f"Saisie {saisie_id} introuvable")

    existing: list = row.data[0].get("photo_paths") or []
    existing.append(public_url)

    client.table(TABLE).update({
        "photo_paths": existing,
        "photo_count": len(existing),
    }).eq("id", saisie_id).execute()

    return public_url


# ── STATS ─────────────────────────────────────────────────────
def get_stats() -> StatsOut:
    client = get_client()
    res = client.table(TABLE).select("*").execute()
    rows = res.data

    total     = len(rows)
    synced_n  = len([r for r in rows if r.get("synced")])
    pending_n = total - synced_n

    projets: dict[str, int] = {}
    indicateurs: dict[str, int] = {}
    cibles_ok = 0
    cibles_ko = 0

    for r in rows:
        p = r.get("projet", "Inconnu")
        projets[p] = projets.get(p, 0) + 1

        ind = r.get("indicateur", "Inconnu")
        indicateurs[ind] = indicateurs.get(ind, 0) + 1

        valeur   = r.get("valeur", 0) or 0
        objectif = r.get("objectif", 1) or 1
        if valeur >= objectif:
            cibles_ok += 1
        else:
            cibles_ko += 1

    return StatsOut(
        total_saisies=total,
        synced_count=synced_n,
        pending_count=pending_n,
        projets_actifs=len(projets),
        saisies_par_projet=projets,
        saisies_par_indicateur=indicateurs,
        taux_sync=round((synced_n / total) * 100, 1) if total > 0 else 0.0,
        cibles_atteintes=cibles_ok,
        cibles_manquees=cibles_ko,
    )
