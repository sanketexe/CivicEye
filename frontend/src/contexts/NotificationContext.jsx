import React, { createContext, useState, useEffect, useContext, useCallback } from 'react';
import { useAuth } from './AuthContext';

const NotificationContext = createContext();

const NotificationProvider = ({ children }) => {
  const { user, token } = useAuth();
  const [notifications, setNotifications] = useState([]);
  const [unreadCount, setUnreadCount] = useState(0);
  const [preferences, setPreferences] = useState({
    email_enabled: true,
    push_enabled: true,
    sms_enabled: false,
    status_updates: true,
    urgent_alerts: true,
    weekly_digest: true
  });
  const [loading, setLoading] = useState(false);
  const [websocket, setWebsocket] = useState(null);
  const [connectionStatus, setConnectionStatus] = useState('disconnected');

  const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

  // WebSocket connection management
  const connectWebSocket = useCallback(() => {
    if (!user || !token || websocket) return;

    const wsUrl = `ws://localhost:8000/api/v1/notifications/ws/${user.id}`;
    const ws = new WebSocket(wsUrl);

    ws.onopen = () => {
      console.log('WebSocket connected');
      setConnectionStatus('connected');
      setWebsocket(ws);
    };

    ws.onmessage = (event) => {
      try {
        const message = JSON.parse(event.data);
        handleWebSocketMessage(message);
      } catch (error) {
        console.error('Failed to parse WebSocket message:', error);
      }
    };

    ws.onclose = () => {
      console.log('WebSocket disconnected');
      setConnectionStatus('disconnected');
      setWebsocket(null);
      
      // Attempt to reconnect after 5 seconds
      setTimeout(() => {
        if (user && token) {
          connectWebSocket();
        }
      }, 5000);
    };

    ws.onerror = (error) => {
      console.error('WebSocket error:', error);
      setConnectionStatus('error');
    };

    return ws;
  }, [user, token, websocket]);

  const disconnectWebSocket = useCallback(() => {
    if (websocket) {
      websocket.close();
      setWebsocket(null);
      setConnectionStatus('disconnected');
    }
  }, [websocket]);

  const handleWebSocketMessage = (message) => {
    console.log('Received WebSocket message:', message);

    switch (message.type) {
      case 'status_update':
        // Add new notification to the list
        const statusNotification = {
          id: `ws_${Date.now()}`,
          type: 'status_update',
          title: 'Complaint Status Updated',
          message: message.data.message,
          is_read: false,
          priority: 'normal',
          created_at: message.timestamp,
          complaint_id: message.complaint_id
        };
        
        setNotifications(prev => [statusNotification, ...prev]);
        setUnreadCount(prev => prev + 1);
        
        // Show toast notification
        showToastNotification(statusNotification);
        break;

      case 'urgent_alert':
        const urgentNotification = {
          id: `ws_${Date.now()}`,
          type: 'urgent_alert',
          title: '🚨 Urgent Alert',
          message: message.data.message,
          is_read: false,
          priority: 'urgent',
          created_at: message.timestamp,
          complaint_id: message.complaint_id
        };
        
        setNotifications(prev => [urgentNotification, ...prev]);
        setUnreadCount(prev => prev + 1);
        
        // Show toast notification
        showToastNotification(urgentNotification);
        break;

      case 'heartbeat':
        // Handle heartbeat - just log for now
        console.log('Received heartbeat:', message.data.timestamp);
        break;

      case 'pong':
        // Handle pong response
        console.log('Received pong');
        break;

      default:
        console.log('Unknown message type:', message.type);
    }
  };

  const showToastNotification = (notification) => {
    // Create a custom event for toast notifications
    const event = new CustomEvent('showToast', {
      detail: {
        type: notification.priority === 'urgent' ? 'error' : 'info',
        message: notification.message,
        duration: notification.priority === 'urgent' ? 10000 : 5000
      }
    });
    window.dispatchEvent(event);
  };

  // API calls
  const apiCall = async (endpoint, options = {}) => {
    const url = `${API_BASE_URL}${endpoint}`;
    const config = {
      headers: {
        'Content-Type': 'application/json',
        ...(token && { Authorization: `Bearer ${token}` }),
        ...options.headers
      },
      ...options
    };

    const response = await fetch(url, config);
    
    if (!response.ok) {
      throw new Error(`API call failed: ${response.status} ${response.statusText}`);
    }

    return response.json();
  };

  const loadNotifications = useCallback(async (page = 1, unreadOnly = false) => {
    if (!user || !token) return;

    setLoading(true);
    try {
      const params = new URLSearchParams({
        page: page.toString(),
        per_page: '20',
        ...(unreadOnly && { unread_only: 'true' })
      });

      const data = await apiCall(`/api/v1/notifications?${params}`);
      
      if (page === 1) {
        setNotifications(data.notifications);
      } else {
        setNotifications(prev => [...prev, ...data.notifications]);
      }
      
      setUnreadCount(data.unread_count);
    } catch (error) {
      console.error('Failed to load notifications:', error);
    } finally {
      setLoading(false);
    }
  }, [user, token]);

  const markAsRead = async (notificationIds) => {
    if (!user || !token) return;

    try {
      await apiCall('/api/v1/notifications/mark-read', {
        method: 'POST',
        body: JSON.stringify({ notification_ids: notificationIds })
      });

      // Update local state
      setNotifications(prev => 
        prev.map(notification => 
          notificationIds.includes(notification.id)
            ? { ...notification, is_read: true, read_at: new Date().toISOString() }
            : notification
        )
      );

      setUnreadCount(prev => Math.max(0, prev - notificationIds.length));
    } catch (error) {
      console.error('Failed to mark notifications as read:', error);
      throw error;
    }
  };

  const loadPreferences = useCallback(async () => {
    if (!user || !token) return;

    try {
      const data = await apiCall('/api/v1/notifications/preferences');
      setPreferences(data);
    } catch (error) {
      console.error('Failed to load notification preferences:', error);
    }
  }, [user, token]);

  const updatePreferences = async (newPreferences) => {
    if (!user || !token) return;

    try {
      const data = await apiCall('/api/v1/notifications/preferences', {
        method: 'PUT',
        body: JSON.stringify(newPreferences)
      });
      
      setPreferences(data);
      return data;
    } catch (error) {
      console.error('Failed to update notification preferences:', error);
      throw error;
    }
  };

  const sendTestNotification = async () => {
    if (!user || !token) return;

    try {
      await apiCall('/api/v1/notifications/test/send', {
        method: 'POST'
      });
    } catch (error) {
      console.error('Failed to send test notification:', error);
      throw error;
    }
  };

  const sendWeeklyDigest = async () => {
    if (!user || !token) return;

    try {
      const data = await apiCall('/api/v1/notifications/weekly-digest/send', {
        method: 'POST'
      });
      return data;
    } catch (error) {
      console.error('Failed to send weekly digest:', error);
      throw error;
    }
  };

  // WebSocket ping to keep connection alive
  const sendPing = useCallback(() => {
    if (websocket && websocket.readyState === WebSocket.OPEN) {
      websocket.send(JSON.stringify({ type: 'ping' }));
    }
  }, [websocket]);

  // Effects
  useEffect(() => {
    if (user && token) {
      loadNotifications();
      loadPreferences();
      connectWebSocket();
    } else {
      disconnectWebSocket();
      setNotifications([]);
      setUnreadCount(0);
    }

    return () => {
      disconnectWebSocket();
    };
  }, [user, token, loadNotifications, loadPreferences, connectWebSocket, disconnectWebSocket]);

  // Send ping every 30 seconds to keep WebSocket alive
  useEffect(() => {
    const pingInterval = setInterval(sendPing, 30000);
    return () => clearInterval(pingInterval);
  }, [sendPing]);

  const value = {
    notifications,
    unreadCount,
    preferences,
    loading,
    connectionStatus,
    loadNotifications,
    markAsRead,
    updatePreferences,
    sendTestNotification,
    sendWeeklyDigest
  };

  return (
    <NotificationContext.Provider value={value}>
      {children}
    </NotificationContext.Provider>
  );
};

export { NotificationContext, NotificationProvider };