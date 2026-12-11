import os

import redis

# Connection is opened lazily on first use; timeouts keep a missing Redis from
# hanging a request.
r = redis.Redis(
    host=os.getenv("REDIS_HOST", "redis"),
    port=int(os.getenv("REDIS_PORT", "6379")),
    decode_responses=True,
    socket_connect_timeout=2,
    socket_timeout=2,
)


def redis_ready():
    """True if Redis answers a ping."""
    try:
        return bool(r.ping())
    except redis.exceptions.RedisError:
        return False


def cycle(payload):
    """Cold-Fold core operator. Raises redis.exceptions.RedisError if Redis is unavailable."""
    r.lpush("coldfold:cycles", str(payload))
    return {"status": "ok", "payload": payload}


if __name__ == "__main__":
    print("Cold-Fold Engine Online")
