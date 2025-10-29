"""
Notification service for handling email notifications, real-time notifications, and user preferences.
"""

import json
import smtplib
from datetime import datetime, timedelta
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, func

import db
from models import ComplaintStatus, ComplaintPriority, NotificationCreate, NotificationPreferenceUpdate
from services.cache_service import cached, CacheKeys, CacheInvalidator, cache_service
import os
import requests


class EmailService:
    """Service for sending email notifications."""
    
    def __init__(self):
        self.smtp_server = os.getenv('SMTP_SERVER', 'localhost')
        self.smtp_port = int(os.getenv('SMTP_PORT', '587'))
        self.smtp_username = os.getenv('SMTP_USERNAME', '')
        self.smtp_password = os.getenv('SMTP_PASSWORD', '')
        self.from_email = os.getenv('FROM_EMAIL', 'noreply@civiceye.com')
        self.from_name = os.getenv('FROM_NAME', 'CivicEye')
        self.use_tls = os.getenv('SMTP_USE_TLS', 'true').lower() == 'true'
    
    def send_email(self, to_email: str, subject: str, html_content: str, text_content: str = None) -> bool:
        """
        Send an email notification.
        
        Args:
            to_email: Recipient email address
            subject: Email subject
            html_content: HTML email content
            text_content: Plain text email content (optional)
            
        Returns:
            True if email sent successfully, False otherwise
        """
        try:
            # Create message
            msg = MIMEMultipart('alternative')
            msg['Subject'] = subject
            msg['From'] = f"{self.from_name} <{self.from_email}>"
            msg['To'] = to_email
            
            # Add text content
            if text_content:
                text_part = MIMEText(text_content, 'plain')
                msg.attach(text_part)
            
            # Add HTML content
            html_part = MIMEText(html_content, 'html')
            msg.attach(html_part)
            
            # Send email
            with smtplib.SMTP(self.smtp_server, self.smtp_port) as server:
                if self.use_tls:
                    server.starttls()
                if self.smtp_username and self.smtp_password:
                    server.login(self.smtp_username, self.smtp_password)
                server.send_message(msg)
            
            return True
            
        except Exception as e:
            print(f"Failed to send email to {to_email}: {str(e)}")
            return False
    
    def generate_status_update_email(self, complaint_title: str, old_status: str, new_status: str, complaint_id: str) -> tuple:
        """
        Generate email content for status update notifications.
        
        Returns:
            Tuple of (subject, html_content, text_content)
        """
        subject = f"Complaint Status Update: {complaint_title}"
        
        text_content = f"""
Your complaint has been updated:

Complaint: {complaint_title}
Status changed from: {old_status.replace('_', ' ').title()}
Status changed to: {new_status.replace('_', ' ').title()}

You can view your complaint details at: [Complaint Link]

Thank you for using CivicEye!
        """.strip()
        
        html_content = f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>Complaint Status Update</title>
    <style>
        body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
        .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
        .header {{ background-color: #2563eb; color: white; padding: 20px; text-align: center; }}
        .content {{ padding: 20px; background-color: #f9fafb; }}
        .status-change {{ background-color: #e0f2fe; padding: 15px; border-radius: 5px; margin: 15px 0; }}
        .button {{ display: inline-block; padding: 12px 24px; background-color: #2563eb; color: white; text-decoration: none; border-radius: 5px; }}
        .footer {{ text-align: center; padding: 20px; color: #666; font-size: 12px; }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>CivicEye - Complaint Update</h1>
        </div>
        <div class="content">
            <h2>Your complaint status has been updated</h2>
            <p><strong>Complaint:</strong> {complaint_title}</p>
            
            <div class="status-change">
                <p><strong>Status Update:</strong></p>
                <p>From: <span style="color: #dc2626;">{old_status.replace('_', ' ').title()}</span></p>
                <p>To: <span style="color: #059669;">{new_status.replace('_', ' ').title()}</span></p>
            </div>
            
            <p>You can view the full details of your complaint by clicking the button below:</p>
            <p style="text-align: center;">
                <a href="#" class="button">View Complaint Details</a>
            </p>
        </div>
        <div class="footer">
            <p>Thank you for using CivicEye to improve your community!</p>
            <p>If you have any questions, please contact our support team.</p>
        </div>
    </div>
</body>
</html>
        """.strip()
        
        return subject, html_content, text_content
    
    def generate_urgent_alert_email(self, complaint_title: str, complaint_id: str) -> tuple:
        """
        Generate email content for urgent complaint alerts.
        
        Returns:
            Tuple of (subject, html_content, text_content)
        """
        subject = f"🚨 URGENT: Your complaint requires immediate attention - {complaint_title}"
        
        text_content = f"""
URGENT ALERT: Your complaint has been marked as urgent and requires immediate attention.

Complaint: {complaint_title}
Priority: URGENT

Our team has been notified and will address this issue as soon as possible.

You can view your complaint details at: [Complaint Link]

Thank you for using CivicEye!
        """.strip()
        
        html_content = f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>Urgent Complaint Alert</title>
    <style>
        body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
        .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
        .header {{ background-color: #dc2626; color: white; padding: 20px; text-align: center; }}
        .content {{ padding: 20px; background-color: #fef2f2; }}
        .urgent-alert {{ background-color: #fee2e2; padding: 15px; border-radius: 5px; margin: 15px 0; border-left: 4px solid #dc2626; }}
        .button {{ display: inline-block; padding: 12px 24px; background-color: #dc2626; color: white; text-decoration: none; border-radius: 5px; }}
        .footer {{ text-align: center; padding: 20px; color: #666; font-size: 12px; }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🚨 CivicEye - URGENT ALERT</h1>
        </div>
        <div class="content">
            <h2>Your complaint requires immediate attention</h2>
            
            <div class="urgent-alert">
                <h3>🚨 URGENT PRIORITY</h3>
                <p><strong>Complaint:</strong> {complaint_title}</p>
                <p>This complaint has been escalated to urgent priority and our team has been immediately notified.</p>
            </div>
            
            <p>We understand the urgency of this matter and will address it as soon as possible. You will receive updates as we work to resolve this issue.</p>
            
            <p style="text-align: center;">
                <a href="#" class="button">View Complaint Details</a>
            </p>
        </div>
        <div class="footer">
            <p>Thank you for using CivicEye to improve your community!</p>
            <p>For immediate assistance, please contact our emergency hotline.</p>
        </div>
    </div>
</body>
</html>
        """.strip()
        
        return subject, html_content, text_content
    
    def generate_weekly_digest_email(self, user_name: str, complaints_summary: Dict[str, Any]) -> tuple:
        """
        Generate email content for weekly digest notifications.
        
        Args:
            user_name: Name of the user
            complaints_summary: Summary of user's complaints activity
            
        Returns:
            Tuple of (subject, html_content, text_content)
        """
        subject = "CivicEye Weekly Digest - Your Complaint Activity Summary"
        
        total_complaints = complaints_summary.get('total_complaints', 0)
        new_complaints = complaints_summary.get('new_complaints', 0)
        updated_complaints = complaints_summary.get('updated_complaints', 0)
        resolved_complaints = complaints_summary.get('resolved_complaints', 0)
        
        text_content = f"""
Hello {user_name},

Here's your weekly CivicEye activity summary:

📊 Your Complaints Overview:
- Total active complaints: {total_complaints}
- New complaints this week: {new_complaints}
- Complaints with updates: {updated_complaints}
- Complaints resolved: {resolved_complaints}

Thank you for helping improve your community with CivicEye!

Best regards,
The CivicEye Team
        """.strip()
        
        html_content = f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>CivicEye Weekly Digest</title>
    <style>
        body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
        .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
        .header {{ background-color: #2563eb; color: white; padding: 20px; text-align: center; }}
        .content {{ padding: 20px; background-color: #f9fafb; }}
        .stats-grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 15px; margin: 20px 0; }}
        .stat-card {{ background-color: white; padding: 15px; border-radius: 8px; text-align: center; border: 1px solid #e5e7eb; }}
        .stat-number {{ font-size: 24px; font-weight: bold; color: #2563eb; }}
        .stat-label {{ font-size: 14px; color: #6b7280; }}
        .footer {{ text-align: center; padding: 20px; color: #666; font-size: 12px; }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>📊 CivicEye Weekly Digest</h1>
            <p>Your complaint activity summary</p>
        </div>
        <div class="content">
            <h2>Hello {user_name},</h2>
            <p>Here's your weekly CivicEye activity summary:</p>
            
            <div class="stats-grid">
                <div class="stat-card">
                    <div class="stat-number">{total_complaints}</div>
                    <div class="stat-label">Total Active Complaints</div>
                </div>
                <div class="stat-card">
                    <div class="stat-number">{new_complaints}</div>
                    <div class="stat-label">New This Week</div>
                </div>
                <div class="stat-card">
                    <div class="stat-number">{updated_complaints}</div>
                    <div class="stat-label">With Updates</div>
                </div>
                <div class="stat-card">
                    <div class="stat-number">{resolved_complaints}</div>
                    <div class="stat-label">Resolved</div>
                </div>
            </div>
            
            <p>Thank you for helping improve your community with CivicEye!</p>
        </div>
        <div class="footer">
            <p>Best regards,<br>The CivicEye Team</p>
            <p>You can update your notification preferences in your account settings.</p>
        </div>
    </div>
</body>
</html>
        """.strip()
        
        return subject, html_content, text_content


class SMSService:
    """Service for sending SMS notifications via Twilio."""
    
    def __init__(self):
        self.account_sid = os.getenv('TWILIO_ACCOUNT_SID', '')
        self.auth_token = os.getenv('TWILIO_AUTH_TOKEN', '')
        self.from_phone = os.getenv('TWILIO_PHONE_NUMBER', '')
        self.enabled = bool(self.account_sid and self.auth_token and self.from_phone)
    
    def send_sms(self, to_phone: str, message: str) -> bool:
        """
        Send an SMS notification.
        
        Args:
            to_phone: Recipient phone number (E.164 format)
            message: SMS message content
            
        Returns:
            True if SMS sent successfully, False otherwise
        """
        if not self.enabled:
            print("SMS service not configured - skipping SMS notification")
            return False
        
        try:
            # Twilio API endpoint
            url = f"https://api.twilio.com/2010-04-01/Accounts/{self.account_sid}/Messages.json"
            
            # Prepare data
            data = {
                'From': self.from_phone,
                'To': to_phone,
                'Body': message
            }
            
            # Send request
            response = requests.post(
                url,
                data=data,
                auth=(self.account_sid, self.auth_token)
            )
            
            if response.status_code == 201:
                return True
            else:
                print(f"Failed to send SMS: {response.status_code} - {response.text}")
                return False
                
        except Exception as e:
            print(f"Failed to send SMS to {to_phone}: {str(e)}")
            return False
    
    def generate_status_update_sms(self, complaint_title: str, new_status: str) -> str:
        """
        Generate SMS content for status update notifications.
        
        Args:
            complaint_title: Title of the complaint
            new_status: New status of the complaint
            
        Returns:
            SMS message content
        """
        return f"CivicEye: Your complaint '{complaint_title[:50]}...' status updated to {new_status.replace('_', ' ').title()}. Check the app for details."
    
    def generate_urgent_alert_sms(self, complaint_title: str) -> str:
        """
        Generate SMS content for urgent complaint alerts.
        
        Args:
            complaint_title: Title of the complaint
            
        Returns:
            SMS message content
        """
        return f"🚨 CivicEye URGENT: Your complaint '{complaint_title[:40]}...' has been marked urgent and will receive immediate attention."


class NotificationService:
    """Service for managing notifications and user preferences."""
    
    def __init__(self, db_session: Session):
        self.db_session = db_session
        self.email_service = EmailService()
        self.sms_service = SMSService()
    
    def create_notification(
        self, 
        user_id: str, 
        notification_type: str, 
        title: str, 
        message: str,
        complaint_id: Optional[str] = None,
        priority: str = "normal",
        metadata: Optional[Dict[str, Any]] = None
    ) -> db.Notification:
        """
        Create a new notification.
        
        Args:
            user_id: ID of the user to notify
            notification_type: Type of notification (status_update, urgent_alert, etc.)
            title: Notification title
            message: Notification message
            complaint_id: Related complaint ID (optional)
            priority: Notification priority (low, normal, high, urgent)
            metadata: Additional metadata as dict
            
        Returns:
            Created notification object
        """
        notification = db.Notification(
            user_id=user_id,
            complaint_id=complaint_id,
            type=notification_type,
            title=title,
            message=message,
            priority=priority,
            extra_data=json.dumps(metadata) if metadata else None
        )
        
        self.db_session.add(notification)
        self.db_session.commit()
        self.db_session.refresh(notification)
        
        # Send notification based on user preferences
        self._send_notification(notification)
        
        return notification
    
    def _send_notification(self, notification: db.Notification):
        """
        Send notification via enabled channels based on user preferences.
        
        Args:
            notification: Notification object to send
        """
        # Get user and preferences
        user = self.db_session.query(db.User).filter(db.User.id == notification.user_id).first()
        if not user:
            return
        
        preferences = self.get_user_notification_preferences(notification.user_id)
        
        # Check if this type of notification is enabled
        if notification.type == 'status_update' and not preferences.status_updates:
            return
        elif notification.type == 'urgent_alert' and not preferences.urgent_alerts:
            return
        
        # Send email notification
        if preferences.email_enabled and user.email:
            self._send_email_notification(notification, user)
        
        # Send SMS notification for urgent alerts
        if preferences.sms_enabled and user.phone and notification.priority == 'urgent':
            self._send_sms_notification(notification, user)
        
        # Mark notification as processed
        notification.sent_at = datetime.utcnow()
        self.db_session.commit()
    
    def _send_email_notification(self, notification: db.Notification, user: db.User):
        """
        Send email notification to user.
        
        Args:
            notification: Notification to send
            user: User to send notification to
        """
        try:
            if notification.type == 'status_update':
                # Get complaint details for status update
                complaint = self.db_session.query(db.Report).filter(db.Report.id == notification.complaint_id).first()
                if complaint:
                    extra_data = json.loads(notification.extra_data) if notification.extra_data else {}
                    old_status = extra_data.get('old_status', 'unknown')
                    new_status = extra_data.get('new_status', complaint.status)
                    
                    subject, html_content, text_content = self.email_service.generate_status_update_email(
                        complaint.title, old_status, new_status, complaint.id
                    )
            elif notification.type == 'urgent_alert':
                complaint = self.db_session.query(db.Report).filter(db.Report.id == notification.complaint_id).first()
                if complaint:
                    subject, html_content, text_content = self.email_service.generate_urgent_alert_email(
                        complaint.title, complaint.id
                    )
            elif notification.type == 'weekly_digest':
                # Get digest data from metadata
                extra_data = json.loads(notification.extra_data) if notification.extra_data else {}
                subject, html_content, text_content = self.email_service.generate_weekly_digest_email(
                    extra_data.get('user_name', 'CivicEye User'), extra_data
                )
            else:
                # Generic notification email
                subject = notification.title
                html_content = f"""
                <html>
                <body>
                    <h2>{notification.title}</h2>
                    <p>{notification.message}</p>
                    <p>Thank you for using CivicEye!</p>
                </body>
                </html>
                """
                text_content = f"{notification.title}\n\n{notification.message}\n\nThank you for using CivicEye!"
            
            # Send the email
            success = self.email_service.send_email(user.email, subject, html_content, text_content)
            notification.is_sent_email = success
            
        except Exception as e:
            print(f"Failed to send email notification: {str(e)}")
            notification.is_sent_email = False
        
        self.db_session.commit()
    
    def _send_sms_notification(self, notification: db.Notification, user: db.User):
        """
        Send SMS notification to user.
        
        Args:
            notification: Notification to send
            user: User to send notification to
        """
        try:
            if notification.type == 'status_update':
                complaint = self.db_session.query(db.Report).filter(db.Report.id == notification.complaint_id).first()
                if complaint:
                    extra_data = json.loads(notification.extra_data) if notification.extra_data else {}
                    new_status = extra_data.get('new_status', complaint.status)
                    message = self.sms_service.generate_status_update_sms(complaint.title, new_status)
            elif notification.type == 'urgent_alert':
                complaint = self.db_session.query(db.Report).filter(db.Report.id == notification.complaint_id).first()
                if complaint:
                    message = self.sms_service.generate_urgent_alert_sms(complaint.title)
            else:
                # Generic SMS notification
                message = f"CivicEye: {notification.title} - {notification.message[:100]}..."
            
            # Send the SMS
            success = self.sms_service.send_sms(user.phone, message)
            notification.is_sent_sms = success
            
        except Exception as e:
            print(f"Failed to send SMS notification: {str(e)}")
            notification.is_sent_sms = False
        
        self.db_session.commit()
    
    def notify_status_change(
        self, 
        complaint_id: str, 
        old_status: str, 
        new_status: str, 
        changed_by: Optional[str] = None
    ):
        """
        Create notification for complaint status change.
        
        Args:
            complaint_id: ID of the complaint
            old_status: Previous status
            new_status: New status
            changed_by: ID of user who made the change
        """
        # Get complaint and user
        complaint = self.db_session.query(db.Report).filter(db.Report.id == complaint_id).first()
        if not complaint or not complaint.user_id:
            return
        
        # Create notification
        title = f"Status Update: {complaint.title}"
        message = f"Your complaint status has been updated from {old_status.replace('_', ' ').title()} to {new_status.replace('_', ' ').title()}."
        
        metadata = {
            'old_status': old_status,
            'new_status': new_status,
            'changed_by': changed_by
        }
        
        # Determine priority based on new status
        priority = "high" if new_status in ['resolved', 'closed'] else "normal"
        
        self.create_notification(
            user_id=complaint.user_id,
            notification_type='status_update',
            title=title,
            message=message,
            complaint_id=complaint_id,
            priority=priority,
            metadata=metadata
        )
    
    def notify_urgent_complaint(self, complaint_id: str):
        """
        Create urgent notification for high-priority complaints.
        
        Args:
            complaint_id: ID of the urgent complaint
        """
        complaint = self.db_session.query(db.Report).filter(db.Report.id == complaint_id).first()
        if not complaint or not complaint.user_id:
            return
        
        title = f"🚨 URGENT: {complaint.title}"
        message = "Your complaint has been marked as urgent and will receive immediate attention from our team."
        
        self.create_notification(
            user_id=complaint.user_id,
            notification_type='urgent_alert',
            title=title,
            message=message,
            complaint_id=complaint_id,
            priority='urgent'
        )
    
    def get_user_notifications(
        self, 
        user_id: str, 
        page: int = 1, 
        per_page: int = 20,
        unread_only: bool = False
    ) -> Dict[str, Any]:
        """
        Get notifications for a user with pagination.
        
        Args:
            user_id: ID of the user
            page: Page number
            per_page: Items per page
            unread_only: If True, only return unread notifications
            
        Returns:
            Dict containing notifications and pagination info
        """
        query = self.db_session.query(db.Notification).filter(db.Notification.user_id == user_id)
        
        if unread_only:
            query = query.filter(db.Notification.is_read == False)
        
        # Get total count
        total = query.count()
        
        # Get unread count
        unread_count = (
            self.db_session.query(db.Notification)
            .filter(and_(db.Notification.user_id == user_id, db.Notification.is_read == False))
            .count()
        )
        
        # Apply pagination
        offset = (page - 1) * per_page
        notifications = (
            query.order_by(db.Notification.created_at.desc())
            .offset(offset)
            .limit(per_page)
            .all()
        )
        
        pages = (total + per_page - 1) // per_page
        
        return {
            'notifications': notifications,
            'total': total,
            'unread_count': unread_count,
            'page': page,
            'per_page': per_page,
            'pages': pages
        }
    
    def mark_notifications_read(self, user_id: str, notification_ids: List[str]) -> int:
        """
        Mark notifications as read.
        
        Args:
            user_id: ID of the user
            notification_ids: List of notification IDs to mark as read
            
        Returns:
            Number of notifications marked as read
        """
        updated = (
            self.db_session.query(db.Notification)
            .filter(and_(
                db.Notification.user_id == user_id,
                db.Notification.id.in_(notification_ids),
                db.Notification.is_read == False
            ))
            .update({
                'is_read': True,
                'read_at': datetime.utcnow()
            }, synchronize_session=False)
        )
        
        self.db_session.commit()
        return updated
    
    def get_user_notification_preferences(self, user_id: str) -> db.NotificationPreference:
        """
        Get user notification preferences, creating default if not exists.
        
        Args:
            user_id: ID of the user
            
        Returns:
            NotificationPreference object
        """
        preferences = (
            self.db_session.query(db.NotificationPreference)
            .filter(db.NotificationPreference.user_id == user_id)
            .first()
        )
        
        if not preferences:
            # Create default preferences
            preferences = db.NotificationPreference(
                user_id=user_id,
                email_enabled=True,
                push_enabled=True,
                sms_enabled=False,
                status_updates=True,
                urgent_alerts=True,
                weekly_digest=True
            )
            self.db_session.add(preferences)
            self.db_session.commit()
            self.db_session.refresh(preferences)
        
        return preferences
    
    def update_user_notification_preferences(
        self, 
        user_id: str, 
        preferences_data: NotificationPreferenceUpdate
    ) -> db.NotificationPreference:
        """
        Update user notification preferences.
        
        Args:
            user_id: ID of the user
            preferences_data: Updated preference data
            
        Returns:
            Updated NotificationPreference object
        """
        preferences = self.get_user_notification_preferences(user_id)
        
        # Update preferences
        for field, value in preferences_data.dict(exclude_unset=True).items():
            setattr(preferences, field, value)
        
        preferences.updated_at = datetime.utcnow()
        self.db_session.commit()
        self.db_session.refresh(preferences)
        
        return preferences
    
    @cached(ttl=timedelta(minutes=5), key_prefix="notification_stats")
    def get_notification_statistics(self, user_id: str) -> Dict[str, Any]:
        """
        Get notification statistics for a user.
        
        Args:
            user_id: ID of the user
            
        Returns:
            Dict containing notification statistics
        """
        # Total notifications
        total = (
            self.db_session.query(db.Notification)
            .filter(db.Notification.user_id == user_id)
            .count()
        )
        
        # Unread notifications
        unread = (
            self.db_session.query(db.Notification)
            .filter(and_(db.Notification.user_id == user_id, db.Notification.is_read == False))
            .count()
        )
        
        # Notifications by type
        type_counts = (
            self.db_session.query(db.Notification.type, func.count(db.Notification.id))
            .filter(db.Notification.user_id == user_id)
            .group_by(db.Notification.type)
            .all()
        )
        
        # Recent notifications (last 7 days)
        seven_days_ago = datetime.utcnow() - timedelta(days=7)
        recent = (
            self.db_session.query(db.Notification)
            .filter(and_(
                db.Notification.user_id == user_id,
                db.Notification.created_at >= seven_days_ago
            ))
            .count()
        )
        
        return {
            'total_notifications': total,
            'unread_notifications': unread,
            'type_counts': dict(type_counts),
            'recent_notifications_7_days': recent
        }
    
    def generate_weekly_digest(self, user_id: str) -> Optional[Dict[str, Any]]:
        """
        Generate weekly digest data for a user.
        
        Args:
            user_id: ID of the user
            
        Returns:
            Dict containing weekly digest data or None if no activity
        """
        # Get user
        user = self.db_session.query(db.User).filter(db.User.id == user_id).first()
        if not user:
            return None
        
        # Check if user wants weekly digest
        preferences = self.get_user_notification_preferences(user_id)
        if not preferences.weekly_digest:
            return None
        
        # Calculate date range (last 7 days)
        end_date = datetime.utcnow()
        start_date = end_date - timedelta(days=7)
        
        # Get user's complaints
        user_complaints = (
            self.db_session.query(db.Report)
            .filter(db.Report.user_id == user_id)
            .all()
        )
        
        # Count total active complaints (not closed)
        total_complaints = len([c for c in user_complaints if c.status != 'closed'])
        
        # Count new complaints this week
        new_complaints = (
            self.db_session.query(db.Report)
            .filter(and_(
                db.Report.user_id == user_id,
                db.Report.created_at >= start_date,
                db.Report.created_at <= end_date
            ))
            .count()
        )
        
        # Count complaints with status updates this week
        updated_complaints = (
            self.db_session.query(db.ComplaintStatusHistory.complaint_id)
            .join(db.Report, db.ComplaintStatusHistory.complaint_id == db.Report.id)
            .filter(and_(
                db.Report.user_id == user_id,
                db.ComplaintStatusHistory.created_at >= start_date,
                db.ComplaintStatusHistory.created_at <= end_date
            ))
            .distinct()
            .count()
        )
        
        # Count resolved complaints this week
        resolved_complaints = (
            self.db_session.query(db.Report)
            .filter(and_(
                db.Report.user_id == user_id,
                db.Report.resolved_at >= start_date,
                db.Report.resolved_at <= end_date
            ))
            .count()
        )
        
        # Only send digest if there's some activity
        if new_complaints == 0 and updated_complaints == 0 and resolved_complaints == 0:
            return None
        
        return {
            'user_name': user.name or user.email or 'CivicEye User',
            'total_complaints': total_complaints,
            'new_complaints': new_complaints,
            'updated_complaints': updated_complaints,
            'resolved_complaints': resolved_complaints,
            'week_start': start_date.strftime('%Y-%m-%d'),
            'week_end': end_date.strftime('%Y-%m-%d')
        }
    
    def send_weekly_digest(self, user_id: str) -> bool:
        """
        Send weekly digest notification to a user.
        
        Args:
            user_id: ID of the user
            
        Returns:
            True if digest was sent, False otherwise
        """
        digest_data = self.generate_weekly_digest(user_id)
        if not digest_data:
            return False
        
        # Create weekly digest notification
        notification = self.create_notification(
            user_id=user_id,
            notification_type='weekly_digest',
            title='Your Weekly CivicEye Activity Summary',
            message=f"You have {digest_data['total_complaints']} active complaints with {digest_data['updated_complaints']} updates this week.",
            priority='low',
            metadata=digest_data
        )
        
        return True
    
    def send_weekly_digests_to_all_users(self) -> Dict[str, int]:
        """
        Send weekly digest notifications to all users who have it enabled.
        
        Returns:
            Dict containing statistics about digest sending
        """
        # Get all users with weekly digest enabled
        users_with_digest = (
            self.db_session.query(db.User)
            .join(db.NotificationPreference, db.User.id == db.NotificationPreference.user_id)
            .filter(db.NotificationPreference.weekly_digest == True)
            .all()
        )
        
        sent_count = 0
        skipped_count = 0
        
        for user in users_with_digest:
            try:
                if self.send_weekly_digest(user.id):
                    sent_count += 1
                else:
                    skipped_count += 1
            except Exception as e:
                print(f"Failed to send weekly digest to user {user.id}: {e}")
                skipped_count += 1
        
        return {
            'total_users': len(users_with_digest),
            'sent_count': sent_count,
            'skipped_count': skipped_count
        }


# Service instance factory
def get_notification_service(db_session: Session) -> NotificationService:
    """Factory function to create NotificationService instance."""
    return NotificationService(db_session)