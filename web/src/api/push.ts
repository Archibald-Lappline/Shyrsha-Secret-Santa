import { api } from './client';

function urlBase64ToUint8Array(base64: string): Uint8Array {
  const padding = '='.repeat((4 - (base64.length % 4)) % 4);
  const raw = atob((base64 + padding).replace(/-/g, '+').replace(/_/g, '/'));
  return Uint8Array.from(raw, (c) => c.charCodeAt(0));
}

export function pushSupported(): boolean {
  return typeof window !== 'undefined' && 'Notification' in window;
}

export async function enablePush(): Promise<{ permission: NotificationPermission; serverPush: boolean }> {
  if (!pushSupported()) return { permission: 'denied', serverPush: false };
  const permission = await Notification.requestPermission();
  const serverPush = permission === 'granted' ? await syncPushSubscription() : false;
  return { permission, serverPush };
}

export async function syncPushSubscription(): Promise<boolean> {
  if (!pushSupported() || Notification.permission !== 'granted') return false;
  if (!('serviceWorker' in navigator) || !('PushManager' in window)) return false;
  try {
    const config = await api.pushConfig();
    if (!config.enabled || !config.vapidPublicKey) return false;
    const registration = await navigator.serviceWorker.register('/sw.js');
    await navigator.serviceWorker.ready;
    const subscription =
      (await registration.pushManager.getSubscription()) ??
      (await registration.pushManager.subscribe({
        userVisibleOnly: true,
        applicationServerKey: urlBase64ToUint8Array(config.vapidPublicKey) as BufferSource,
      }));
    await api.subscribePush(subscription.toJSON());
    return true;
  } catch (err) {
    console.warn('Push subscription failed', err);
    return false;
  }
}
