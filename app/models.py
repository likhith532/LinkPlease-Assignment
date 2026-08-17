"""SQLAlchemy database models."""
from sqlalchemy import Column, String, Integer, DateTime, Boolean, Text, Index, UniqueConstraint
from sqlalchemy.sql import func
from app.database import Base
import uuid


class Rule(Base):
    """Keyword → DM automation rule."""
    __tablename__ = "rules"
    
    id = Column(String, primary_key=True, default=lambda: f"rule_{uuid.uuid4().hex[:12]}")
    keyword = Column(String(255), nullable=False, index=True)
    dm_message = Column(Text, nullable=False)
    created_at = Column(DateTime, server_default=func.now(), nullable=False)
    
    def __repr__(self):
        return f"<Rule {self.id}: {self.keyword}>"


class DMRecord(Base):
    """Record of a DM sent or pending."""
    __tablename__ = "dm_records"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    
    # Identifiers
    dm_id = Column(String(255), unique=True, index=True)  # From PseudoGram API
    rule_id = Column(String(255), nullable=False, index=True)
    user_id = Column(String(255), nullable=False, index=True)
    comment_id = Column(String(255), nullable=False, index=True)
    
    # Content
    message = Column(Text, nullable=False)
    
    # Status tracking
    status = Column(String(50), nullable=False, default="queued", index=True)
    # Status values: queued, sending, sent, failed
    
    retry_count = Column(Integer, default=0, nullable=False)
    last_retry_at = Column(DateTime)
    next_retry_at = Column(DateTime, index=True)
    
    # Idempotency
    idempotency_key = Column(String(255), unique=True, nullable=False, index=True)
    
    # Timestamps
    created_at = Column(DateTime, server_default=func.now(), nullable=False)
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now(), nullable=False)
    
    # Composite index for duplicate checking
    __table_args__ = (
        Index('idx_user_rule', 'user_id', 'rule_id'),
        UniqueConstraint('user_id', 'rule_id', name='uq_user_rule'),
    )
    
    def __repr__(self):
        return f"<DMRecord {self.id}: {self.user_id} - {self.status}>"


class ProcessedEvent(Base):
    """Track processed webhook events to handle duplicates."""
    __tablename__ = "processed_events"
    
    event_id = Column(String(255), primary_key=True)
    event_type = Column(String(50), nullable=False)
    comment_id = Column(String(255), index=True)
    user_id = Column(String(255))
    processed_at = Column(DateTime, server_default=func.now(), nullable=False)
    
    def __repr__(self):
        return f"<ProcessedEvent {self.event_id}>"


class DeletedComment(Base):
    """Track deleted comments to prevent DMing for deleted content."""
    __tablename__ = "deleted_comments"
    
    comment_id = Column(String(255), primary_key=True)
    deleted_at = Column(DateTime, server_default=func.now(), nullable=False)
    
    def __repr__(self):
        return f"<DeletedComment {self.comment_id}>"


class Stats(Base):
    """Global statistics counter."""
    __tablename__ = "stats"
    
    id = Column(Integer, primary_key=True, default=1)
    sent = Column(Integer, default=0, nullable=False)
    failed = Column(Integer, default=0, nullable=False)
    duplicates_blocked = Column(Integer, default=0, nullable=False)
    
    def __repr__(self):
        return f"<Stats sent={self.sent} failed={self.failed} blocked={self.duplicates_blocked}>"
