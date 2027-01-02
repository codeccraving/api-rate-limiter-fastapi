from fastapi import FastAPI, Header
from fastapi.responses import JSONResponse

from app.rate_limit import Decision, check_fixed_window, check_sliding_window, check_token_bucket
from app.redis_client import redis_is_up

app = FastAPI(title="API Rate Limiter")


def build_reply(decision: Decision, message: str) -> JSONResponse:
    headers = {
        "X-RateLimit-Limit": str(decision.limit),
        "X-RateLimit-Remaining": str(decision.remaining),
        "X-RateLimit-Reset": str(decision.retry_after),
    }

    if not decision.allowed:
        headers["Retry-After"] = str(decision.retry_after)
        return JSONResponse(
            status_code=429,
            content={"detail": f"Too many requests. Try again in {decision.retry_after} seconds."},
            headers=headers,
        )

    return JSONResponse(content={"message": message}, headers=headers)


@app.get("/health")
def health():
    return {"status": "ok", "redis": "up" if redis_is_up() else "down"}


@app.get("/hello")
def hello():
    return {"message": "Hello! This route has no limit yet."}


@app.get("/fixed/hello")
def fixed_hello(x_user: str = Header(default="guest")):
    decision = check_fixed_window(x_user)
    return build_reply(decision, f"Hello {x_user}! Fixed window says OK.")


@app.get("/sliding/hello")
def sliding_hello(x_user: str = Header(default="guest")):
    decision = check_sliding_window(x_user)
    return build_reply(decision, f"Hello {x_user}! Sliding window says OK.")

@app.get("/bucket/hello")
def bucket_hello(x_user: str = Header(default="guest")):
    decision = check_token_bucket(x_user)
    return build_reply(decision, f"Hello {x_user}! Token bucket says OK.")