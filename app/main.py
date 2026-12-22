from fastapi import FastAPI
from app.redis_client import redis_is_up

app = FastAPI(title="API Rate Limiter")

@app.get("/health")
def health():
    return {"status": "ok", "redis": "up" if redis_is_up() else "down"}


@app.get("/hello")
def hello():
    return {"message": "Hello! This route has no limit yet."}