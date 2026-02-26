import React, { createContext, useContext, useEffect, useState, useCallback, useRef } from 'react';
import { toast } from 'sonner';
import { Bell, Zap, CreditCard, Calendar, AlertTriangle, CheckCircle, Info, X } from 'lucide-react';

// Notification Context
const NotificationContext = createContext(null);

// Notification Types and their icons/colors
const NOTIFICATION_CONFIG = {
  session_started: { icon: Zap, color: 'text-green-400', bgColor: 'bg-green-500/10' },
  session_charging: { icon: Zap, color: 'text-blue-400', bgColor: 'bg-blue-500/10' },
  session_completed: { icon: CheckCircle, color: 'text-green-400', bgColor: 'bg-green-500/10' },
  session_error: { icon: AlertTriangle, color: 'text-red-400', bgColor: 'bg-red-500/10' },
  charger_available: { icon: Zap, color: 'text-green-400', bgColor: 'bg-green-500/10' },
  charger_offline: { icon: AlertTriangle, color: 'text-yellow-400', bgColor: 'bg-yellow-500/10' },
  charger_faulted: { icon: AlertTriangle, color: 'text-red-400', bgColor: 'bg-red-500/10' },
  payment_success: { icon: CreditCard, color: 'text-green-400', bgColor: 'bg-green-500/10' },
  payment_failed: { icon: CreditCard, color: 'text-red-400', bgColor: 'bg-red-500/10' },
  payment_required: { icon: CreditCard, color: 'text-yellow-400', bgColor: 'bg-yellow-500/10' },
  reservation_confirmed: { icon: Calendar, color: 'text-blue-400', bgColor: 'bg-blue-500/10' },
  reservation_reminder: { icon: Calendar, color: 'text-yellow-400', bgColor: 'bg-yellow-500/10' },
  reservation_starting: { icon: Calendar, color: 'text-green-400', bgColor: 'bg-green-500/10' },
  reservation_cancelled: { icon: Calendar, color: 'text-red-400', bgColor: 'bg-red-500/10' },
  system_alert: { icon: Info, color: 'text-blue-400', bgColor: 'bg-blue-500/10' },
  price_change: { icon: Info, color: 'text-violet-400', bgColor: 'bg-violet-500/10' },
  promotion: { icon: Info, color: 'text-green-400', bgColor: 'bg-green-500/10' },
};

// Custom hook for WebSocket notifications
export const useNotifications = () => {
  const context = useContext(NotificationContext);
  if (!context) {
    throw new Error('useNotifications must be used within NotificationProvider');
  }
  return context;
};

// Notification Provider Component
export const NotificationProvider = ({ children, userId, userRole = 'driver' }) => {
  const [notifications, setNotifications] = useState([]);
  const [isConnected, setIsConnected] = useState(false);
  const [unreadCount, setUnreadCount] = useState(0);
  const wsRef = useRef(null);
  const reconnectTimeoutRef = useRef(null);

  const addNotification = useCallback((notification) => {
    const id = notification.id || Date.now().toString();
    const newNotification = {
      ...notification,
      id,
      read: false,
      receivedAt: new Date().toISOString()
    };
    
    setNotifications(prev => [newNotification, ...prev].slice(0, 50)); // Keep last 50
    setUnreadCount(prev => prev + 1);
    
    // Show toast notification
    const config = NOTIFICATION_CONFIG[notification.type] || NOTIFICATION_CONFIG.system_alert;
    const Icon = config.icon;
    
    toast.custom((t) => (
      <div className={`flex items-start gap-3 p-4 rounded-lg ${config.bgColor} border border-slate-700 max-w-md`}>
        <Icon className={`w-5 h-5 ${config.color} flex-shrink-0 mt-0.5`} />
        <div className="flex-1 min-w-0">
          <p className="font-medium text-white text-sm">{notification.title}</p>
          <p className="text-slate-400 text-xs mt-0.5">{notification.message}</p>
        </div>
        <button onClick={() => toast.dismiss(t)} className="text-slate-400 hover:text-white">
          <X className="w-4 h-4" />
        </button>
      </div>
    ), { duration: 5000 });
  }, []);

  const connect = useCallback(() => {
    if (!userId) return;
    
    const wsUrl = `${process.env.REACT_APP_BACKEND_URL?.replace('https://', 'wss://').replace('http://', 'ws://')}/api/notifications/ws/${userId}?role=${userRole}`;
    
    try {
      wsRef.current = new WebSocket(wsUrl);
      
      wsRef.current.onopen = () => {
        console.log('WebSocket connected');
        setIsConnected(true);
      };
      
      wsRef.current.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);
          
          if (data.type === 'connection_established') {
            console.log('Notification connection established');
          } else if (data.type === 'pong') {
            // Heartbeat response
          } else {
            addNotification(data);
          }
        } catch (e) {
          console.error('Failed to parse notification:', e);
        }
      };
      
      wsRef.current.onclose = () => {
        console.log('WebSocket disconnected');
        setIsConnected(false);
        
        // Attempt reconnection after 5 seconds
        reconnectTimeoutRef.current = setTimeout(() => {
          connect();
        }, 5000);
      };
      
      wsRef.current.onerror = (error) => {
        console.error('WebSocket error:', error);
      };
    } catch (e) {
      console.error('Failed to connect WebSocket:', e);
    }
  }, [userId, userRole, addNotification]);

  const disconnect = useCallback(() => {
    if (reconnectTimeoutRef.current) {
      clearTimeout(reconnectTimeoutRef.current);
    }
    if (wsRef.current) {
      wsRef.current.close();
    }
  }, []);

  const subscribeToStation = useCallback((stationId) => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify({
        action: 'subscribe_station',
        station_id: stationId
      }));
    }
  }, []);

  const markAsRead = useCallback((notificationId) => {
    setNotifications(prev => 
      prev.map(n => n.id === notificationId ? { ...n, read: true } : n)
    );
    setUnreadCount(prev => Math.max(0, prev - 1));
  }, []);

  const markAllAsRead = useCallback(() => {
    setNotifications(prev => prev.map(n => ({ ...n, read: true })));
    setUnreadCount(0);
  }, []);

  const clearNotifications = useCallback(() => {
    setNotifications([]);
    setUnreadCount(0);
  }, []);

  useEffect(() => {
    connect();
    return () => disconnect();
  }, [connect, disconnect]);

  // Heartbeat to keep connection alive
  useEffect(() => {
    const interval = setInterval(() => {
      if (wsRef.current?.readyState === WebSocket.OPEN) {
        wsRef.current.send(JSON.stringify({ action: 'ping' }));
      }
    }, 30000);
    
    return () => clearInterval(interval);
  }, []);

  const value = {
    notifications,
    isConnected,
    unreadCount,
    addNotification,
    subscribeToStation,
    markAsRead,
    markAllAsRead,
    clearNotifications
  };

  return (
    <NotificationContext.Provider value={value}>
      {children}
    </NotificationContext.Provider>
  );
};

// Notification Bell Component
export const NotificationBell = ({ onClick }) => {
  const { unreadCount, isConnected } = useNotifications();
  
  return (
    <button 
      onClick={onClick}
      className="relative p-2 rounded-lg hover:bg-slate-700/50 transition-colors"
      data-testid="notification-bell"
    >
      <Bell className={`w-5 h-5 ${isConnected ? 'text-slate-300' : 'text-slate-500'}`} />
      {unreadCount > 0 && (
        <span className="absolute -top-1 -right-1 w-5 h-5 bg-red-500 text-white text-xs rounded-full flex items-center justify-center">
          {unreadCount > 9 ? '9+' : unreadCount}
        </span>
      )}
      {!isConnected && (
        <span className="absolute bottom-0 right-0 w-2 h-2 bg-yellow-500 rounded-full" />
      )}
    </button>
  );
};

// Notification Panel Component
export const NotificationPanel = ({ isOpen, onClose }) => {
  const { notifications, markAsRead, markAllAsRead, clearNotifications, isConnected } = useNotifications();
  
  if (!isOpen) return null;
  
  return (
    <div className="absolute right-0 top-full mt-2 w-96 max-h-[500px] bg-slate-800 border border-slate-700 rounded-xl shadow-xl z-50 overflow-hidden" data-testid="notification-panel">
      {/* Header */}
      <div className="flex items-center justify-between p-4 border-b border-slate-700">
        <div className="flex items-center gap-2">
          <h3 className="font-medium text-white">Notifications</h3>
          <span className={`w-2 h-2 rounded-full ${isConnected ? 'bg-green-500' : 'bg-yellow-500'}`} />
        </div>
        <div className="flex items-center gap-2">
          <button 
            onClick={markAllAsRead}
            className="text-xs text-slate-400 hover:text-white"
          >
            Mark all read
          </button>
          <button 
            onClick={clearNotifications}
            className="text-xs text-slate-400 hover:text-white"
          >
            Clear
          </button>
        </div>
      </div>
      
      {/* Notifications List */}
      <div className="max-h-[400px] overflow-y-auto">
        {notifications.length === 0 ? (
          <div className="p-8 text-center">
            <Bell className="w-12 h-12 text-slate-600 mx-auto mb-3" />
            <p className="text-slate-400">No notifications yet</p>
          </div>
        ) : (
          notifications.map((notification) => {
            const config = NOTIFICATION_CONFIG[notification.type] || NOTIFICATION_CONFIG.system_alert;
            const Icon = config.icon;
            
            return (
              <div 
                key={notification.id}
                onClick={() => markAsRead(notification.id)}
                className={`p-4 border-b border-slate-700/50 hover:bg-slate-700/30 cursor-pointer transition-colors ${
                  !notification.read ? 'bg-slate-700/20' : ''
                }`}
              >
                <div className="flex items-start gap-3">
                  <div className={`p-2 rounded-lg ${config.bgColor}`}>
                    <Icon className={`w-4 h-4 ${config.color}`} />
                  </div>
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2">
                      <p className="font-medium text-white text-sm">{notification.title}</p>
                      {!notification.read && (
                        <span className="w-2 h-2 bg-blue-500 rounded-full" />
                      )}
                    </div>
                    <p className="text-slate-400 text-xs mt-0.5">{notification.message}</p>
                    <p className="text-slate-500 text-xs mt-1">
                      {new Date(notification.timestamp || notification.receivedAt).toLocaleTimeString()}
                    </p>
                  </div>
                </div>
              </div>
            );
          })
        )}
      </div>
    </div>
  );
};

export default NotificationProvider;
