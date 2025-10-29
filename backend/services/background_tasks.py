"""
Background task service for scheduled operations like weekly digests.
"""

import asyncio
import schedule
import time
from datetime import datetime, timedelta
from typing import Dict, Any
from sqlalchemy.orm import Session

import db
from services.notification_service import get_notification_service


class BackgroundTaskService:
    """Service for managing background tasks and scheduled operations."""
    
    def __init__(self):
        self.running = False
        self.tasks = []
    
    def start(self):
        """Start the background task scheduler."""
        if self.running:
            return
        
        self.running = True
        
        # Schedule weekly digest to run every Sunday at 9 AM
        schedule.every().sunday.at("09:00").do(self.send_weekly_digests)
        
        # Schedule cleanup of old notifications every day at 2 AM
        schedule.every().day.at("02:00").do(self.cleanup_old_notifications)
        
        print("Background task scheduler started")
        
        # Run scheduler in background
        asyncio.create_task(self._run_scheduler())
    
    def stop(self):
        """Stop the background task scheduler."""
        self.running = False
        schedule.clear()
        print("Background task scheduler stopped")
    
    async def _run_scheduler(self):
        """Run the task scheduler loop."""
        while self.running:
            schedule.run_pending()
            await asyncio.sleep(60)  # Check every minute
    
    def send_weekly_digests(self):
        """Send weekly digest notifications to all eligible users."""
        print(f"Starting weekly digest task at {datetime.utcnow()}")
        
        db_session = db.SessionLocal()
        try:
            notification_service = get_notification_service(db_session)
            result = notification_service.send_weekly_digests_to_all_users()
            
            print(f"Weekly digest task completed: {result}")
            
        except Exception as e:
            print(f"Error in weekly digest task: {e}")
        finally:
            db_session.close()
    
    def cleanup_old_notifications(self):
        """Clean up old notifications to prevent database bloat."""
        print(f"Starting notification cleanup task at {datetime.utcnow()}")
        
        db_session = db.SessionLocal()
        try:
            # Delete notifications older than 90 days
            cutoff_date = datetime.utcnow() - timedelta(days=90)
            
            deleted_count = (
                db_session.query(db.Notification)
                .filter(db.Notification.created_at < cutoff_date)
                .delete()
            )
            
            db_session.commit()
            print(f"Notification cleanup completed: {deleted_count} old notifications deleted")
            
        except Exception as e:
            print(f"Error in notification cleanup task: {e}")
            db_session.rollback()
        finally:
            db_session.close()
    
    def send_urgent_complaint_alerts(self):
        """Check for urgent complaints and send immediate alerts."""
        print(f"Checking for urgent complaints at {datetime.utcnow()}")
        
        db_session = db.SessionLocal()
        try:
            # Find urgent complaints that haven't been notified in the last hour
            one_hour_ago = datetime.utcnow() - timedelta(hours=1)
            
            urgent_complaints = (
                db_session.query(db.Report)
                .filter(
                    db.Report.priority == 'urgent',
                    db.Report.status.in_(['submitted', 'under_review']),
                    db.Report.created_at >= one_hour_ago
                )
                .all()
            )
            
            notification_service = get_notification_service(db_session)
            
            for complaint in urgent_complaints:
                if complaint.user_id:
                    # Check if we already sent an urgent notification for this complaint
                    existing_notification = (
                        db_session.query(db.Notification)
                        .filter(
                            db.Notification.complaint_id == complaint.id,
                            db.Notification.type == 'urgent_alert',
                            db.Notification.created_at >= one_hour_ago
                        )
                        .first()
                    )
                    
                    if not existing_notification:
                        notification_service.notify_urgent_complaint(complaint.id)
            
            print(f"Urgent complaint check completed: {len(urgent_complaints)} urgent complaints processed")
            
        except Exception as e:
            print(f"Error in urgent complaint alert task: {e}")
        finally:
            db_session.close()


# Global background task service instance
background_task_service = BackgroundTaskService()


def start_background_tasks():
    """Start background task service."""
    background_task_service.start()


def stop_background_tasks():
    """Stop background task service."""
    background_task_service.stop()