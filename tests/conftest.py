"""Pytest fixtures and configuration."""
import pytest
import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from fastapi.testclient import TestClient
from app.database import Base, get_db
from app.main import app
from app.models import Stats

# Use in-memory SQLite for tests
TEST_DATABASE_URL = "sqlite:///./test.db"


@pytest.fixture(scope="function")
def test_db():
    """Create a test database for each test."""
    # Create engine
    engine = create_engine(
        TEST_DATABASE_URL,
        connect_args={"check_same_thread": False}
    )
    
    # Create tables
    Base.metadata.create_all(bind=engine)
    
    # Create session
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = TestingSessionLocal()
    
    # Initialize stats
    stats = Stats(id=1, sent=0, failed=0, duplicates_blocked=0)
    db.add(stats)
    db.commit()
    
    yield db
    
    # Cleanup
    db.close()
    Base.metadata.drop_all(bind=engine)
    
    # Remove test database file
    if os.path.exists("./test.db"):
        os.remove("./test.db")


@pytest.fixture(scope="function")
def client(test_db):
    """Create a test client with database override."""
    def override_get_db():
        try:
            yield test_db
        finally:
            pass
    
    app.dependency_overrides[get_db] = override_get_db
    
    # Disable background workers for tests to avoid database locking
    import os
    os.environ["TESTING"] = "true"
    
    with TestClient(app) as test_client:
        yield test_client
    
    app.dependency_overrides.clear()
    os.environ.pop("TESTING", None)
