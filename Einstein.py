import os

import redis
from redis.exceptions import RedisError

# Connect to Redis (optional for now)
r = redis.Redis(
    host=os.getenv("REDIS_HOST", "redis"),
    port=6379,
    decode_responses=True
)

def cycle(payload):
    """Execute the core Cold-Fold acknowledgement operator.

    Args:
        payload: JSON-serializable value describing the cycle input.

    Returns:
        dict: A status object containing ``status`` and the original payload.
    """
    # Keep a compact append-only history for each submitted cycle.
    try:
        r.lpush("coldfold:cycles", str(payload))
    except RedisError:
        # Redis is an optional log; the core acknowledgement remains available.
        pass
    return {"status": "ok", "payload": payload}

if __name__ == "__main__":
    print("Cold-Fold Engine Online")
