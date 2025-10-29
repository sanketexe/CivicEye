"""
Notification management endpoints for CivicEye API.
Handles notification preferences, real-time notifications, and WebSocket connections.
"""

from datetime import datetime
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect, Query, status
from sqlalchemy.orm import Session

import db
from auth import get_current_user, require_admin
from models import (
    NotificationResponse, NotificationListResponse, NotificationPreferenceResponse,
    NotificationPreferenceUpdate, NotificationMarkReadRequest, UserResponse,
    SuccessResponse, ErrorResponse
)
from services.notification_service import get_notification_service, NotificationService
from services.websocket_service import handle_websocket_connection, websocket_service, connection_manager
from api_standards import create_success_response, create_error_response, get_correlation_id


router = APIRouter()


def get_db():
    """Get database session."""
    database = db.SessionLocal()
    try:
        yield database
    finally:
        database.close()


@router.websocket("/ws/{user_id}")
async def websocket_endpoint(websocket: WebSocket, user_id: str):
    """
    WebSocket endpoint for real-time notifications.
    
    **Connection Flow:**
    1. Client connects with authenticated user ID
    2. Server accepts connection and sends welcome message
    3. Client can send ping messages to keep connection alive
    4. Server sends real-time notifications as they occur
    5. Client can send mark_read messages to update notification status
    
    **Message Types:**
    - `ping`: Client heartbeat (server responds with `pong`)
    - `pong`: Server heartbeat response
    - `status_update`: Complaint status change notification
    - `urgent_alert`: Urgent complaint notification
    - `new_complaint`: New complaint notification (admin only)
    - `system`: System-wide messages
    - `error`: Error messages
    
    **Message Format:**
    ```json
    {
        "type": "status_update",
        "data": {
            "complaint_id": "123",
            "complaint_title": "Pothole on Main St",
            "old_status": "submitted",
            "new_status": "in_progress",
            "message": "Your complaint status has been updated",
            "timestamp": "2024-01-01T12:00:00Z"
        },
        "user_id": "user123",
        "complaint_id": "123",
        "timestamp": "2024-01-01T12:00:00Z"
    }
    ```
    """
    # Note: In a production environment, you would validate the user_id
    # against the JWT token or session. For this implementation,
    # we assume the user_id is validated by the client.
    
    await handle_websocket_connection(websocket, user_id)


@router.get(
    "/",
    response_model=NotificationListResponse,
    summary="Get User Notifications",
    description="""
    Retrieve notifications for the authenticated user with pagination and filtering options.
    
    **Features:**
    - Paginated results with configurable page size
    - Filter by read/unread status
    - Ordered by creation date (newest first)
    - Includes unread count for UI badges
    
    **Use Cases:**
    - Display notification list in user dashboard
    - Show unread notification count in navigation
    - Load more notifications with pagination
    """,
    responses={
        200: {
            "description": "Notifications retrieved successfully",
            "content": {
                "application/json": {
                    "example": {
                        "notifications": [
                            {
                                "id": "notif123",
                                "user_id": "user123",
                                "complaint_id": "complaint123",
                                "type": "status_update",
                                "title": "Complaint Status Updated",
                                "message": "Your complaint has been updated to In Progress",
                                "is_read": False,
                                "priority": "normal",
                                "created_at": "2024-01-01T12:00:00Z"
                            }
                        ],
                        "total": 25,
                        "unread_count": 5,
                        "page": 1,
                        "per_page": 20,
                        "pages": 2
                    }
                }
            }
        }
    }
)
async def get_notifications(
    page: int = Query(1, ge=1, description="Page number"),
    per_page: int = Query(20, ge=1, le=100, description="Items per page"),
    unread_only: bool = Query(False, description="Show only unread notifications"),
    current_user: UserResponse = Depends(get_current_user),
    db_session: Session = Depends(get_db)
):
    """Get notifications for the authenticated user."""
    try:
        notification_service = get_notification_service(db_session)
        result = notification_service.get_user_notifications(
            user_id=current_user.id,
            page=page,
            per_page=per_page,
            unread_only=unread_only
        )
        
        return NotificationListResponse(**result)
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve notifications: {str(e)}"
        )


@router.post(
    "/mark-read",
    response_model=SuccessResponse,
    summary="Mark Notifications as Read",
    description="""
    Mark one or more notifications as read for the authenticated user.
    
    **Features:**
    - Bulk mark multiple notifications as read
    - Updates read timestamp
    - Returns count of notifications marked
    - Only affects unread notifications owned by the user
    
    **Use Cases:**
    - Mark notification as read when user clicks on it
    - Mark all notifications as read with "Mark All Read" button
    - Clear notification badges after user interaction
    """,
    responses={
        200: {
            "description": "Notifications marked as read successfully",
            "content": {
                "application/json": {
                    "example": {
                        "success": True,
                        "message": "3 notifications marked as read",
                        "data": {
                            "marked_count": 3,
                            "notification_ids": ["notif1", "notif2", "notif3"]
                        }
                    }
                }
            }
        }
    }
)
async def mark_notifications_read(
    request: NotificationMarkReadRequest,
    current_user: UserResponse = Depends(get_current_user),
    db_session: Session = Depends(get_db)
):
    """Mark notifications as read."""
    try:
        notification_service = get_notification_service(db_session)
        marked_count = notification_service.mark_notifications_read(
            user_id=current_user.id,
            notification_ids=request.notification_ids
        )
        
        return create_success_response(
            message=f"{marked_count} notifications marked as read",
            data={
                "marked_count": marked_count,
                "notification_ids": request.notification_ids
            }
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to mark notifications as read: {str(e)}"
        )


@router.get(
    "/preferences",
    response_model=NotificationPreferenceResponse,
    summary="Get Notification Preferences",
    description="""
    Retrieve notification preferences for the authenticated user.
    
    **Preference Types:**
    - **Email Notifications**: Enable/disable email notifications
    - **Push Notifications**: Enable/disable real-time push notifications
    - **SMS Notifications**: Enable/disable SMS notifications (if supported)
    - **Status Updates**: Receive notifications for complaint status changes
    - **Urgent Alerts**: Receive notifications for urgent complaints
    - **Weekly Digest**: Receive weekly summary emails
    
    **Default Behavior:**
    - If no preferences exist, default preferences are created automatically
    - Email and push notifications are enabled by default
    - SMS notifications are disabled by default
    """,
    responses={
        200: {
            "description": "Notification preferences retrieved successfully",
            "content": {
                "application/json": {
                    "example": {
                        "id": "pref123",
                        "user_id": "user123",
                        "email_enabled": True,
                        "push_enabled": True,
                        "sms_enabled": False,
                        "status_updates": True,
                        "urgent_alerts": True,
                        "weekly_digest": True,
                        "created_at": "2024-01-01T10:00:00Z",
                        "updated_at": "2024-01-01T10:00:00Z"
                    }
                }
            }
        }
    }
)
async def get_notification_preferences(
    current_user: UserResponse = Depends(get_current_user),
    db_session: Session = Depends(get_db)
):
    """Get notification preferences for the authenticated user."""
    try:
        notification_service = get_notification_service(db_session)
        preferences = notification_service.get_user_notification_preferences(current_user.id)
        return NotificationPreferenceResponse.from_orm(preferences)
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve notification preferences: {str(e)}"
        )


@router.put(
    "/preferences",
    response_model=NotificationPreferenceResponse,
    summary="Update Notification Preferences",
    description="""
    Update notification preferences for the authenticated user.
    
    **Updatable Preferences:**
    - `email_enabled`: Enable/disable email notifications
    - `push_enabled`: Enable/disable real-time push notifications  
    - `sms_enabled`: Enable/disable SMS notifications
    - `status_updates`: Receive complaint status change notifications
    - `urgent_alerts`: Receive urgent complaint notifications
    - `weekly_digest`: Receive weekly summary emails
    
    **Partial Updates:**
    - Only provided fields will be updated
    - Omitted fields will retain their current values
    - All boolean fields accept `true` or `false`
    
    **Impact:**
    - Changes take effect immediately for new notifications
    - Existing notifications are not affected
    - WebSocket connections will respect updated preferences
    """,
    responses={
        200: {
            "description": "Notification preferences updated successfully",
            "content": {
                "application/json": {
                    "example": {
                        "id": "pref123",
                        "user_id": "user123",
                        "email_enabled": False,
                        "push_enabled": True,
                        "sms_enabled": False,
                        "status_updates": True,
                        "urgent_alerts": True,
                        "weekly_digest": False,
                        "updated_at": "2024-01-01T12:00:00Z"
                    }
                }
            }
        }
    }
)
async def update_notification_preferences(
    preferences_update: NotificationPreferenceUpdate,
    current_user: UserResponse = Depends(get_current_user),
    db_session: Session = Depends(get_db)
):
    """Update notification preferences for the authenticated user."""
    try:
        notification_service = get_notification_service(db_session)
        updated_preferences = notification_service.update_user_notification_preferences(
            user_id=current_user.id,
            preferences_data=preferences_update
        )
        
        return NotificationPreferenceResponse.from_orm(updated_preferences)
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update notification preferences: {str(e)}"
        )


@router.get(
    "/stats",
    response_model=dict,
    summary="Get Notification Statistics",
    description="""
    Get notification statistics for the authenticated user.
    
    **Statistics Included:**
    - Total notification count
    - Unread notification count
    - Notifications by type (status_update, urgent_alert, etc.)
    - Recent notifications (last 7 days)
    
    **Use Cases:**
    - Display notification metrics in user dashboard
    - Show notification trends and patterns
    - Help users understand their notification activity
    """,
    responses={
        200: {
            "description": "Notification statistics retrieved successfully",
            "content": {
                "application/json": {
                    "example": {
                        "total_notifications": 45,
                        "unread_notifications": 8,
                        "type_counts": {
                            "status_update": 30,
                            "urgent_alert": 5,
                            "weekly_digest": 10
                        },
                        "recent_notifications_7_days": 12
                    }
                }
            }
        }
    }
)
async def get_notification_stats(
    current_user: UserResponse = Depends(get_current_user),
    db_session: Session = Depends(get_db)
):
    """Get notification statistics for the authenticated user."""
    try:
        notification_service = get_notification_service(db_session)
        stats = notification_service.get_notification_statistics(current_user.id)
        return stats
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve notification statistics: {str(e)}"
        )


@router.get(
    "/websocket/stats",
    response_model=dict,
    summary="Get WebSocket Connection Statistics",
    description="""
    Get real-time WebSocket connection statistics (Admin only).
    
    **Statistics Included:**
    - Total active connections
    - Number of connected users
    - List of connected user IDs
    
    **Admin Use Cases:**
    - Monitor real-time connection health
    - Debug WebSocket connectivity issues
    - Track user engagement with real-time features
    """,
    responses={
        200: {
            "description": "WebSocket statistics retrieved successfully",
            "content": {
                "application/json": {
                    "example": {
                        "total_connections": 25,
                        "connected_users": 20,
                        "users": ["user1", "user2", "user3"]
                    }
                }
            }
        },
        403: {"description": "Admin access required"}
    }
)
async def get_websocket_stats(
    current_user: UserResponse = Depends(require_admin)
):
    """Get WebSocket connection statistics (Admin only)."""
    try:
        stats = websocket_service.get_connection_stats()
        return stats
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve WebSocket statistics: {str(e)}"
        )


@router.post(
    "/test/send",
    response_model=SuccessResponse,
    summary="Send Test Notification",
    description="""
    Send a test notification to the authenticated user (Development/Testing only).
    
    **Purpose:**
    - Test notification delivery mechanisms
    - Verify email and WebSocket functionality
    - Debug notification preferences
    
    **Note:** This endpoint should be disabled in production environments.
    """,
    responses={
        200: {
            "description": "Test notification sent successfully",
            "content": {
                "application/json": {
                    "example": {
                        "success": True,
                        "message": "Test notification sent successfully",
                        "data": {
                            "notification_id": "notif123",
                            "sent_via": ["email", "websocket"]
                        }
                    }
                }
            }
        }
    }
)
async def send_test_notification(
    current_user: UserResponse = Depends(get_current_user),
    db_session: Session = Depends(get_db)
):
    """Send a test notification to the authenticated user."""
    try:
        notification_service = get_notification_service(db_session)
        # Create test notification
        notification = notification_service.create_notification(
            user_id=current_user.id,
            notification_type='test',
            title='Test Notification',
            message='This is a test notification to verify your notification settings are working correctly.',
            priority='normal'
        )
        
        # Send real-time notification if user is connected
        if connection_manager.is_user_connected(current_user.id):
            await websocket_service.notify_user(
                user_id=current_user.id,
                notification_type='test',
                data={
                    'message': 'Test notification sent successfully',
                    'timestamp': datetime.utcnow().isoformat()
                }
            )
        
        sent_via = ['database']
        if notification.is_sent_email:
            sent_via.append('email')
        if connection_manager.is_user_connected(current_user.id):
            sent_via.append('websocket')
        
        return create_success_response(
            message="Test notification sent successfully",
            data={
                "notification_id": notification.id,
                "sent_via": sent_via
            }
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to send test notification: {str(e)}"
        )

@router.post(
    "/weekly-digest/send",
    response_model=SuccessResponse,
    summary="Send Weekly Digest",
    description="""
    Manually trigger a weekly digest notification for the authenticated user.
    
    **Purpose:**
    - Test weekly digest functionality
    - Allow users to request their weekly summary on demand
    - Debug digest generation and delivery
    
    **Features:**
    - Generates digest based on last 7 days of activity
    - Only sends if user has activity (new complaints, updates, or resolutions)
    - Respects user's weekly digest preference setting
    """,
    responses={
        200: {
            "description": "Weekly digest sent successfully or skipped due to no activity",
            "content": {
                "application/json": {
                    "example": {
                        "success": True,
                        "message": "Weekly digest sent successfully",
                        "data": {
                            "digest_sent": True,
                            "total_complaints": 5,
                            "new_complaints": 2,
                            "updated_complaints": 1,
                            "resolved_complaints": 1
                        }
                    }
                }
            }
        }
    }
)
async def send_weekly_digest(
    current_user: UserResponse = Depends(get_current_user),
    db_session: Session = Depends(get_db)
):
    """Send weekly digest notification to the authenticated user."""
    try:
        notification_service = get_notification_service(db_session)
        
        # Generate digest data
        digest_data = notification_service.generate_weekly_digest(current_user.id)
        
        if digest_data:
            # Send the digest
            success = notification_service.send_weekly_digest(current_user.id)
            
            return create_success_response(
                message="Weekly digest sent successfully",
                data={
                    "digest_sent": success,
                    **digest_data
                }
            )
        else:
            return create_success_response(
                message="No weekly digest sent - no recent activity or digest disabled",
                data={
                    "digest_sent": False,
                    "reason": "No recent activity or weekly digest disabled in preferences"
                }
            )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to send weekly digest: {str(e)}"
        )


@router.post(
    "/admin/weekly-digest/send-all",
    response_model=SuccessResponse,
    summary="Send Weekly Digest to All Users",
    description="""
    Send weekly digest notifications to all eligible users (Admin only).
    
    **Purpose:**
    - Manually trigger weekly digest for all users
    - Test system-wide digest functionality
    - Run digest outside of scheduled time
    
    **Eligibility:**
    - Users must have weekly digest enabled in preferences
    - Users must have recent activity (last 7 days)
    """,
    responses={
        200: {
            "description": "Weekly digest batch sent successfully",
            "content": {
                "application/json": {
                    "example": {
                        "success": True,
                        "message": "Weekly digest sent to 45 users, 12 skipped",
                        "data": {
                            "total_users": 57,
                            "sent_count": 45,
                            "skipped_count": 12
                        }
                    }
                }
            }
        },
        403: {"description": "Admin access required"}
    }
)
async def send_weekly_digest_to_all(
    current_user: UserResponse = Depends(require_admin),
    db_session: Session = Depends(get_db)
):
    """Send weekly digest notifications to all eligible users (Admin only)."""
    try:
        notification_service = get_notification_service(db_session)
        result = notification_service.send_weekly_digests_to_all_users()
        
        return create_success_response(
            message=f"Weekly digest sent to {result['sent_count']} users, {result['skipped_count']} skipped",
            data=result
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to send weekly digests: {str(e)}"
        )