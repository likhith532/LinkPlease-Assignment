"""Tests for /rules endpoint."""
import pytest
from app.models import Rule


def test_create_rule(client, test_db):
    """Test creating a new rule."""
    response = client.post(
        "/rules",
        json={
            "keyword": "PRICE",
            "dm_message": "Here's the price list: $100"
        }
    )
    
    assert response.status_code == 201
    data = response.json()
    
    assert "rule_id" in data
    assert data["keyword"] == "PRICE"
    assert data["dm_message"] == "Here's the price list: $100"
    
    # Verify in database
    rule = test_db.query(Rule).filter(Rule.id == data["rule_id"]).first()
    assert rule is not None
    assert rule.keyword == "PRICE"


def test_create_multiple_rules(client, test_db):
    """Test creating multiple rules."""
    # Create first rule
    response1 = client.post(
        "/rules",
        json={
            "keyword": "PRICE",
            "dm_message": "Price: $100"
        }
    )
    assert response1.status_code == 201
    
    # Create second rule
    response2 = client.post(
        "/rules",
        json={
            "keyword": "SHIPPING",
            "dm_message": "We ship worldwide!"
        }
    )
    assert response2.status_code == 201
    
    # Verify both exist
    rules = test_db.query(Rule).all()
    assert len(rules) == 2


def test_create_rule_validation(client):
    """Test rule validation."""
    # Empty keyword
    response = client.post(
        "/rules",
        json={
            "keyword": "",
            "dm_message": "Message"
        }
    )
    assert response.status_code == 422
    
    # Missing fields
    response = client.post(
        "/rules",
        json={"keyword": "PRICE"}
    )
    assert response.status_code == 422
