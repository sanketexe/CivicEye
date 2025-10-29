"""
Complaint management service for handling complaint operations and status workflows.
"""

from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, func

import db
from models import ComplaintStatus, ComplaintPriority, StatusHistoryCreate
from services.cache_service import cached, CacheKeys, CacheInvalidator, cache_service


class ComplaintService:
    """Service for managing complaints and their status workflows."""
    
    # Define valid status transitions
    STATUS_TRANSITIONS = {
        ComplaintStatus.SUBMITTED: [ComplaintStatus.UNDER_REVIEW, ComplaintStatus.CLOSED],
        ComplaintStatus.UNDER_REVIEW: [ComplaintStatus.IN_PROGRESS, ComplaintStatus.SUBMITTED, ComplaintStatus.CLOSED],
        ComplaintStatus.IN_PROGRESS: [ComplaintStatus.RESOLVED, ComplaintStatus.UNDER_REVIEW, ComplaintStatus.CLOSED],
        ComplaintStatus.RESOLVED: [ComplaintStatus.CLOSED, ComplaintStatus.IN_PROGRESS],
        ComplaintStatus.CLOSED: []  # Final state
    }
    
    def __init__(self, db_session: Session):
        self.db_session = db_session
    
    def update_complaint_status(
        self, 
        complaint_id: str, 
        new_status: ComplaintStatus, 
        changed_by: Optional[str] = None,
        notes: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Update complaint status with validation and history tracking.
        
        Args:
            complaint_id: ID of the complaint to update
            new_status: New status to set
            changed_by: ID of user making the change
            notes: Optional notes about the status change
            
        Returns:
            Dict containing success status and updated complaint data
            
        Raises:
            ValueError: If status transition is invalid
            Exception: If complaint not found or update fails
        """
        # Get the complaint
        complaint = self.db_session.query(db.Report).filter(db.Report.id == complaint_id).first()
        if not complaint:
            raise Exception(f"Complaint with ID {complaint_id} not found")
        
        old_status = ComplaintStatus(complaint.status)
        
        # Validate status transition
        if new_status not in self.STATUS_TRANSITIONS.get(old_status, []):
            valid_transitions = [status.value for status in self.STATUS_TRANSITIONS.get(old_status, [])]
            raise ValueError(
                f"Invalid status transition from {old_status.value} to {new_status.value}. "
                f"Valid transitions: {valid_transitions}"
            )
        
        # Update complaint status
        complaint.status = new_status.value
        complaint.updated_at = datetime.utcnow()
        
        # Set resolved_at timestamp if status is resolved
        if new_status == ComplaintStatus.RESOLVED:
            complaint.resolved_at = datetime.utcnow()
        elif complaint.resolved_at and new_status != ComplaintStatus.RESOLVED:
            # Clear resolved_at if moving away from resolved status
            complaint.resolved_at = None
        
        # Create status history record
        status_history = db.ComplaintStatusHistory(
            complaint_id=complaint_id,
            old_status=old_status.value,
            new_status=new_status.value,
            changed_by=changed_by,
            notes=notes
        )
        
        self.db_session.add(status_history)
        self.db_session.commit()
        self.db_session.refresh(complaint)
        
        # Invalidate related caches
        CacheInvalidator.invalidate_complaint_data(complaint_id)
        if complaint.user_id:
            CacheInvalidator.invalidate_user_data(complaint.user_id)
        
        # Send notifications for status change
        self._notify_status_change(complaint, old_status.value, new_status.value, changed_by)
        
        return {
            "success": True,
            "complaint_id": complaint_id,
            "old_status": old_status.value,
            "new_status": new_status.value,
            "updated_at": complaint.updated_at,
            "resolved_at": complaint.resolved_at
        }
    
    def get_complaint_with_history(self, complaint_id: str) -> Optional[Dict[str, Any]]:
        """
        Get complaint details with complete status history.
        
        Args:
            complaint_id: ID of the complaint
            
        Returns:
            Dict containing complaint data and status history, or None if not found
        """
        complaint = self.db_session.query(db.Report).filter(db.Report.id == complaint_id).first()
        if not complaint:
            return None
        
        # Get status history ordered by creation date
        status_history = (
            self.db_session.query(db.ComplaintStatusHistory)
            .filter(db.ComplaintStatusHistory.complaint_id == complaint_id)
            .order_by(db.ComplaintStatusHistory.created_at.asc())
            .all()
        )
        
        return {
            "complaint": complaint,
            "status_history": status_history
        }
    
    def get_complaints_by_status(
        self, 
        status: ComplaintStatus, 
        limit: int = 100, 
        offset: int = 0
    ) -> List[db.Report]:
        """
        Get complaints filtered by status.
        
        Args:
            status: Status to filter by
            limit: Maximum number of results
            offset: Number of results to skip
            
        Returns:
            List of complaint records
        """
        return (
            self.db_session.query(db.Report)
            .filter(db.Report.status == status.value)
            .order_by(db.Report.created_at.desc())
            .offset(offset)
            .limit(limit)
            .all()
        )
    
    @cached(ttl=timedelta(minutes=10), key_prefix="complaint_stats")
    def get_complaint_statistics(self) -> Dict[str, Any]:
        """
        Get complaint statistics for admin dashboard with caching.
        
        Returns:
            Dict containing various complaint statistics
        """
        # Count by status
        status_counts = {}
        for status in ComplaintStatus:
            count = (
                self.db_session.query(db.Report)
                .filter(db.Report.status == status.value)
                .count()
            )
            status_counts[status.value] = count
        
        # Count by category
        category_counts = (
            self.db_session.query(db.Report.category, func.count(db.Report.id))
            .group_by(db.Report.category)
            .all()
        )
        
        # Count by priority
        priority_counts = (
            self.db_session.query(db.Report.priority, func.count(db.Report.id))
            .group_by(db.Report.priority)
            .all()
        )
        
        # Recent activity (last 30 days)
        thirty_days_ago = datetime.utcnow() - timedelta(days=30)
        recent_count = (
            self.db_session.query(db.Report)
            .filter(db.Report.created_at >= thirty_days_ago)
            .count()
        )
        
        # Average resolution time for resolved complaints
        resolved_complaints = (
            self.db_session.query(db.Report)
            .filter(and_(
                db.Report.status == ComplaintStatus.RESOLVED.value,
                db.Report.resolved_at.isnot(None)
            ))
            .all()
        )
        
        avg_resolution_hours = None
        if resolved_complaints:
            total_hours = sum([
                (complaint.resolved_at - complaint.created_at).total_seconds() / 3600
                for complaint in resolved_complaints
                if complaint.resolved_at
            ])
            avg_resolution_hours = total_hours / len(resolved_complaints)
        
        return {
            "total_complaints": sum(status_counts.values()),
            "status_counts": status_counts,
            "category_counts": dict(category_counts),
            "priority_counts": dict(priority_counts),
            "recent_complaints_30_days": recent_count,
            "average_resolution_hours": avg_resolution_hours
        }
    
    def bulk_update_status(
        self, 
        complaint_ids: List[str], 
        new_status: ComplaintStatus,
        changed_by: Optional[str] = None,
        notes: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Update status for multiple complaints in bulk.
        
        Args:
            complaint_ids: List of complaint IDs to update
            new_status: New status to set for all complaints
            changed_by: ID of user making the changes
            notes: Optional notes about the status changes
            
        Returns:
            Dict containing results of bulk update operation
        """
        successful_updates = []
        failed_updates = []
        
        for complaint_id in complaint_ids:
            try:
                result = self.update_complaint_status(
                    complaint_id=complaint_id,
                    new_status=new_status,
                    changed_by=changed_by,
                    notes=notes
                )
                successful_updates.append({
                    "complaint_id": complaint_id,
                    "result": result
                })
            except Exception as e:
                failed_updates.append({
                    "complaint_id": complaint_id,
                    "error": str(e)
                })
        
        return {
            "successful_updates": len(successful_updates),
            "failed_updates": len(failed_updates),
            "details": {
                "successful": successful_updates,
                "failed": failed_updates
            }
        }
    
    def get_valid_status_transitions(self, current_status: ComplaintStatus) -> List[str]:
        """
        Get list of valid status transitions for a given current status.
        
        Args:
            current_status: Current status of the complaint
            
        Returns:
            List of valid status values that can be transitioned to
        """
        return [status.value for status in self.STATUS_TRANSITIONS.get(current_status, [])]
    
    def _notify_status_change(self, complaint: db.Report, old_status: str, new_status: str, changed_by: Optional[str] = None):
        """
        Send notifications for complaint status changes.
        
        Args:
            complaint: The complaint that was updated
            old_status: Previous status
            new_status: New status
            changed_by: ID of user who made the change
        """
        try:
            # Import here to avoid circular imports
            from services.notification_service import get_notification_service
            from services.websocket_service import websocket_service
            import asyncio
            
            # Send database notification
            notification_service = get_notification_service(self.db_session)
            notification_service.notify_status_change(
                complaint_id=complaint.id,
                old_status=old_status,
                new_status=new_status,
                changed_by=changed_by
            )
            
            # Send real-time WebSocket notification if user is connected
            if complaint.user_id:
                try:
                    # Create a new event loop if one doesn't exist
                    try:
                        loop = asyncio.get_event_loop()
                    except RuntimeError:
                        loop = asyncio.new_event_loop()
                        asyncio.set_event_loop(loop)
                    
                    # Send WebSocket notification
                    loop.create_task(websocket_service.notify_status_change(
                        user_id=complaint.user_id,
                        complaint_id=complaint.id,
                        old_status=old_status,
                        new_status=new_status,
                        complaint_title=complaint.title
                    ))
                except Exception as ws_error:
                    print(f"Failed to send WebSocket notification: {ws_error}")
            
            # Send urgent notification if complaint is marked as urgent
            if complaint.priority == 'urgent' and new_status in ['submitted', 'under_review']:
                notification_service.notify_urgent_complaint(complaint.id)
                
                if complaint.user_id:
                    try:
                        loop.create_task(websocket_service.notify_urgent_complaint(
                            user_id=complaint.user_id,
                            complaint_id=complaint.id,
                            complaint_title=complaint.title
                        ))
                    except Exception as ws_error:
                        print(f"Failed to send urgent WebSocket notification: {ws_error}")
            
        except Exception as e:
            print(f"Failed to send status change notifications: {e}")
            # Don't raise the exception to avoid breaking the status update


# Service instance factory
def get_complaint_service(db_session: Session) -> ComplaintService:
    """Factory function to create ComplaintService instance."""
    return ComplaintService(db_session)