# polls/utils/redis_store.py
import json
import os
from redis import asyncio as aioredis

# we are gonna use a singleton pattern here cuz we don't want multiple redis instances
class RedisStore:
    _redis = None 

    @classmethod
    async def connect(cls):
        if cls._redis is None:
            redis_url = os.getenv("REDIS_URL", "redis://127.0.0.1:6379")
            cls._redis = await aioredis.from_url(redis_url, decode_responses=True)
        return cls._redis

    @classmethod
    async def get(cls, key, default=None):
        redis = await cls.connect()
        val = await redis.get(key)
        return json.loads(val) if val else default

    @classmethod
    async def set(cls, key, value, expire=None):
        redis = await cls.connect()
        data = json.dumps(value)
        if expire:
            await redis.set(key, data, ex=expire)
        else:
            await redis.set(key, data)

    @classmethod
    async def delete(cls, key):
        redis = await cls.connect()
        await redis.delete(key)

    @classmethod
    async def keys(cls, pattern="*"):
        redis = await cls.connect()
        return await redis.keys(pattern)
