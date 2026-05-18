from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from routers import saisies, stats, auth

app = FastAPI(
    title="ForêtTrack API",
    description="API de synchronisation des saisies terrain",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(saisies.router)
app.include_router(stats.router)


@app.get("/", tags=["Health"])
def root():
    return {"status": "ok", "app": "ForêtTrack API", "version": "1.0.0"}
