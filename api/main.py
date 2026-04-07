from fastapi import FastAPI
from fastapi.responses import JSONResponse
from fastapi.concurrency import run_in_threadpool
from database import get_cursor
from models import IsochroneRequest, IsochroneResponse

def _db_health_check() -> bool:
    with get_cursor() as cur:
        cur.execute("""
            SELECT 1
        """)
        return cur.fetchone() is not None
    
app = FastAPI()

@app.get("/")
async def root():
    return {"message": "Hello Mapper"}

@app.get("/health")
async def health():
    db_ok = await run_in_threadpool(_db_health_check)
    if db_ok:
        return {"status": "ok", "db": "ok"}
    return JSONResponse(
        status_code=503,
        content={"status": "error", "db": "error"}
    )

@app.post("/isochrone", response_model=IsochroneResponse)
async def isochrone(request:IsochroneRequest):
    return JSONResponse(
        status_code=501,
        content={"message": "Not implemented"}
    )