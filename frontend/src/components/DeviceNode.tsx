import { Handle, Position } from '@xyflow/react';
import { Cpu, Network, Router, Server } from 'lucide-react';
import type { Device, Subnet } from '../types/device';
import { firstIp } from '../utils/formatting';
import { displayStatus, statusLabel } from '../utils/status';

const iconMap = {
  device: Server,
  switch: Network,
  router: Router,
  subnet: Network,
  group: Cpu,
  unknown: Cpu,
  other: Cpu
};

export function DeviceNode({ data }: { data: { label: string; kind: keyof typeof iconMap; device?: Device; subnet?: Subnet; subtitle?: string; draggable?: boolean } }) {
  const iface = data.device?.interfaces[0];
  const status = data.device?.maintenance_mode ? 'maintenance' : displayStatus(iface);
  const Icon = iconMap[data.kind] || Server;
  const detail = data.subtitle || (data.subnet ? data.subnet.cidr : firstIp(data.device?.interfaces || []));
  return (
    <div className={`flow-node flow-${status} ${data.draggable ? 'flow-draggable' : ''}`}>
      <Handle id="in" className="node-handle node-handle-left" type="target" position={Position.Left} isConnectable={Boolean(data.draggable)} />
      <div className="flow-node-main">
        <Icon size={18} />
        <strong>{data.label}</strong>
      </div>
      <span>{detail}</span>
      <small>{statusLabel(status)}</small>
      <Handle id="out" className="node-handle node-handle-right" type="source" position={Position.Right} isConnectable={Boolean(data.draggable)} />
    </div>
  );
}
