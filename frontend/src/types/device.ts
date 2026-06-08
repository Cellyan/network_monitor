export type LastStatus =
  | 'not_checked'
  | 'online'
  | 'offline'
  | 'unknown'
  | 'ip_changed'
  | 'maintenance'
  | 'error';

export interface NetworkInterface {
  id: number;
  device_id: number;
  label?: string | null;
  mac_address: string;
  expected_ip?: string | null;
  current_ip?: string | null;
  expected_subnet?: string | null;
  current_subnet?: string | null;
  hostname?: string | null;
  last_seen_at?: string | null;
  last_checked_at?: string | null;
  last_status: LastStatus;
  last_latency_ms?: number | null;
  notes?: string | null;
  created_at: string;
  updated_at: string;
}

export interface DevicePort {
  id: number;
  device_id: number;
  port_number: number;
  label?: string | null;
  connected_to?: string | null;
  notes?: string | null;
  created_at: string;
  updated_at: string;
}

export interface Device {
  id: number;
  name: string;
  display_name?: string | null;
  device_type?: string | null;
  vendor?: string | null;
  model?: string | null;
  serial_number?: string | null;
  location?: string | null;
  room?: string | null;
  rack?: string | null;
  owner?: string | null;
  description?: string | null;
  photo_path?: string | null;
  maintenance_mode: boolean;
  port_columns: number;
  interfaces: NetworkInterface[];
  ports: DevicePort[];
  created_at: string;
  updated_at: string;
}

export interface Subnet {
  id: number;
  name: string;
  cidr: string;
  description?: string | null;
  gateway_ip?: string | null;
  vlan?: string | null;
  location?: string | null;
  scan_enabled: boolean;
  created_at: string;
  updated_at: string;
}

export interface Comment {
  id: number;
  device_id: number;
  author: string;
  body: string;
  created_at: string;
  updated_at: string;
}

export interface UnknownDevice {
  id: number;
  mac_address: string;
  ip_address: string;
  first_seen_at: string;
  last_seen_at: string;
  ignored: boolean;
}
