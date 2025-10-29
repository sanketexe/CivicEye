"""
WebSocket service for real-time notifications and updates.
"""

import json
import asyncio
from datetime import datetime
from typing import Dict, List, Optional, Set
from fastapi import WebSocket, WebSocketDisconnect
from models import WebSocketMessage


class ConnectionManager:
    """Manages WebSocket connections for real-time notifications."""
    
    def __init__(self):
        # Store active connections by user ID
        self.active_connections: Dict[str, Set[WebSocket]] = {}
        # Store user ID for each connection
        self.connection_users: Dict[WebSocket, str] = {}
    
    async def connect(self, websocket: WebSocket, user_id: str):
        """
        Accept a new WebSocket connection and associate it with a user.
        
        Args:
            websocket: WebSocket connection
            user_id: ID of the authenticated user
        """
        await websocket.accept()
        
        # Add connection to user's connection set
        if user_id not in self.active_connections:
            self.active_connections[user_id] = set()
        self.active_connections[user_id].add(websocket)
        
        # Store user ID for this connection
        self.connection_users[websocket] = user_id
        
        print(f"WebSocket connected for user {user_id}. Total connections: {self.get_connection_count()}")
    
    def disconnect(self, websocket: WebSocket):
        """
        Remove a WebSocket connection.
        
        Args:
            websocket: WebSocket connection to remove
        """
        user_id = self.connection_users.get(websocket)
        if user_id:
            # Remove from user's connections
            if user_id in self.active_connections:
                self.active_connections[user_id].discard(websocket)
                # Remove user entry if no more connections
                if not self.active_connections[user_id]:
                    del self.active_connections[user_id]
            
            # Remove from connection-user mapping
            del self.connection_users[websocket]
            
            print(f"WebSocket disconnected for user {user_id}. Total connections: {self.get_connection_count()}")
    
    async def send_personal_message(self, message: str, user_id: str):
        """
        Send a message to all connections for a specific user.
        
        Args:
            message: JSON message to send
            user_id: ID of the user to send message to
        """
        if user_id in self.active_connections:
            # Send to all connections for this user
            connections_to_remove = []
            for websocket in self.active_connections[user_id].copy():
                try:
                    await websocket.send_text(message)
                except Exception as e:
                    print(f"Error sending message to user {user_id}: {e}")
                    connections_to_remove.append(websocket)
            
            # Remove failed connections
            for websocket in connections_to_remove:
                self.disconnect(websocket)
    
    async def send_personal_json(self, data: dict, user_id: str):
        """
        Send JSON data to all connections for a specific user.
        
        Args:
            data: Dictionary to send as JSON
            user_id: ID of the user to send data to
        """
        message = json.dumps(data, default=str)
        await self.send_personal_message(message, user_id)
    
    async def broadcast_message(self, message: str):
        """
        Broadcast a message to all connected users.
        
        Args:
            message: JSON message to broadcast
        """
        connections_to_remove = []
        for websocket in self.connection_users.keys():
            try:
                await websocket.send_text(message)
            except Exception as e:
                print(f"Error broadcasting message: {e}")
                connections_to_remove.append(websocket)
        
        # Remove failed connections
        for websocket in connections_to_remove:
            self.disconnect(websocket)
    
    async def broadcast_json(self, data: dict):
        """
        Broadcast JSON data to all connected users.
        
        Args:
            data: Dictionary to broadcast as JSON
        """
        message = json.dumps(data, default=str)
        await self.broadcast_message(message)
    
    def get_connection_count(self) -> int:
        """Get total number of active connections."""
        return len(self.connection_users)
    
    def get_user_connection_count(self, user_id: str) -> int:
        """Get number of connections for a specific user."""
        return len(self.active_connections.get(user_id, set()))
    
    def get_connected_users(self) -> List[str]:
        """Get list of all connected user IDs."""
        return list(self.active_connections.keys())
    
    def is_user_connected(self, user_id: str) -> bool:
        """Check if a user has any active connections."""
        return user_id in self.active_connections and len(self.active_connections[user_id]) > 0


class WebSocketNotificationService:
    """Service for sending real-time notifications via WebSocket."""
    
    def __init__(self, connection_manager: ConnectionManager):
        self.connection_manager = connection_manager
    
    async def notify_user(
        self, 
        user_id: str, 
        notification_type: str, 
        data: dict,
        complaint_id: Optional[str] = None
    ):
        """
        Send a real-time notification to a specific user.
        
        Args:
            user_id: ID of the user to notify
            notification_type: Type of notification
            data: Notification data
            complaint_id: Related complaint ID (optional)
        """
        message = WebSocketMessage(
            type=notification_type,
            data=data,
            user_id=user_id,
            complaint_id=complaint_id
        )
        
        await self.connection_manager.send_personal_json(message.dict(), user_id)
    
    async def notify_status_change(
        self, 
        user_id: str, 
        complaint_id: str, 
        old_status: str, 
        new_status: str,
        complaint_title: str
    ):
        """
        Send real-time notification for complaint status change.
        
        Args:
            user_id: ID of the user to notify
            complaint_id: ID of the complaint
            old_status: Previous status
            new_status: New status
            complaint_title: Title of the complaint
        """
        data = {
            'complaint_id': complaint_id,
            'complaint_title': complaint_title,
            'old_status': old_status,
            'new_status': new_status,
            'message': f'Your complaint "{complaint_title}" status changed from {old_status.replace("_", " ").title()} to {new_status.replace("_", " ").title()}',
            'timestamp': datetime.utcnow().isoformat()
        }
        
        await self.notify_user(user_id, 'status_update', data, complaint_id)
    
    async def notify_urgent_complaint(
        self, 
        user_id: str, 
        complaint_id: str, 
        complaint_title: str
    ):
        """
        Send real-time notification for urgent complaint.
        
        Args:
            user_id: ID of the user to notify
            complaint_id: ID of the complaint
            complaint_title: Title of the complaint
        """
        data = {
            'complaint_id': complaint_id,
            'complaint_title': complaint_title,
            'message': f'🚨 Your complaint "{complaint_title}" has been marked as urgent and will receive immediate attention.',
            'priority': 'urgent',
            'timestamp': datetime.utcnow().isoformat()
        }
        
        await self.notify_user(user_id, 'urgent_alert', data, complaint_id)
    
    async def notify_new_complaint(
        self, 
        admin_user_ids: List[str], 
        complaint_id: str, 
        complaint_title: str,
        priority: str = 'normal'
    ):
        """
        Send real-time notification to admins about new complaints.
        
        Args:
            admin_user_ids: List of admin user IDs to notify
            complaint_id: ID of the new complaint
            complaint_title: Title of the complaint
            priority: Priority level of the complaint
        """
        data = {
            'complaint_id': complaint_id,
            'complaint_title': complaint_title,
            'message': f'New complaint submitted: "{complaint_title}"',
            'priority': priority,
            'timestamp': datetime.utcnow().isoformat()
        }
        
        for admin_id in admin_user_ids:
            await self.notify_user(admin_id, 'new_complaint', data, complaint_id)
    
    async def send_system_message(self, message: str, message_type: str = 'system'):
        """
        Send a system-wide message to all connected users.
        
        Args:
            message: System message to send
            message_type: Type of system message
        """
        data = {
            'message': message,
            'timestamp': datetime.utcnow().isoformat()
        }
        
        message_obj = WebSocketMessage(
            type=message_type,
            data=data
        )
        
        await self.connection_manager.broadcast_json(message_obj.dict())
    
    async def send_heartbeat(self):
        """Send heartbeat to all connected clients."""
        data = {
            'timestamp': datetime.utcnow().isoformat(),
            'server_time': datetime.utcnow().isoformat()
        }
        
        message = WebSocketMessage(
            type='heartbeat',
            data=data
        )
        
        await self.connection_manager.broadcast_json(message.dict())
    
    def get_connection_stats(self) -> dict:
        """Get WebSocket connection statistics."""
        return {
            'total_connections': self.connection_manager.get_connection_count(),
            'connected_users': len(self.connection_manager.get_connected_users()),
            'users': self.connection_manager.get_connected_users()
        }


# Global connection manager instance
connection_manager = ConnectionManager()
websocket_service = WebSocketNotificationService(connection_manager)


async def handle_websocket_connection(websocket: WebSocket, user_id: str):
    """
    Handle a WebSocket connection for a user.
    
    Args:
        websocket: WebSocket connection
        user_id: Authenticated user ID
    """
    await connection_manager.connect(websocket, user_id)
    
    try:
        # Send welcome message
        welcome_data = {
            'message': 'Connected to CivicEye real-time notifications',
            'user_id': user_id,
            'timestamp': datetime.utcnow().isoformat()
        }
        await connection_manager.send_personal_json(welcome_data, user_id)
        
        # Keep connection alive and handle incoming messages
        while True:
            try:
                # Wait for messages from client (e.g., ping, preferences updates)
                data = await websocket.receive_text()
                message_data = json.loads(data)
                
                # Handle different message types
                if message_data.get('type') == 'ping':
                    # Respond to ping with pong
                    pong_data = {
                        'type': 'pong',
                        'timestamp': datetime.utcnow().isoformat()
                    }
                    await connection_manager.send_personal_json(pong_data, user_id)
                
                elif message_data.get('type') == 'mark_read':
                    # Handle marking notifications as read
                    # This would typically trigger a database update
                    pass
                
            except WebSocketDisconnect:
                break
            except json.JSONDecodeError:
                # Invalid JSON received
                error_data = {
                    'type': 'error',
                    'message': 'Invalid JSON format',
                    'timestamp': datetime.utcnow().isoformat()
                }
                await connection_manager.send_personal_json(error_data, user_id)
            except Exception as e:
                print(f"Error handling WebSocket message: {e}")
                break
    
    except WebSocketDisconnect:
        pass
    except Exception as e:
        print(f"WebSocket connection error: {e}")
    finally:
        connection_manager.disconnect(websocket)


# Background task to send periodic heartbeats
async def heartbeat_task():
    """Background task to send periodic heartbeats to all connected clients."""
    while True:
        try:
            await websocket_service.send_heartbeat()
            await asyncio.sleep(30)  # Send heartbeat every 30 seconds
        except Exception as e:
            print(f"Error sending heartbeat: {e}")
            await asyncio.sleep(30)