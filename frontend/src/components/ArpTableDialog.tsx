import type { LastArpTable } from '../types/network';
import { formatDate } from '../utils/formatting';

interface ArpTableDialogProps {
  table: LastArpTable;
  onClose: () => void;
}

export function ArpTableDialog({ table, onClose }: ArpTableDialogProps) {
  const knownCount = table.entries.filter((entry) => entry.known).length;
  const unknownCount = table.entries.length - knownCount;

  return (
    <div className="modal-backdrop" role="presentation">
      <div className="arp-dialog" role="dialog" aria-modal="true" aria-labelledby="arp-table-title">
        <header>
          <div>
            <h2 id="arp-table-title">Last ARP Table</h2>
            <p>
              {table.scanned_at ? formatDate(table.scanned_at) : 'No rediscovery scan yet'} / {knownCount} known / {unknownCount} unknown
            </p>
          </div>
          <button className="button secondary small" onClick={onClose}>
            Close
          </button>
        </header>

        {table.subnets_scanned.length > 0 ? (
          <div className="arp-subnets">
            {table.subnets_scanned.map((subnet) => (
              <span key={subnet}>{subnet}</span>
            ))}
          </div>
        ) : null}

        <div className="arp-table-wrap">
          <table className="arp-table">
            <thead>
              <tr>
                <th>Mark</th>
                <th>IP address</th>
                <th>MAC address</th>
                <th>Device</th>
                <th>Interface</th>
                <th>State</th>
                <th>Scanner NIC</th>
              </tr>
            </thead>
            <tbody>
              {table.entries.length === 0 ? (
                <tr>
                  <td colSpan={7}>No ARP entries were saved from rediscovery yet.</td>
                </tr>
              ) : (
                table.entries.map((entry) => (
                  <tr key={`${entry.ip_address}-${entry.mac_address}`}>
                    <td>
                      <span className={`status-pill ${entry.known ? 'known' : 'unknown'}`}>{entry.known ? 'Known' : 'Unknown'}</span>
                    </td>
                    <td>{entry.ip_address}</td>
                    <td>{entry.mac_address}</td>
                    <td>{entry.device_name || '-'}</td>
                    <td>{entry.interface_label || '-'}</td>
                    <td>{entry.state || '-'}</td>
                    <td>{entry.scanner_interface || '-'}</td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
