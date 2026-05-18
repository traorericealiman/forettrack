from fastapi import APIRouter, HTTPException
from models import StatsOut
import services.supabase_service as svc

router = APIRouter(prefix="/stats", tags=["Dashboard"])


@router.get("", response_model=StatsOut)
def get_stats():
    try:
        return svc.get_stats()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
