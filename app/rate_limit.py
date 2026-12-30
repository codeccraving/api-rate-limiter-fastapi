import os
import time
from dataclasses import dataclass

from app.redis_client import redis_client

FIXED_LIMIT = int(os.environ.get("FIXED_LIMIT", "5"))
FIXED_WINDOW_SECONDS = int(os.environ.get("FIXED_WINDOW_SECONDS", "10"))


@dataclass
class Decision:
    allowed: bool
    limit: int
    remaining: int
    retry_after: int


def check_fixed_window(user: str) -> Decision:
    now = time.time()
    board_number = int(now // FIXED_WINDOW_SECONDS)
    key = f"rl:fixed:{user}:{board_number}"

    pipe = redis_client.pipeline()
    pipe.incr(key)
    pipe.expire(key, FIXED_WINDOW_SECONDS)
    count, _ = pipe.execute()

    seconds_left = FIXED_WINDOW_SECONDS - int(now % FIXED_WINDOW_SECONDS)

    return Decision(
        allowed=count <= FIXED_LIMIT,
        limit=FIXED_LIMIT,
        remaining=max(0, FIXED_LIMIT - count),
        retry_after=seconds_left,
    )