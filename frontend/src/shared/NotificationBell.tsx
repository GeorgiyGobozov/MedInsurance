/** Header bell with unread counter and a compact notification dropdown. */

import { useCallback, useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";

import { getApiErrorMessage } from "@/api/client";
import {
  fetchNotifications,
  fetchUnreadCount,
  markAllNotificationsRead,
  markNotificationRead,
} from "@/api/notifications";
import { formatDateTime } from "@/auth/roles";
import { Icon } from "@/shared/Icon";
import type { Notification } from "@/types";

export function NotificationBell(): JSX.Element {
  const [open, setOpen] = useState<boolean>(false);
  const [items, setItems] = useState<Notification[]>([]);
  const [unread, setUnread] = useState<number>(0);
  const [loading, setLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const containerRef = useRef<HTMLDivElement>(null);

  const loadUnread = useCallback(async (): Promise<void> => {
    try {
      setUnread(await fetchUnreadCount());
    } catch {
      // The bell must stay silent when the API is temporarily unavailable.
    }
  }, []);

  const loadItems = useCallback(async (): Promise<void> => {
    setLoading(true);
    setError(null);
    try {
      setItems(await fetchNotifications());
    } catch (caught) {
      setError(getApiErrorMessage(caught, "Не удалось загрузить уведомления"));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadUnread();
    const timer = window.setInterval(() => {
      void loadUnread();
    }, 30_000);
    return () => window.clearInterval(timer);
  }, [loadUnread]);

  useEffect(() => {
    if (!open) {
      return;
    }
    void loadItems();
    const handleClick = (event: MouseEvent): void => {
      if (containerRef.current && !containerRef.current.contains(event.target as Node)) {
        setOpen(false);
      }
    };
    document.addEventListener("mousedown", handleClick);
    return () => document.removeEventListener("mousedown", handleClick);
  }, [open, loadItems]);

  const handleRead = async (notification: Notification): Promise<void> => {
    if (notification.is_read) {
      return;
    }
    try {
      await markNotificationRead(notification.id);
      setItems((current) =>
        current.map((item) => (item.id === notification.id ? { ...item, is_read: true } : item)),
      );
      setUnread((current) => Math.max(0, current - 1));
    } catch {
      // Keep the item unread; the next poll will reconcile the counter.
    }
  };

  const handleReadAll = async (): Promise<void> => {
    try {
      await markAllNotificationsRead();
      setItems((current) => current.map((item) => ({ ...item, is_read: true })));
      setUnread(0);
    } catch (caught) {
      setError(getApiErrorMessage(caught, "Не удалось обновить уведомления"));
    }
  };

  return (
    <div className="notification" ref={containerRef}>
      <button
        type="button"
        className="icon-button"
        aria-label={`Уведомления${unread ? `, непрочитанных: ${unread}` : ""}`}
        aria-expanded={open}
        onClick={() => setOpen((current) => !current)}
      >
        <Icon name="bell" size={19} />
        {unread > 0 ? <span className="notification-dot">{unread > 9 ? "9+" : unread}</span> : null}
      </button>

      {open ? (
        <div className="notification-panel">
          <div className="notification-head">
            <strong>Уведомления</strong>
            {unread > 0 ? (
              <button type="button" className="link-button" onClick={() => void handleReadAll()}>
                Прочитать все
              </button>
            ) : null}
          </div>

          {error ? <div className="alert alert--error">{error}</div> : null}
          {loading ? <div className="notification-empty">Загружаем…</div> : null}

          {!loading && items.length === 0 ? (
            <div className="notification-empty">Новых уведомлений нет</div>
          ) : null}

          <ul className="notification-list">
            {items.map((notification) => (
              <li
                key={notification.id}
                className={notification.is_read ? "notification-item" : "notification-item notification-item--unread"}
              >
                <button type="button" onClick={() => void handleRead(notification)}>
                  <span className="notification-title">{notification.title}</span>
                  <span className="notification-message">{notification.message}</span>
                  <span className="notification-time">{formatDateTime(notification.created_at)}</span>
                  {notification.claim_id ? (
                    <Link
                      className="notification-link"
                      to={`/claims/${notification.claim_id}`}
                      onClick={() => setOpen(false)}
                    >
                      Открыть заявку
                    </Link>
                  ) : null}
                </button>
              </li>
            ))}
          </ul>
        </div>
      ) : null}
    </div>
  );
}
