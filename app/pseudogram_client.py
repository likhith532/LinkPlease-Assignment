"""Client for interacting with PseudoGram API."""
import httpx
import asyncio
from typing import Optional, Tuple
from datetime import datetime, timedelta
from app.config import get_settings
from app.schemas import DMSendResponse, DMStatusResponse
import logging

logger = logging.getLogger(__name__)


class RateLimiter:
    """Token bucket rate limiter for API requests."""
    
    def __init__(self, max_requests: int, window_seconds: int):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.tokens = max_requests
        self.last_refill = datetime.now()
        self.lock = asyncio.Lock()
    
    async def acquire(self, wait: bool = True) -> bool:
        """
        Acquire a token for making a request.
        
        Args:
            wait: If True, wait until token is available
        
        Returns:
            True if token acquired
        """
        async with self.lock:
            # Refill tokens based on time passed
            now = datetime.now()
            time_passed = (now - self.last_refill).total_seconds()
            
            if time_passed > 0:
                # Calculate tokens to add
                tokens_to_add = (time_passed / self.window_seconds) * self.max_requests
                self.tokens = min(self.max_requests, self.tokens + tokens_to_add)
                self.last_refill = now
            
            if self.tokens >= 1:
                self.tokens -= 1
                return True
            
            if not wait:
                return False
            
            # Wait until next token is available
            wait_time = (1.0 - self.tokens) * (self.window_seconds / self.max_requests)
            
        await asyncio.sleep(wait_time)
        return await self.acquire(wait=False)


class PseudoGramClient:
    """HTTP client for PseudoGram API with rate limiting and retries."""
    
    def __init__(self):
        self.settings = get_settings()
        self.base_url = self.settings.pseudogram_base_url
        self.api_key = self.settings.pseudogram_api_key
        self.rate_limiter = RateLimiter(
            max_requests=self.settings.rate_limit_requests,
            window_seconds=self.settings.rate_limit_window
        )
        self.client: Optional[httpx.AsyncClient] = None
    
    async def __aenter__(self):
        """Async context manager entry."""
        self.client = httpx.AsyncClient(
            base_url=self.base_url,
            headers={"X-API-Key": self.api_key},
            timeout=10.0
        )
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        if self.client:
            await self.client.aclose()
    
    async def send_dm(
        self,
        recipient_user_id: str,
        message: str,
        comment_id: str,
        idempotency_key: str
    ) -> Tuple[Optional[DMSendResponse], Optional[str], Optional[int]]:
        """
        Send a DM via PseudoGram API.
        
        Args:
            recipient_user_id: User ID to send DM to
            message: DM message content
            comment_id: Associated comment ID
            idempotency_key: Unique key for idempotent requests
        
        Returns:
            Tuple of (response, error_message, retry_after_seconds)
            - response: DMSendResponse if successful
            - error_message: Error description if failed
            - retry_after_seconds: Seconds to wait before retry (for 429)
        """
        if not self.client:
            raise RuntimeError("Client not initialized. Use async context manager.")
        
        # Acquire rate limit token
        await self.rate_limiter.acquire()
        
        try:
            response = await self.client.post(
                "/v1/dm/send",
                json={
                    "recipient_user_id": recipient_user_id,
                    "message": message,
                    "comment_id": comment_id
                },
                headers={"Idempotency-Key": idempotency_key}
            )
            
            if response.status_code == 202:
                # Success - DM accepted
                data = response.json()
                return DMSendResponse(**data), None, None
            
            elif response.status_code == 429:
                # Rate limited
                retry_after = int(response.headers.get("Retry-After", 60))
                logger.warning(f"Rate limited. Retry after {retry_after}s")
                return None, "rate_limited", retry_after
            
            elif response.status_code == 500:
                # Internal error - retryable
                logger.warning(f"API internal error (500)")
                return None, "internal_error", None
            
            elif response.status_code == 400:
                # Bad request - not retryable
                error_data = response.json()
                error_msg = error_data.get("detail", "invalid_request")
                logger.error(f"Bad request (400): {error_msg}")
                return None, f"bad_request: {error_msg}", None
            
            else:
                # Unexpected error
                logger.error(f"Unexpected status {response.status_code}: {response.text}")
                return None, f"unexpected_error: {response.status_code}", None
        
        except httpx.TimeoutException:
            logger.warning("Request timeout")
            return None, "timeout", None
        
        except httpx.RequestError as e:
            logger.error(f"Request error: {e}")
            return None, f"request_error: {str(e)}", None
        
        except Exception as e:
            logger.error(f"Unexpected error: {e}")
            return None, f"unexpected: {str(e)}", None
    
    async def get_dm_status(self, dm_id: str) -> Optional[DMStatusResponse]:
        """
        Get the delivery status of a DM.
        
        Args:
            dm_id: DM ID from send response
        
        Returns:
            DMStatusResponse if successful, None otherwise
        """
        if not self.client:
            raise RuntimeError("Client not initialized. Use async context manager.")
        
        try:
            response = await self.client.get(f"/v1/dm/{dm_id}")
            
            if response.status_code == 200:
                data = response.json()
                return DMStatusResponse(**data)
            
            logger.warning(f"Failed to get DM status: {response.status_code}")
            return None
        
        except Exception as e:
            logger.error(f"Error getting DM status: {e}")
            return None
