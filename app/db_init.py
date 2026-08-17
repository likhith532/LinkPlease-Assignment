"""Database initialization script."""
from app.database import engine, Base, SessionLocal
from app.models import Stats


def init_db():
    """Create all tables and initialize stats."""
    print("Creating database tables...")
    Base.metadata.create_all(bind=engine)
    
    # Initialize stats record if it doesn't exist
    db = SessionLocal()
    try:
        stats = db.query(Stats).filter(Stats.id == 1).first()
        if not stats:
            stats = Stats(id=1, sent=0, failed=0, duplicates_blocked=0)
            db.add(stats)
            db.commit()
            print("Initialized stats record")
        else:
            print("Stats record already exists")
    finally:
        db.close()
    
    print("Database initialization complete!")


if __name__ == "__main__":
    init_db()
