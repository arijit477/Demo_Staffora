import { apiGet, apiPatch, apiPost } from '@/services/apiClient';
import type {
  NotificationItem,
  NotificationListResponse,
  NotificationPreference,
} from '@/types/phase5';

export function listNotifications(params?: {
  page?: number;
  page_size?: number;
  unread_only?: boolean;
}): Promise<NotificationListResponse> {
  const qs = new URLSearchParams();
  if (params?.page) qs.set('page', String(params.page));
  if (params?.page_size) qs.set('page_size', String(params.page_size));
  if (params?.unread_only) qs.set('unread_only', 'true');
  const suffix = qs.toString() ? `?${qs.toString()}` : '';
  return apiGet(`/notifications${suffix}`);
}

export function getUnreadCount(): Promise<{ unread_count: number }> {
  return apiGet('/notifications/unread-count');
}

export function markNotificationRead(id: string): Promise<NotificationItem> {
  return apiPost(`/notifications/${id}/read`, {});
}

export function markAllNotificationsRead(): Promise<{ updated: number }> {
  return apiPost('/notifications/read-all', {});
}

export function getNotificationPreferences(): Promise<NotificationPreference> {
  return apiGet('/notifications/preferences');
}

export function updateNotificationPreferences(payload: {
  email_enabled?: boolean;
  sms_enabled?: boolean;
  in_app_enabled?: boolean;
  sms_opted_out?: boolean;
  category_preferences?: Record<string, boolean>;
}): Promise<NotificationPreference> {
  return apiPatch('/notifications/preferences', payload);
}
