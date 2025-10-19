# polls/utils/redis_store.py
import json
from redis import asyncio as aioredis
from django.conf import settings
import asyncio


class RedisStore:
    _connections = {}

    @classmethod
    async def connect(cls):
        current_loop = asyncio.get_running_loop()
        if current_loop not in cls._connections:
            redis_url = getattr(settings, "REDIS_URL", "redis://localhost")
            cls._connections[current_loop] = aioredis.from_url(redis_url, decode_responses=True)

        return cls._connections[current_loop]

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

    @classmethod
    async def close(cls):
        for conn in cls._connections.values():
            await conn.close()
        cls._connections.clear()