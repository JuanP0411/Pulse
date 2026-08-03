import redis

from app.config import settings

_client: redis.Redis | None = None


def get_redis() -> redis.Redis:
    global _client
    if _client is None:
        _client = redis.from_url(settings.redis_url, decode_responses=True)
    return _client


def enqueue_target_ids(target_ids: list[int]) -> int:
    if not target_ids:
        return 0
    client = get_redis()
    return int(client.rpush(settings.check_queue_key, *[str(tid) for tid in target_ids]))


def dequeue_target_id(timeout: int = 5) -> int | None:
    client = get_redis()
    result = client.blpop(settings.check_queue_key, timeout=timeout)
    if result is None:
        return None
    _, value = result
    return int(value)


def queue_depth() -> int:
    return int(get_redis().llen(settings.check_queue_key))
