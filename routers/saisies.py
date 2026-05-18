from fastapi import APIRouter, HTTPException, Query, UploadFile, File
from typing import Optional
from models import SaisieCreate, SaisieOut
import services.supabase_service as svc

router = APIRouter(prefix="/saisies", tags=["Saisies"])


@router.post("", response_model=SaisieOut, status_code=201)
def create_saisie(data: SaisieCreate):
    try:
        return svc.create_saisie(data)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("", response_model=list[SaisieOut])
def list_saisies(
    projet: Optional[str] = Query(None),
    synced: Optional[bool] = Query(None),
    limit:  int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
):
    return svc.get_all_saisies(projet=projet, synced=synced, limit=limit, offset=offset)


@router.get("/{saisie_id}", response_model=SaisieOut)
def get_saisie(saisie_id: str):
    saisie = svc.get_saisie_by_id(saisie_id)
    if not saisie:
        raise HTTPException(status_code=404, detail="Saisie introuvable")
    return saisie


@router.patch("/{saisie_id}/sync", response_model=SaisieOut)
def sync_saisie(saisie_id: str):
    saisie = svc.mark_synced(saisie_id)
    if not saisie:
        raise HTTPException(status_code=404, detail="Saisie introuvable")
    return saisie


@router.post("/{saisie_id}/photos")
async def upload_photo(saisie_id: str, file: UploadFile = File(...)):
    if file.content_type not in ("image/jpeg", "image/png", "image/webp"):
        raise HTTPException(status_code=415, detail="Format non supporté. JPEG, PNG ou WebP uniquement.")

    contents = await file.read()
    if len(contents) > 10 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Photo trop lourde (max 10 Mo)")

    try:
        url = svc.upload_photo(
            saisie_id=saisie_id,
            filename=file.filename or "photo.jpg",
            file_bytes=contents,
            content_type=file.content_type,
        )
        return {"url": url, "saisie_id": saisie_id}
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
