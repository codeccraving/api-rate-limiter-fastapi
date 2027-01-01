import os
import time
import uuid
import math
from dataclasses import dataclass

from app.redis_client import redis_client

FIXED_LIMIT = int(os.environ.get("FIXED_LIMIT", "5"))
FIXED_WINDOW_SECONDS = int(os.environ.get("FIXED_WINDOW_SECONDS", "10"))

SLIDING_LIMIT = int(os.environ.get("SLIDING_LIMIT", "5"))
SLIDING_WINDOW_SECONDS = int(os.environ.get("SLIDING_WINDOW_SECONDS", "10"))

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

def check_sliding_window(user: str) -> Decision:
    now = time.time()
    key = f"rl:sliding:{user}"

    # Throw away old requests, then count what is left
    pipe = redis_client.pipeline()
    pipe.zremrangebyscore(key, "-inf", now - SLIDING_WINDOW_SECONDS)
    pipe.zcard(key)
    _, count = pipe.execute()

    allowed = count < SLIDING_LIMIT

    if allowed:
        pipe = redis_client.pipeline()
        pipe.zadd(key, {str(uuid.uuid4()): now})
        pipe.expire(key, SLIDING_WINDOW_SECONDS)
        pipe.execute()
        count += 1

    # A place frees up when the oldest request becomes 10 seconds old
    oldest = redis_client.zrange(key, 0, 0, withscores=True)
    if oldest:
        oldest_time = oldest[0][1]
        retry_after = max(1, math.ceil(oldest_time + SLIDING_WINDOW_SECONDS - now))
    else:
        retry_after = SLIDING_WINDOW_SECONDS

    return Decision(
        allowed=allowed,
        limit=SLIDING_LIMIT,
        remaining=max(0, SLIDING_LIMIT - count),
        retry_after=retry_after,
    )