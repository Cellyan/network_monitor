import type { LastStatus, NetworkInterface } from '../types/device';

export function isStale(checkedAt?: string | null, hours = 24): boolean {
  if (!checkedAt) return false;
  return Date.now() - new Date(checkedAt).getTime() > hours * 60 * 60 * 1000;
}

export function displayStatus(iface?: NetworkInterface | null): LastStatus | 'stale' {
  if (!iface) return 'not_checked';
  if (isStale(iface.last_checked_at)) return 'stale';
  return iface.last_status;
}

export function statusLabel(status: LastStatus | 'stale'): string {
  const labels: Record<LastStatus | 'stale', string> = {
    not_checked: 'Never checked',
    online: 'Online',
    offline: 'Offline',
    unknown: 'Unknown',
    ip_changed: 'IP changed',
    maintenance: 'Maintenance',
    error: 'Error',
    stale: 'Stale'
  };
  return labels[status];
}
