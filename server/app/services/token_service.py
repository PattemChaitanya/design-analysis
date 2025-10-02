import logging
from datetime import datetime, timedelta
from typing import Optional, Dict, Any

logger = logging.getLogger(__name__)


class TokenManager:
    def __init__(self):
        self.rate_limits = {}
        self.token_cache = {}
        self.MAX_REQUESTS = 50  # Max requests per minute
        self.CACHE_DURATION = timedelta(minutes=5)  # Cache file access results

    def check_rate_limit(self, token: str) -> bool:
        """
        Check if a token has exceeded its rate limit.

        Args:
            token: The API token to check

        Returns:
            bool: True if under rate limit, False otherwise
        """
        now = datetime.now()
        if token not in self.rate_limits:
            self.rate_limits[token] = []

        # Clean old requests
        self.rate_limits[token] = [t for t in self.rate_limits[token]
                                   if now - t < timedelta(minutes=1)]

        # Check if under limit
        if len(self.rate_limits[token]) >= self.MAX_REQUESTS:
            logger.warning(
                f"Rate limit exceeded for token ending with {token[-4:]}")
            return False

        self.rate_limits[token].append(now)
        return True

    def cache_file_access(self, file_key: str, access_token: str, is_accessible: bool, metadata: Optional[Dict[str, Any]] = None):
        """
        Cache the result of a file access check.

        Args:
            file_key: The file identifier
            access_token: The access token used
            is_accessible: Whether the file was accessible
            metadata: Optional metadata about the file
        """
        cache_key = f"{file_key}:{access_token}"
        self.token_cache[cache_key] = {
            'is_accessible': is_accessible,
            'metadata': metadata,
            'timestamp': datetime.now()
        }
        logger.debug(
            f"Cached access for file {file_key} with token ending with {access_token[-4:] if access_token else 'None'}")

    def get_cached_access(self, file_key: str, access_token: str) -> Optional[Dict[str, Any]]:
        """
        Get cached file access result.

        Args:
            file_key: The file identifier
            access_token: The access token used

        Returns:
            Optional[Dict]: The cached result or None if not in cache or expired
        """
        cache_key = f"{file_key}:{access_token}"
        if cache_key in self.token_cache:
            cache_entry = self.token_cache[cache_key]
            if datetime.now() - cache_entry['timestamp'] < self.CACHE_DURATION:
                logger.debug(f"Cache hit for file {file_key}")
                return cache_entry
            else:
                logger.debug(f"Cache expired for file {file_key}")
        return None


# Create a singleton instance
token_manager = TokenManager()
