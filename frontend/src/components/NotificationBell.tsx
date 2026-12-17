import { useCallback, useEffect, useRef, useState } from 'react';
import { Bell, CheckCheck, Ticket } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import { toast } from 'sonner';
import { formatDistanceToNow } from 'date-fns';
import { useAuth } from '@/contexts/AuthContext';
import { notificationService } from '@/services/notificationService';
import { Notification } from '@/types';

interface NotificationSocketMessage {
  type: string;
  notification?: Notification;
  unread_count?: number;
  count?: number;
}

const apiBase = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';
const wsBase = apiBase
  .replace(/\/$/, '')
  .replace(/^https/, 'wss')
  .replace(/^http/, 'ws');
const websocketUrl = `${wsBase}/api/notifications/ws`;

export function NotificationBell() {
  const { user, token } = useAuth();
  const navigate = useNavigate();
  const [notifications, setNotifications] = useState<Notification[]>([]);
  const [unreadCount, setUnreadCount] = useState(0);
  const [open, setOpen] = useState(false);
  const [loading, setLoading] = useState(true);
  const [connected, setConnected] = useState(false);
  const wrapperRef = useRef<HTMLDivElement>(null);
  const websocketRef = useRef<WebSocket | null>(null);
  const reconnectRef = useRef<number | null>(null);
  const seenRef = useRef<Set<string>>(new Set());
  const openRef = useRef(false);
  const mountedRef = useRef(true);

  useEffect(() => {
    openRef.current = open;
  }, [open]);

  const applyNotification = useCallback((notification: Notification) => {
    if (seenRef.current.has(notification.id)) return;
    seenRef.current.add(notification.id);
    setNotifications((previous) => [notification, ...previous].slice(0, 50));
    if (!notification.is_read) {
      setUnreadCount((previous) => previous + 1);
    }
    if (!openRef.current) {
      toast.success(notification.title, {
        description: notification.content ?? undefined,
        duration: 5000,
      });
    }
  }, []);

  const fetchNotifications = useCallback(async (silent = false) => {
    try {
      const [listResponse, countResponse] = await Promise.all([
        notificationService.list({ limit: 50 }),
        notificationService.unreadCount(),
      ]);
      const items = listResponse.data as Notification[];
      setNotifications(items);
      setUnreadCount(countResponse.data.count);
      items.forEach((notification) => seenRef.current.add(notification.id));
      if (!silent) setLoading(false);
    } catch {
      if (!silent) setLoading(false);
    }
  }, []);

  const connect = useCallback(() => {
    if (!token) return;
    if (
      websocketRef.current &&
      (websocketRef.current.readyState === WebSocket.OPEN ||
        websocketRef.current.readyState === WebSocket.CONNECTING)
    ) {
      return;
    }
    const websocket = new WebSocket(`${websocketUrl}?token=${encodeURIComponent(token)}`);
    websocketRef.current = websocket;

    websocket.onopen = () => {
      setConnected(true);
      websocket.send(JSON.stringify({ type: 'ping' }));
    };

    websocket.onmessage = (event) => {
      let message: NotificationSocketMessage;
      try {
        message = JSON.parse(event.data as string) as NotificationSocketMessage;
      } catch {
        return;
      }
      if (message.type === 'notification' && message.notification) {
        applyNotification(message.notification);
      } else if (message.type === 'connected') {
        setConnected(true);
        setUnreadCount(message.unread_count ?? 0);
      } else if (message.type === 'pong') {
        setConnected(true);
      } else if (message.type === 'error') {
        setConnected(false);
      }
    };

    websocket.onclose = () => {
      setConnected(false);
      websocketRef.current = null;
      if (!mountedRef.current) return;
      if (reconnectRef.current) window.clearTimeout(reconnectRef.current);
      reconnectRef.current = window.setTimeout(() => connect(), 5000);
    };

    websocket.onerror = () => websocket.close();
  }, [token, applyNotification]);

  useEffect(() => {
    mountedRef.current = true;
    fetchNotifications();
    connect();

    const poll = window.setInterval(() => {
      if (document.visibilityState === 'visible') fetchNotifications(true);
    }, 30000);
    const ping = window.setInterval(() => {
      if (websocketRef.current?.readyState === WebSocket.OPEN) {
        websocketRef.current.send(JSON.stringify({ type: 'ping' }));
      }
    }, 20000);

    return () => {
      mountedRef.current = false;
      window.clearInterval(poll);
      window.clearInterval(ping);
      if (reconnectRef.current) window.clearTimeout(reconnectRef.current);
      websocketRef.current?.close();
      websocketRef.current = null;
    };
  }, [fetchNotifications, connect]);

  useEffect(() => {
    if (!open) return;
    const handleMouseDown = (event: MouseEvent) => {
      if (wrapperRef.current && !wrapperRef.current.contains(event.target as Node)) {
        setOpen(false);
      }
    };
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') setOpen(false);
    };
    document.addEventListener('mousedown', handleMouseDown);
    document.addEventListener('keydown', handleKeyDown);
    return () => {
      document.removeEventListener('mousedown', handleMouseDown);
      document.removeEventListener('keydown', handleKeyDown);
    };
  }, [open]);

  const markOneRead = async (notification: Notification) => {
    if (notification.is_read) return;
    try {
      await notificationService.markOneRead(notification.id);
      setNotifications((previous) =>
        previous.map((item) =>
          item.id === notification.id
            ? { ...item, is_read: true, read_at: new Date().toISOString() }
            : item,
        ),
      );
      setUnreadCount((previous) => Math.max(0, previous - 1));
    } catch (error) {
      void error;
    }
  };

  const markAllRead = async () => {
    try {
      await notificationService.markAllRead();
      setNotifications((previous) =>
        previous.map((notification) =>
          notification.is_read
            ? notification
            : { ...notification, is_read: true, read_at: new Date().toISOString() },
        ),
      );
      setUnreadCount(0);
    } catch (error) {
      void error;
    }
  };

  const openNotification = (notification: Notification) => {
    void markOneRead(notification);
    setOpen(false);
    if (!notification.ticket_id) return;
    const role = user?.role?.name;
    const base =
      role === 'Customer' ? '/customer/tickets' : role === 'Agent' ? '/agent/tickets' : '/manager/tickets';
    navigate(`${base}/${notification.ticket_id}`);
  };

  return (
    <div className="relative" ref={wrapperRef}>
      <button
        type="button"
        onClick={() => setOpen((previous) => !previous)}
        className="relative p-2 rounded-full hover:bg-gray-100 transition"
        aria-label={`Notifications (${unreadCount} unread)`}
        aria-expanded={open}
      >
        <Bell className="w-5 h-5 text-gray-600" />
        {unreadCount > 0 && (
          <span className="absolute -top-1 -right-1 min-w-5 h-5 px-1 rounded-full bg-red-500 text-white text-[10px] font-bold flex items-center justify-center">
            {unreadCount > 9 ? '9+' : unreadCount}
          </span>
        )}
        {!connected && (
          <span
            className="absolute bottom-0 right-0 h-2 w-2 rounded-full bg-gray-300"
            title="Reconnecting notifications"
          />
        )}
      </button>

      {open && (
        <>
          <div className="fixed inset-0 z-40" onClick={() => setOpen(false)} />
          <div className="absolute right-0 mt-2 w-[22rem] max-w-[calc(100vw-2rem)] bg-white rounded-xl shadow-xl border border-gray-200 z-50 overflow-hidden">
            <div className="flex items-center justify-between gap-2 px-4 py-3 border-b border-gray-200">
              <div className="flex items-center gap-2 min-w-0">
                <Bell className="w-4 h-4 text-gray-500 shrink-0" />
                <span className="font-semibold text-gray-900">Notifications</span>
                {unreadCount > 0 && (
                  <span className="text-xs bg-primary/10 text-primary px-2 py-0.5 rounded-full font-semibold">
                    {unreadCount} unread
                  </span>
                )}
              </div>
              <button
                type="button"
                onClick={() => void markAllRead()}
                className="text-xs text-primary hover:underline flex items-center gap-1 shrink-0"
              >
                <CheckCheck className="w-3.5 h-3.5" />
                Mark all read
              </button>
            </div>
            <div className="max-h-[28rem] overflow-y-auto">
              {loading ? (
                <div className="p-4 text-sm text-gray-500">Loading notifications...</div>
              ) : notifications.length === 0 ? (
                <div className="p-6 text-center text-sm text-gray-500">No notifications yet</div>
              ) : (
                notifications.map((notification) => (
                  <button
                    key={notification.id}
                    type="button"
                    onClick={() => openNotification(notification)}
                    className={`w-full text-left px-4 py-3 hover:bg-gray-50 border-b border-gray-100 last:border-0 transition ${
                      notification.is_read ? '' : 'bg-primary/[0.03]'
                    }`}
                  >
                    <div className="flex items-start gap-3">
                      <div
                        className={`mt-1.5 h-2 w-2 rounded-full shrink-0 ${
                          notification.is_read ? 'bg-gray-300' : 'bg-primary'
                        }`}
                      />
                      <div className="min-w-0 flex-1">
                        <div className="flex items-center justify-between gap-2">
                          <p
                            className={`text-sm break-words ${
                              notification.is_read
                                ? 'font-medium text-gray-700'
                                : 'font-semibold text-gray-900'
                            }`}
                          >
                            {notification.title}
                          </p>
                          {notification.ticket_id && <Ticket className="w-4 h-4 text-gray-400 shrink-0" />}
                        </div>
                        {notification.content && (
                          <p className="mt-1 text-sm text-gray-600 line-clamp-2 break-words">
                            {notification.content}
                          </p>
                        )}
                        <p className="mt-1 text-xs text-gray-400">
                          {notification.created_at
                            ? formatDistanceToNow(new Date(notification.created_at), { addSuffix: true })
                            : ''}
                        </p>
                      </div>
                    </div>
                  </button>
                ))
              )}
            </div>
          </div>
        </>
      )}
    </div>
  );
}