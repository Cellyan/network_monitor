import { GitPullRequest, Network, RefreshCw, Search, Table2 } from 'lucide-react';
import type { Subnet } from '../types/device';
import { formatType } from '../utils/formatting';

interface TopBarProps {
  query: string;
  statusFilter: string;
  subnetFilter: string;
  typeFilter: string;
  subnets: Subnet[];
  deviceTypes: string[];
  onQuery: (value: string) => void;
  onStatus: (value: string) => void;
  onSubnet: (value: string) => void;
  onType: (value: string) => void;
  onRefreshAll: () => void;
  onRediscover: () => void;
  onShowArpTable: () => void;
  topologyEditing: boolean;
  onToggleTopologyEditing: () => void;
}

export function TopBar(props: TopBarProps) {
  return (
    <header className="topbar">
      <div className="search-box">
        <Search size={18} />
        <input value={props.query} onChange={(event) => props.onQuery(event.target.value)} placeholder="Search equipment" />
      </div>
      <select value={props.statusFilter} onChange={(event) => props.onStatus(event.target.value)} aria-label="Last known status filter">
        <option value="">All last-known states</option>
        <option value="online">Online</option>
        <option value="offline">Offline</option>
        <option value="not_checked">Never checked</option>
        <option value="ip_changed">IP changed</option>
        <option value="maintenance">Maintenance</option>
      </select>
      <select value={props.subnetFilter} onChange={(event) => props.onSubnet(event.target.value)} aria-label="Subnet filter">
        <option value="">All subnets</option>
        {props.subnets.map((subnet) => (
          <option key={subnet.id} value={subnet.cidr}>
            {subnet.name}
          </option>
        ))}
      </select>
      <select value={props.typeFilter} onChange={(event) => props.onType(event.target.value)} aria-label="Device type filter">
        <option value="">All types</option>
        {props.deviceTypes.map((type) => (
          <option key={type} value={type}>
            {formatType(type)}
          </option>
        ))}
      </select>
      <button className="button" onClick={props.onRefreshAll} title="Ping saved IP addresses for known equipment only">
        <RefreshCw size={17} />
        Refresh all known
      </button>
      <button className="button warning" onClick={props.onRediscover} title="Probe enabled configured subnets and read local neighbor table">
        <Network size={17} />
        Rediscover IPs
      </button>
      <button className="button secondary" onClick={props.onShowArpTable} title="Show the ARP table saved by the last rediscovery scan">
        <Table2 size={17} />
        ARP table
      </button>
      <button className={`button secondary ${props.topologyEditing ? 'active' : ''}`} onClick={props.onToggleTopologyEditing} title="Toggle topology edit mode">
        <GitPullRequest size={18} />
        {props.topologyEditing ? 'Edit mode' : 'View mode'}
      </button>
    </header>
  );
}
