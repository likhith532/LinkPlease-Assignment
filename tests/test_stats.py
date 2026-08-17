"""Tests for /stats endpoint."""
import pytest
from app.models import Stats, DMRecord


def test_get_stats_initial(client, test_db):
    """Test getting stats initially."""
    response = client.get("/stats")
    
    assert response.status_code == 200
    data = response.json()
    
    assert data["sent"] == 0
    assert data["failed"] == 0
    assert data["queued"] == 0
    assert data["duplicates_blocked"] == 0


def test_get_stats_with_queued(client, test_db):
    """Test stats with queued DMs."""
    # Create some queued DMs
    dm1 = DMRecord(
        rule_id="rule_1",
        user_id="usr_1",
        comment_id="cmt_1",
        message="Test",
        status="queued",
        idempotency_key="key1"
    )
    dm2 = DMRecord(
        rule_id="rule_2",
        user_id="usr_2",
        comment_id="cmt_2",
        message="Test",
        status="queued",
        idempotency_key="key2"
    )
    test_db.add_all([dm1, dm2])
    test_db.commit()
    
    response = client.get("/stats")
    data = response.json()
    
    assert data["queued"] == 2


def test_get_stats_with_sent(client, test_db):
    """Test stats with sent DMs."""
    # Update stats
    stats = test_db.query(Stats).first()
    stats.sent = 5
    test_db.commit()
    
    response = client.get("/stats")
    data = response.json()
    
    assert data["sent"] == 5


def test_get_stats_with_failed(client, test_db):
    """Test stats with failed DMs."""
    stats = test_db.query(Stats).first()
    stats.failed = 3
    test_db.commit()
    
    response = client.get("/stats")
    data = response.json()
    
    assert data["failed"] == 3


def test_get_stats_with_duplicates_blocked(client, test_db):
    """Test stats with blocked duplicates."""
    stats = test_db.query(Stats).first()
    stats.duplicates_blocked = 10
    test_db.commit()
    
    response = client.get("/stats")
    data = response.json()
    
    assert data["duplicates_blocked"] == 10
