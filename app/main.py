"""Main FastAPI application."""
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, HTTPException, Request
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from sqlalchemy import and_
from app.database import get_db
from app.models import Rule, DMRecord, ProcessedEvent, DeletedComment, Stats
from app.schemas import RuleCreate, RuleResponse, WebhookPayload, StatsResponse
from app.security import verify_webhook_signature
from app.dm_worker import start_worker, stop_worker
from app.reconciliation import start_reconciliation_worker, stop_reconciliation_worker
from datetime import datetime
import hashlib

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan - startup and shutdown."""
    # Startup
    logger.info("Starting LinkPlease application...")
    
    # Don't start background workers during tests
    import os
    if os.getenv("TESTING") != "true":
        await start_worker()
        await start_reconciliation_worker()
    
    logger.info("Application started")
    
    yield
    
    # Shutdown
    logger.info("Shutting down application...")
    
    if os.getenv("TESTING") != "true":
        await stop_worker()
        await stop_reconciliation_worker()
    
    logger.info("Application stopped")


app = FastAPI(
    title="LinkPlease Assignment",
    description="Instagram comment automation system",
    version="1.0.0",
    lifespan=lifespan
)


@app.get("/")
async def root():
    """Health check endpoint."""
    return {"status": "ok", "service": "LinkPlease Assignment"}


@app.post("/rules", response_model=RuleResponse, status_code=201)
async def create_rule(rule: RuleCreate, db: Session = Depends(get_db)):
    """
    Create a new keyword → DM rule.
    
    When a comment contains the keyword (case-insensitive, anywhere in text),
    the commenter will receive the configured DM message.
    """
    try:
        # Create rule
        db_rule = Rule(
            keyword=rule.keyword,
            dm_message=rule.dm_message
        )
        db.add(db_rule)
        db.commit()
        db.refresh(db_rule)
        
        logger.info(f"Created rule {db_rule.id}: '{rule.keyword}'")
        
        return RuleResponse(
            rule_id=db_rule.id,
            keyword=db_rule.keyword,
            dm_message=db_rule.dm_message
        )
    
    except Exception as e:
        logger.error(f"Error creating rule: {e}", exc_info=True)
        db.rollback()
        raise HTTPException(status_code=500, detail="Failed to create rule")


@app.post("/webhook", status_code=200)
async def webhook(request: Request, db: Session = Depends(get_db)):
    """
    Receive comment events from PseudoGram.
    
    Must return 200 within 5 seconds, so all heavy processing
    is done asynchronously in the background.
    """
    try:
        # Get raw body for signature verification
        body = await request.body()
        
        # Verify signature (Part B)
        try:
            verify_webhook_signature(request, body)
        except HTTPException as e:
            logger.warning(f"Signature verification failed: {e.detail}")
            raise
        
        # Parse payload
        import json
        payload_dict = json.loads(body.decode('utf-8'))
        payload = WebhookPayload(**payload_dict)
        
        # Check if we've already processed this event
        existing_event = db.query(ProcessedEvent).filter(
            ProcessedEvent.event_id == payload.event_id
        ).first()
        
        if existing_event:
            logger.info(f"Duplicate event {payload.event_id} - already processed")
            return {"status": "ok", "note": "duplicate"}
        
        # Handle different event types
        if payload.event_type == "comment.created":
            await _handle_comment_created(db, payload)
        
        elif payload.event_type == "comment.deleted":
            await _handle_comment_deleted(db, payload)
        
        else:
            logger.warning(f"Unknown event type: {payload.event_type}")
        
        # Mark event as processed
        processed_event = ProcessedEvent(
            event_id=payload.event_id,
            event_type=payload.event_type,
            comment_id=payload.data.comment_id,
            user_id=payload.data.from_.user_id if payload.data.from_ else None
        )
        db.add(processed_event)
        db.commit()
        
        return {"status": "ok"}
    
    except HTTPException:
        raise
    
    except Exception as e:
        logger.error(f"Error processing webhook: {e}", exc_info=True)
        # Still return 200 to prevent retries for bad data
        return {"status": "error", "detail": "processing_failed"}


async def _handle_comment_created(db: Session, payload: WebhookPayload):
    """
    Handle comment.created event.
    
    Args:
        db: Database session
        payload: Webhook payload
    """
    comment_data = payload.data
    
    if not comment_data.from_ or not comment_data.text:
        logger.warning(f"Missing user or text in comment {comment_data.comment_id}")
        return
    
    user_id = comment_data.from_.user_id
    comment_text = comment_data.text
    comment_id = comment_data.comment_id
    
    # Check if comment was already deleted
    deleted = db.query(DeletedComment).filter(
        DeletedComment.comment_id == comment_id
    ).first()
    
    if deleted:
        logger.info(f"Comment {comment_id} was already deleted - skipping")
        return
    
    # Find matching rules (case-insensitive, anywhere in text)
    text_lower = comment_text.lower()
    all_rules = db.query(Rule).all()
    
    matching_rules = [
        rule for rule in all_rules
        if rule.keyword.lower() in text_lower
    ]
    
    if not matching_rules:
        logger.debug(f"No rules matched for comment {comment_id}")
        return
    
    logger.info(f"Comment {comment_id} matched {len(matching_rules)} rules")
    
    # For each matching rule, queue a DM (if not already sent)
    for rule in matching_rules:
        # Check if we've already sent this rule to this user
        existing_dm = db.query(DMRecord).filter(
            and_(
                DMRecord.user_id == user_id,
                DMRecord.rule_id == rule.id
            )
        ).first()
        
        if existing_dm:
            # Duplicate blocked
            logger.info(f"Duplicate blocked: user {user_id} already got rule {rule.id}")
            
            # Update stats
            stats = db.query(Stats).filter(Stats.id == 1).first()
            if stats:
                stats.duplicates_blocked += 1
                db.commit()
            
            continue
        
        # Create idempotency key (deterministic based on user + rule)
        idempotency_key = hashlib.sha256(
            f"{user_id}:{rule.id}".encode('utf-8')
        ).hexdigest()
        
        # Queue DM
        dm_record = DMRecord(
            rule_id=rule.id,
            user_id=user_id,
            comment_id=comment_id,
            message=rule.dm_message,
            status="queued",
            idempotency_key=idempotency_key,
            retry_count=0
        )
        db.add(dm_record)
        logger.info(f"Queued DM for user {user_id}, rule {rule.id}")
    
    db.commit()


async def _handle_comment_deleted(db: Session, payload: WebhookPayload):
    """
    Handle comment.deleted event.
    
    Args:
        db: Database session
        payload: Webhook payload
    """
    comment_id = payload.data.comment_id
    
    logger.info(f"Comment {comment_id} deleted")
    
    # Record deletion
    deleted_comment = DeletedComment(comment_id=comment_id)
    db.add(deleted_comment)
    
    # Cancel any pending DMs for this comment
    pending_dms = db.query(DMRecord).filter(
        and_(
            DMRecord.comment_id == comment_id,
            DMRecord.status == "queued"
        )
    ).all()
    
    for dm in pending_dms:
        logger.info(f"Cancelling DM {dm.id} for deleted comment")
        dm.status = "failed"
        dm.updated_at = datetime.now()
        
        # Update stats
        stats = db.query(Stats).filter(Stats.id == 1).first()
        if stats:
            stats.failed += 1
    
    db.commit()


@app.get("/stats", response_model=StatsResponse)
async def get_stats(db: Session = Depends(get_db)):
    """
    Get current system statistics.
    
    Returns accurate counts of sent, failed, queued, and blocked DMs.
    """
    try:
        # Get stats from database
        stats = db.query(Stats).filter(Stats.id == 1).first()
        
        if not stats:
            # Initialize if missing
            stats = Stats(id=1, sent=0, failed=0, duplicates_blocked=0)
            db.add(stats)
            db.commit()
        
        # Count currently queued DMs
        queued_count = db.query(DMRecord).filter(
            DMRecord.status.in_(["queued", "sending"])
        ).count()
        
        return StatsResponse(
            sent=stats.sent,
            failed=stats.failed,
            queued=queued_count,
            duplicates_blocked=stats.duplicates_blocked
        )
    
    except Exception as e:
        logger.error(f"Error getting stats: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to get stats")


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Global exception handler."""
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"}
    )
