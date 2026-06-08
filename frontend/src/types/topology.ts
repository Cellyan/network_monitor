import type { Device, Subnet } from './device';

export interface TopologyNodeRecord {
  id: number;
  node_type: 'device' | 'switch' | 'router' | 'subnet' | 'group' | 'unknown' | 'other';
  device_id?: number | null;
  subnet_id?: number | null;
  label: string;
  x_position: number;
  y_position: number;
  metadata_json?: string | null;
  device?: Device | null;
  subnet?: Subnet | null;
}

export interface TopologyLinkRecord {
  id: number;
  source_node_id: number;
  target_node_id: number;
  label?: string | null;
  source_port?: string | null;
  target_port?: string | null;
  cable_id?: string | null;
  color?: string | null;
  line_style: 'solid' | 'dotted';
  notes?: string | null;
}

export interface TopologyPayload {
  nodes: TopologyNodeRecord[];
  links: TopologyLinkRecord[];
}
