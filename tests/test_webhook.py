"""Tests for /webhook endpoint."""
import pytest
import hmac
import hashlib
import json
from app.models import Rule, DMRecord, ProcessedEvent, DeletedComment, Stats
from app.config import get_settings


def create_signature(body: str, secret: str) -> str:
    """Create HMAC-SHA256 signature for webhook."""
    signature = hmac.new(
        secret.encode('utf-8'),
        body.encode('utf-8'),
        hashlib.sha256
    ).hexdigest()
    return f"sha256={signature}"


def test_webhook_signature_required(client):
    """Test that webhook rejects requests without signature."""
    payload = {
        "event_id": "evt_test1",
        "event_type": "comment.created",
        "sent_at": "2026-08-10T09:14:22.481Z",
        "data": {
            "comment_id": "cmt_1",
            "post_id": "post_1",
            "text": "PRICE please",
            "from": {
                "user_id": "usr_1",
                "username": "test_user"
            }
        }
    }
    
    response = client.post("/webhook", json=payload)
    assert response.status_code == 401


def test_webhook_invalid_signature(client):
    """Test that webhook rejects invalid signatures."""
    payload = {
        "event_id": "evt_test1",
        "event_type": "comment.created",
        "sent_at": "2026-08-10T09:14:22.481Z",
        "data": {
            "comment_id": "cmt_1",
            "post_id": "post_1",
            "text": "PRICE please",
            "from": {
                "user_id": "usr_1",
                "username": "test_user"
            }
        }
    }
    
    response = client.post(
        "/webhook",
        json=payload,
        headers={"X-PseudoGram-Signature": "sha256=invalid"}
    )
    assert response.status_code == 401


def test_webhook_comment_created_with_rule(client, test_db):
    """Test webhook processes comment that matches a rule."""
    settings = get_settings()
    
    # Create a rule
    rule = Rule(keyword="PRICE", dm_message="Price is $100")
    test_db.add(rule)
    test_db.commit()
    
    # Create webhook payload
    payload = {
        "event_id": "evt_test1",
        "event_type": "comment.created",
        "sent_at": "2026-08-10T09:14:22.481Z",
        "data": {
            "comment_id": "cmt_1",
            "post_id": "post_1",
            "text": "Hey, what's the PRICE?",
            "from": {
                "user_id": "usr_1",
                "username": "test_user"
            }
        }
    }
    
    body = json.dumps(payload)
    signature = create_signature(body, settings.pseudogram_api_key or "test_key")
    
    response = client.post(
        "/webhook",
        data=body,
        headers={
            "X-PseudoGram-Signature": signature,
            "Content-Type": "application/json"
        }
    )
    
    assert response.status_code == 200
    
    # Verify DM was queued
    dm = test_db.query(DMRecord).first()
    assert dm is not None
    assert dm.user_id == "usr_1"
    assert dm.rule_id == rule.id
    assert dm.status == "queued"
    
    # Verify event was recorded
    event = test_db.query(ProcessedEvent).filter(
        ProcessedEvent.event_id == "evt_test1"
    ).first()
    assert event is not None


def test_webhook_case_insensitive_matching(client, test_db):
    """Test that keyword matching is case-insensitive."""
    settings = get_settings()
    
    rule = Rule(keyword="PRICE", dm_message="Price is $100")
    test_db.add(rule)
    test_db.commit()
    
    payload = {
        "event_id": "evt_test2",
        "event_type": "comment.created",
        "sent_at": "2026-08-10T09:14:22.481Z",
        "data": {
            "comment_id": "cmt_2",
            "post_id": "post_1",
            "text": "what's the price?",  # lowercase
            "from": {
                "user_id": "usr_2",
                "username": "test_user2"
            }
        }
    }
    
    body = json.dumps(payload)
    signature = create_signature(body, settings.pseudogram_api_key or "test_key")
    
    response = client.post(
        "/webhook",
        data=body,
        headers={
            "X-PseudoGram-Signature": signature,
            "Content-Type": "application/json"
        }
    )
    
    assert response.status_code == 200
    
    # Verify DM was queued
    dm = test_db.query(DMRecord).first()
    assert dm is not None


def test_webhook_duplicate_prevention(client, test_db):
    """Test that same user never gets DMed twice for same rule."""
    settings = get_settings()
    
    rule = Rule(keyword="PRICE", dm_message="Price is $100")
    test_db.add(rule)
    test_db.commit()
    
    # First comment
    payload1 = {
        "event_id": "evt_test3",
        "event_type": "comment.created",
        "sent_at": "2026-08-10T09:14:22.481Z",
        "data": {
            "comment_id": "cmt_3",
            "post_id": "post_1",
            "text": "PRICE?",
            "from": {
                "user_id": "usr_3",
                "username": "test_user3"
            }
        }
    }
    
    body1 = json.dumps(payload1)
    signature1 = create_signature(body1, settings.pseudogram_api_key or "test_key")
    
    response1 = client.post(
        "/webhook",
        data=body1,
        headers={
            "X-PseudoGram-Signature": signature1,
            "Content-Type": "application/json"
        }
    )
    assert response1.status_code == 200
    
    # Second comment from same user
    payload2 = {
        "event_id": "evt_test4",
        "event_type": "comment.created",
        "sent_at": "2026-08-10T09:15:22.481Z",
        "data": {
            "comment_id": "cmt_4",
            "post_id": "post_1",
            "text": "PRICE again?",
            "from": {
                "user_id": "usr_3",  # Same user
                "username": "test_user3"
            }
        }
    }
    
    body2 = json.dumps(payload2)
    signature2 = create_signature(body2, settings.pseudogram_api_key or "test_key")
    
    response2 = client.post(
        "/webhook",
        data=body2,
        headers={
            "X-PseudoGram-Signature": signature2,
            "Content-Type": "application/json"
        }
    )
    assert response2.status_code == 200
    
    # Should only have 1 DM queued
    dm_count = test_db.query(DMRecord).filter(DMRecord.user_id == "usr_3").count()
    assert dm_count == 1
    
    # Check duplicates_blocked stat
    stats = test_db.query(Stats).first()
    assert stats.duplicates_blocked == 1


def test_webhook_duplicate_event(client, test_db):
    """Test that duplicate event_id is handled correctly."""
    settings = get_settings()
    
    rule = Rule(keyword="PRICE", dm_message="Price is $100")
    test_db.add(rule)
    test_db.commit()
    
    payload = {
        "event_id": "evt_test5",
        "event_type": "comment.created",
        "sent_at": "2026-08-10T09:14:22.481Z",
        "data": {
            "comment_id": "cmt_5",
            "post_id": "post_1",
            "text": "PRICE?",
            "from": {
                "user_id": "usr_4",
                "username": "test_user4"
            }
        }
    }
    
    body = json.dumps(payload)
    signature = create_signature(body, settings.pseudogram_api_key or "test_key")
    
    # Send first time
    response1 = client.post(
        "/webhook",
        data=body,
        headers={
            "X-PseudoGram-Signature": signature,
            "Content-Type": "application/json"
        }
    )
    assert response1.status_code == 200
    
    # Send again (duplicate)
    response2 = client.post(
        "/webhook",
        data=body,
        headers={
            "X-PseudoGram-Signature": signature,
            "Content-Type": "application/json"
        }
    )
    assert response2.status_code == 200
    
    # Should only have 1 DM queued
    dm_count = test_db.query(DMRecord).count()
    assert dm_count == 1


def test_webhook_comment_deleted(client, test_db):
    """Test handling of comment.deleted events."""
    settings = get_settings()
    
    payload = {
        "event_id": "evt_test6",
        "event_type": "comment.deleted",
        "sent_at": "2026-08-10T09:14:22.481Z",
        "data": {
            "comment_id": "cmt_6"
        }
    }
    
    body = json.dumps(payload)
    signature = create_signature(body, settings.pseudogram_api_key or "test_key")
    
    response = client.post(
        "/webhook",
        data=body,
        headers={
            "X-PseudoGram-Signature": signature,
            "Content-Type": "application/json"
        }
    )
    
    assert response.status_code == 200
    
    # Verify deletion was recorded
    deleted = test_db.query(DeletedComment).filter(
        DeletedComment.comment_id == "cmt_6"
    ).first()
    assert deleted is not None
