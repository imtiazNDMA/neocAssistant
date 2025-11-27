"""
Caching service using Redis for performance optimization.
"""

import json
import hashlib
from typing import Any, Optional, Dict, List
import redis.asyncio as redis
from loguru import logger
from core.config import settings


class CacheService:
    """Redis-based caching service for RAG pipeline optimization."""

    def __init__(self):
        self._redis_client: Optional[redis.Redis] = None
        self.enabled = settings.REDIS_ENABLED
        self.ttl_seconds = settings.CACHE_TTL_SECONDS

    @property
    def redis_client(self):
        """Lazy load the Redis client."""
        if self._redis_client is None and self.enabled:
            try:
                self._redis_client = redis.Redis(
                    host=settings.REDIS_HOST,
                    port=settings.REDIS_PORT,
                    db=settings.REDIS_DB,
                    password=settings.REDIS_PASSWORD,
                    decode_responses=True,
                    socket_connect_timeout=5,
                    socket_timeout=5,
                    retry_on_timeout=True,
                    max_connections=20,
                )
                logger.info("Redis cache service initialized")
            except Exception as e:
                logger.error(f"Failed to initialize Redis cache: {e}")
                self.enabled = False
        return self._redis_client

    async def initialize(self):
        """Initialize the cache service."""
        if not self.enabled or not self.redis_client:
            return

        try:
            await self.redis_client.ping()
            logger.info("Redis cache connection established")
        except Exception as e:
            logger.error(f"Redis cache connection failed: {e}")
            self.enabled = False

    async def close(self):
        """Close the cache service."""
        if self.redis_client:
            await self.redis_client.close()

    def _generate_key(self, prefix: str, data: Any) -> str:
        """Generate a cache key from data."""
        if isinstance(data, (str, int, float, bool)):
            key_data = str(data)
        elif isinstance(data, (list, dict)):
            key_data = json.dumps(data, sort_keys=True)
        else:
            key_data = str(data)

        hash_obj = hashlib.sha256(key_data.encode())
        return f"{prefix}:{hash_obj.hexdigest()[:16]}"

    async def get(self, key: str) -> Optional[Any]:
        """Get value from cache."""
        if not self.enabled or not self.redis_client:
            return None

        try:
            value = await self.redis_client.get(key)
            if value:
                return json.loads(value)
        except Exception as e:
            logger.debug(f"Cache get error: {e}")

        return None

    async def set(self, key: str, value: Any, ttl: Optional[int] = None) -> bool:
        """Set value in cache."""
        if not self.enabled or not self.redis_client:
            return False

        try:
            ttl = ttl or self.ttl_seconds
            json_value = json.dumps(value)
            await self.redis_client.setex(key, ttl, json_value)
            return True
        except Exception as e:
            logger.debug(f"Cache set error: {e}")
            return False

    async def delete(self, key: str) -> bool:
        """Delete value from cache."""
        if not self.enabled or not self.redis_client:
            return False

        try:
            await self.redis_client.delete(key)
            return True
        except Exception as e:
            logger.debug(f"Cache delete error: {e}")
            return False

    async def get_or_set(self, key: str, getter_func, ttl: Optional[int] = None):
        """Get from cache or set if not exists."""
        cached_value = await self.get(key)
        if cached_value is not None:
            return cached_value

        # Get fresh value
        value = await getter_func()
        if value is not None:
            await self.set(key, value, ttl)

        return value

    # RAG-specific caching methods
    async def get_embedding_cache(self, text: str) -> Optional[List[float]]:
        """Get cached embedding for text."""
        key = self._generate_key("embedding", text)
        return await self.get(key)

    async def set_embedding_cache(self, text: str, embedding: List[float]) -> bool:
        """Cache embedding for text."""
        key = self._generate_key("embedding", text)
        return await self.set(
            key, embedding, ttl=self.ttl_seconds * 2
        )  # Longer TTL for embeddings

    async def get_search_cache(self, query: str, k: int = 5) -> Optional[List[Dict]]:
        """Get cached search results."""
        key = self._generate_key("search", {"query": query, "k": k})
        return await self.get(key)

    async def set_search_cache(
        self, query: str, results: List[Dict], k: int = 5
    ) -> bool:
        """Cache search results."""
        key = self._generate_key("search", {"query": query, "k": k})
        return await self.set(key, results)

    async def get_rag_response_cache(
        self, query: str, context: Optional[str] = None
    ) -> Optional[str]:
        """Get cached RAG response."""
        key = self._generate_key("rag_response", {"query": query, "context": context})
        return await self.get(key)

    async def set_rag_response_cache(
        self, query: str, response: str, context: Optional[str] = None
    ) -> bool:
        """Cache RAG response."""
        key = self._generate_key("rag_response", {"query": query, "context": context})
        return await self.set(key, response)

    async def invalidate_search_cache(self) -> bool:
        """Invalidate all search-related cache."""
        if not self.enabled or not self.redis_client:
            return False

        try:
            # Delete keys matching search pattern
            keys = await self.redis_client.keys("search:*")
            if keys:
                await self.redis_client.delete(*keys)
            return True
        except Exception as e:
            logger.debug(f"Cache invalidation error: {e}")
            return False

    async def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics."""
        if not self.enabled or not self.redis_client:
            return {"enabled": False}

        try:
            info = await self.redis_client.info()
            keys = await self.redis_client.keys("*")
            return {
                "enabled": True,
                "total_keys": len(keys),
                "memory_used": info.get("used_memory_human", "unknown"),
                "connected_clients": info.get("connected_clients", 0),
                "uptime_days": info.get("uptime_in_days", 0),
            }
        except Exception as e:
            logger.error(f"Failed to get cache stats: {e}")
            return {"enabled": False, "error": str(e)}


# Global cache service instance
cache_service = CacheService()
