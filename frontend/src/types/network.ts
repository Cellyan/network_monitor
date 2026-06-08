export interface NetworkAction {
  id: number;
  action_type: string;
  target_device_id?: number | null;
  target_interface_id?: number | null;
  started_at: string;
  finished_at?: string | null;
  status: string;
  summary?: string | null;
  raw_output?: string | null;
}

export interface PingResult {
  interface_id: number;
  ip: string;
  status: string;
  latency_ms?: number | null;
  checked_at: string;
  raw_output: string;
}

export interface RefreshAllResult {
  checked: number;
  online: number;
  offline: number;
  errors: number;
  started_at: string;
  finished_at: string;
}

export interface RediscoverResult {
  subnets_scanned: string[];
  known_macs: number;
  matched: number;
  ip_changed: number;
  not_found: number;
  unknown_devices: number;
  duration_seconds: number;
  probe_errors: number;
}

export interface RediscoverRequest {
  confirmed: boolean;
  subnet_id?: number | null;
  start_ip?: string | null;
  end_ip?: string | null;
}

export interface ArpTableEntry {
  ip_address: string;
  mac_address: string;
  known: boolean;
  scanner_interface?: string | null;
  state?: string | null;
  device_id?: number | null;
  device_name?: string | null;
  interface_id?: number | null;
  interface_label?: string | null;
}

export interface LastArpTable {
  scanned_at?: string | null;
  subnets_scanned: string[];
  entries: ArpTableEntry[];
}
