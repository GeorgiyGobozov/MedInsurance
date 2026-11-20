/** In-app notifications API. */

import { api } from "@/api/client";
import type { Notification } from "@/types";

export async function fetchNotifications(
  signal?: AbortSignal,
  unreadOnly = false,
): Promise<Notification[]> {
  const { data } = await api.get<Notification[]>("/notifications", {
    params: { limit: 20, unread_only: unreadOnly },
    signal,
  });
  return data;
}

export async function fetchUnreadCount(signal?: AbortSignal): Promise<number> {
  const { data } = await api.get<{ unread: number }>("/notifications/summary", { signal });
  return data.unread;
}

export async function markNotificationRead(id: number): Promise<Notification> {
  const { data } = await api.post<Notification>(`/notifications/${id}/read`);
  return data;
}

export async function markAllNotificationsRead(): Promise<void> {
  await api.post("/notifications/read-all");
}
