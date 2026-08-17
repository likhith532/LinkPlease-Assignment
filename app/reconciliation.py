"""Delivery reconciliation for Part C - check actual DM status."""
import asyncio
import logging
from datetime import datetime, timedelta
from typing import Optional
from sqlalchemy.orm import Session
from sqlalchemy import and_
from app.database import SessionLocal
from app.models import DMRecord, Stats
from app.pseudogram_client import PseudoGramClient

logger = logging.getLogger(__name__)


class ReconciliationWorker:
    """
    Background worker that reconciles DM delivery status.
    
    According to the spec, ~15% of accepted DMs (202 response) 
    actually fail delivery. We need to check their real status.
    """
    
    def __init__(self):
        self.running = False
        self.task: Optional[asyncio.Task] = None
    
    async def start(self):
        """Start the reconciliation worker."""
        if self.running:
            logger.warning("Reconciliation worker already running")
            return
        
        self.running = True
        self.task = asyncio.create_task(self._reconciliation_loop())
        logger.info("Reconciliation worker started")
    
    async def stop(self):
        """Stop the reconciliation worker."""
        self.running = False
        if self.task:
            self.task.cancel()
            try:
                await self.task
            except asyncio.CancelledError:
                pass
        logger.info("Reconciliation worker stopped")
    
    async def _reconciliation_loop(self):
        """Main reconciliation loop."""
        while self.running:
            try:
                await self._reconcile_batch()
            except Exception as e:
                logger.error(f"Error in reconciliation loop: {e}", exc_info=True)
            
            # Check less frequently - every 10 seconds
            await asyncio.sleep(10)
    
    async def _reconcile_batch(self):
        """Reconcile a batch of sent DMs."""
        db = SessionLocal()
        try:
            # Find DMs marked as "sent" but need status check
            # We'll check DMs that were sent in the last 5 minutes
            cutoff_time = datetime.now() - timedelta(minutes=5)
            
            sent_dms = db.query(DMRecord).filter(
                and_(
                    DMRecord.status == "sent",
                    DMRecord.dm_id.isnot(None),
                    DMRecord.updated_at >= cutoff_time
                )
            ).limit(10).all()
            
            if not sent_dms:
                return
            
            logger.info(f"Reconciling {len(sent_dms)} sent DMs")
            
            async with PseudoGramClient() as client:
                for dm in sent_dms:
                    try:
                        await self._reconcile_dm(db, dm, client)
                    except Exception as e:
                        logger.error(f"Error reconciling DM {dm.id}: {e}", exc_info=True)
                        continue
        
        finally:
            db.close()
    
    async def _reconcile_dm(self, db: Session, dm: DMRecord, client: PseudoGramClient):
        """
        Reconcile the status of a single DM.
        
        Args:
            db: Database session
            dm: DMRecord to reconcile
            client: PseudoGram API client
        """
        if not dm.dm_id:
            return
        
        # Get current status from API
        status_response = await client.get_dm_status(dm.dm_id)
        
        if not status_response:
            logger.warning(f"Could not get status for DM {dm.id} ({dm.dm_id})")
            return
        
        api_status = status_response.status
        
        if api_status == "delivered":
            # Still delivered, all good
            logger.debug(f"DM {dm.id} confirmed delivered")
            return
        
        elif api_status == "failed":
            # The API accepted it but it actually failed!
            logger.warning(f"DM {dm.id} was accepted but failed delivery - reconciling")
            
            # Update our record
            old_status = dm.status
            dm.status = "failed"
            dm.updated_at = datetime.now()
            
            # Update stats
            stats = db.query(Stats).filter(Stats.id == 1).first()
            if stats and old_status == "sent":
                stats.sent -= 1
                stats.failed += 1
            
            db.commit()
            logger.info(f"DM {dm.id} status reconciled: sent -> failed")
        
        elif api_status == "queued":
            # Still queued in their system, check again later
            logger.debug(f"DM {dm.id} still queued at API")
            return


# Global reconciliation worker
_reconciliation_worker: Optional[ReconciliationWorker] = None


async def get_reconciliation_worker() -> ReconciliationWorker:
    """Get or create the global reconciliation worker."""
    global _reconciliation_worker
    if _reconciliation_worker is None:
        _reconciliation_worker = ReconciliationWorker()
    return _reconciliation_worker


async def start_reconciliation_worker():
    """Start the global reconciliation worker."""
    worker = await get_reconciliation_worker()
    await worker.start()


async def stop_reconciliation_worker():
    """Stop the global reconciliation worker."""
    if _reconciliation_worker:
        await _reconciliation_worker.stop()
