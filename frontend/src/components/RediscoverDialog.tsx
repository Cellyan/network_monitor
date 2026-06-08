import { useEffect, useMemo, useState } from 'react';
import type { Subnet } from '../types/device';
import type { RediscoverRequest } from '../types/network';

interface RediscoverDialogProps {
  subnets: Subnet[];
  onCancel: () => void;
  onConfirm: (payload: RediscoverRequest) => Promise<void>;
}

function ipToNumber(ip: string): number | null {
  const parts = ip.split('.').map((part) => Number(part));
  if (parts.length !== 4 || parts.some((part) => !Number.isInteger(part) || part < 0 || part > 255)) return null;
  return parts.reduce((value, part) => value * 256 + part, 0);
}

function numberToIp(value: number): string {
  return [24, 16, 8, 0].map((shift) => (value >> shift) & 255).join('.');
}

function cidrSpan(cidr: string): { first: string; last: string } | null {
  const [ip, prefixText] = cidr.split('/');
  const base = ipToNumber(ip);
  const prefix = Number(prefixText);
  if (base === null || !Number.isInteger(prefix) || prefix < 0 || prefix > 32) return null;
  const size = 2 ** (32 - prefix);
  const network = Math.floor(base / size) * size;
  const first = size <= 2 ? network : network + 1;
  const last = size <= 2 ? network + size - 1 : network + size - 2;
  return { first: numberToIp(first), last: numberToIp(last) };
}

export function RediscoverDialog({ subnets, onCancel, onConfirm }: RediscoverDialogProps) {
  const enabledSubnets = useMemo(() => subnets.filter((subnet) => subnet.scan_enabled), [subnets]);
  const [subnetId, setSubnetId] = useState<number | ''>('');
  const [startIp, setStartIp] = useState('');
  const [endIp, setEndIp] = useState('');
  const [running, setRunning] = useState(false);

  const selectedSubnet = enabledSubnets.find((subnet) => subnet.id === subnetId);
  const span = selectedSubnet ? cidrSpan(selectedSubnet.cidr) : null;

  useEffect(() => {
    if (enabledSubnets.length > 0 && subnetId === '') {
      setSubnetId(enabledSubnets[0].id);
    }
  }, [enabledSubnets, subnetId]);

  async function submit() {
    if (!selectedSubnet || running) return;
    setRunning(true);
    try {
      await onConfirm({
        confirmed: true,
        subnet_id: selectedSubnet.id,
        start_ip: startIp.trim() || null,
        end_ip: endIp.trim() || null
      });
    } finally {
      setRunning(false);
    }
  }

  return (
    <div className="modal-backdrop" role="presentation">
      <div className="rediscover-dialog" role="dialog" aria-modal="true" aria-labelledby="rediscover-title">
        <header>
          <div>
            <h2 id="rediscover-title">Rediscover IPs</h2>
            <p>Local ARP matching works best on the same Layer 2 network.</p>
          </div>
        </header>

        {enabledSubnets.length === 0 ? (
          <p>No scan-enabled subnet is configured.</p>
        ) : (
          <div className="rediscover-form">
            <label>
              <span>Subnet</span>
              <select value={subnetId} onChange={(event) => setSubnetId(Number(event.target.value))}>
                {enabledSubnets.map((subnet) => (
                  <option key={subnet.id} value={subnet.id}>
                    {subnet.name} ({subnet.cidr})
                  </option>
                ))}
              </select>
            </label>
            <label>
              <span>Start IP</span>
              <input value={startIp} onChange={(event) => setStartIp(event.target.value)} placeholder={span?.first || 'Optional'} />
            </label>
            <label>
              <span>End IP</span>
              <input value={endIp} onChange={(event) => setEndIp(event.target.value)} placeholder={span?.last || 'Optional'} />
            </label>
          </div>
        )}

        <div className="dialog-actions">
          <button className="button secondary" onClick={onCancel} disabled={running}>
            Cancel
          </button>
          <button className="button warning" onClick={submit} disabled={!selectedSubnet || running}>
            {running ? 'Scanning...' : 'Start rediscovery'}
          </button>
        </div>
      </div>
    </div>
  );
}
