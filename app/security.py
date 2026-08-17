"""Webhook security and signature verification."""
import hmac
import hashlib
from fastapi import Request, HTTPException
from app.config import get_settings


def verify_webhook_signature(request: Request, body: bytes) -> bool:
    """
    Verify the HMAC-SHA256 signature of a webhook request.
    
    Args:
        request: FastAPI request object
        body: Raw request body bytes
    
    Returns:
        True if signature is valid
        
    Raises:
        HTTPException: If signature is missing or invalid
    """
    settings = get_settings()
    
    # Get signature from header
    signature_header = request.headers.get("X-PseudoGram-Signature")
    if not signature_header:
        raise HTTPException(status_code=401, detail="Missing signature header")
    
    # Parse signature (format: "sha256=<hex>")
    if not signature_header.startswith("sha256="):
        raise HTTPException(status_code=401, detail="Invalid signature format")
    
    received_signature = signature_header[7:]  # Remove "sha256=" prefix
    
    # Compute expected signature using API key as secret
    secret = settings.webhook_secret or settings.pseudogram_api_key
    expected_signature = hmac.new(
        secret.encode('utf-8'),
        body,
        hashlib.sha256
    ).hexdigest()
    
    # Constant-time comparison to prevent timing attacks
    if not hmac.compare_digest(received_signature, expected_signature):
        raise HTTPException(status_code=401, detail="Invalid signature")
    
    return True
