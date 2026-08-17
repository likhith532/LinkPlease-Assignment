"""Background worker for processing DM queue."""
import asyncio
import logging
from datetime import datetime, timedelta
from typing import Optional
from sqlalchemy.orm import Session
from sqlalchemy import and_
from app.database import SessionLocal
from app.models import DMRecord, Stats
from app.pseudogram_client import PseudoGramClient
from app.config import get_settings

logger = logging.getLogger(__name__)


class DMWorker:
    """Background worker that processes the DM queue."""
    
    def __init__(self):
        self.settings = get_settings()
        self.running = False
        self.task: Optional[asyncio.Task] = None
    
    async def start(self):
        """Start the background worker."""
        if self.running:
            logger.warning("Worker already running")
            return
        
        self.running = True
        self.task = asyncio.create_task(self._process_loop())
        logger.info("DM worker started")
    
    async def stop(self):
        """Stop the background worker."""
        self.running = False
        if self.task:
            self.task.cancel()
            try:
                await self.task
            except asyncio.CancelledError:
                pass
        logger.info("DM worker stopped")
    
    async def _process_loop(self):
        """Main processing loop."""
        while self.running:
            try:
                await self._process_batch()
            except Exception as e:
                logger.error(f"Error in worker loop: {e}", exc_info=True)
            
            # Wait before next batch
            await asyncio.sleep(1)
    
    async def _process_batch(self):
        """Process a batch of pending DMs."""
        db = SessionLocal()
        try:
            # Get pending DMs that are ready to send
            now = datetime.now()
            pending_dms = db.query(DMRecord).filter(
                and_(
                    DMRecord.status.in_(["queued", "sending"]),
                    (DMRecord.next_retry_at.is_(None)) | (DMRecord.next_retry_at <= now)
                )
            ).limit(5).all()  # Process in small batches
            
            if not pending_dms:
                return
            
            logger.info(f"Processing {len(pending_dms)} pending DMs")
            
            async with PseudoGramClient() as client:
                for dm in pending_dms:
                    try:
                        await self._process_dm(db, dm, client)
                    except Exception as e:
                        logger.error(f"Error processing DM {dm.id}: {e}", exc_info=True)
                        # Continue with next DM
                        continue
        
        finally:
            db.close()
    
    async def _process_dm(self, db: Session, dm: DMRecord, client: PseudoGramClient):
        """
        Process a single DM.
        
        Args:
            db: Database session
            dm: DMRecord to process
            client: PseudoGram API client
        """
        # Mark as sending
        dm.status = "sending"
        dm.last_retry_at = datetime.now()
        db.commit()
        
        # Attempt to send
        response, error, retry_after = await client.send_dm(
            recipient_user_id=dm.user_id,
            message=dm.message,
            comment_id=dm.comment_id,
            idempotency_key=dm.idempotency_key
        )
        
        if response:
            # Successfully accepted
            dm.dm_id = response.dm_id
            dm.status = "sent"
            dm.updated_at = datetime.now()
            
            # Update stats
            stats = db.query(Stats).filter(Stats.id == 1).first()
            if stats:
                stats.sent += 1
            
            db.commit()
            logger.info(f"DM {dm.id} sent successfully: {response.dm_id}")
        
        elif error and error.startswith("bad_request"):
            # Permanent failure - don't retry
            dm.status = "failed"
            dm.updated_at = datetime.now()
            
            # Update stats
            stats = db.query(Stats).filter(Stats.id == 1).first()
            if stats:
                stats.failed += 1
            
            db.commit()
            logger.error(f"DM {dm.id} failed permanently: {error}")
        
        else:
            # Temporary failure - schedule retry
            dm.retry_count += 1
            
            if dm.retry_count >= self.settings.max_retries:
                # Max retries exceeded
                dm.status = "failed"
                
                # Update stats
                stats = db.query(Stats).filter(Stats.id == 1).first()
                if stats:
                    stats.failed += 1
                
                logger.error(f"DM {dm.id} failed after {dm.retry_count} retries")
            
            else:
                # Calculate next retry time with exponential backoff
                if retry_after:
                    # Use server-provided retry time for rate limits
                    delay = retry_after
                else:
                    # Exponential backoff: 1s, 2s, 4s, 8s, 16s
                    delay = min(
                        self.settings.initial_retry_delay * (2 ** (dm.retry_count - 1)),
                        self.settings.max_retry_delay
                    )
                
                dm.status = "queued"
                dm.next_retry_at = datetime.now() + timedelta(seconds=delay)
                
                logger.warning(f"DM {dm.id} retry {dm.retry_count}/{self.settings.max_retries} scheduled in {delay}s")
            
            dm.updated_at = datetime.now()
            db.commit()


# Global worker instance
_worker: Optional[DMWorker] = None


async def get_worker() -> DMWorker:
    """Get or create the global worker instance."""
    global _worker
    if _worker is None:
        _worker = DMWorker()
    return _worker


async def start_worker():
    """Start the global worker."""
    worker = await get_worker()
    await worker.start()


async def stop_worker():
    """Stop the global worker."""
    if _worker:
        await _worker.stop()
