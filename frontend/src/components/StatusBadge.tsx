import type { NetworkInterface } from '../types/device';
import { displayStatus, statusLabel } from '../utils/status';

export function StatusBadge({ iface }: { iface?: NetworkInterface | null }) {
  const status = displayStatus(iface);
  return (
    <span className={`status-badge status-${status}`}>
      <span className="status-dot" />
      Last known: {statusLabel(status)}
    </span>
  );
}
