import { AlertTriangle, Boxes, ChevronDown, ChevronRight, CircleOff, HelpCircle, Server } from 'lucide-react';
import { useState, type ReactNode } from 'react';
import type { Device, Subnet, UnknownDevice } from '../types/device';
import { firstIp } from '../utils/formatting';
import { displayStatus } from '../utils/status';

interface SidebarProps {
  devices: Device[];
  subnets: Subnet[];
  unknownDevices: UnknownDevice[];
  selectedDeviceId?: number;
  onSelectDevice: (device: Device) => void;
  onSelectSubnet: (subnet: Subnet) => void;
  onCreateDevice: () => void;
}

interface CollapsibleSectionProps {
  id: string;
  title: ReactNode;
  open: boolean;
  onToggle: (id: string) => void;
  actions?: ReactNode;
  className?: string;
  children: ReactNode;
}

function CollapsibleSection({ id, title, open, onToggle, actions, className = '', children }: CollapsibleSectionProps) {
  return (
    <section className={`sidebar-section collapsible-section ${className}`}>
      <div className="collapsible-header">
        <button className="section-toggle" onClick={() => onToggle(id)} aria-expanded={open}>
          {open ? <ChevronDown size={16} /> : <ChevronRight size={16} />}
          <span>{title}</span>
        </button>
        {actions}
      </div>
      {open ? <div className="collapsible-body">{children}</div> : null}
    </section>
  );
}

export function Sidebar({ devices, subnets, unknownDevices, selectedDeviceId, onSelectDevice, onSelectSubnet, onCreateDevice }: SidebarProps) {
  const [openSections, setOpenSections] = useState<Record<string, boolean>>({
    lab: true,
    outside: true,
    subnets: true,
    offline: false,
    stale: false,
    unknown: false
  });
  const offline = devices.filter((device) => device.interfaces.some((iface) => displayStatus(iface) === 'offline'));
  const stale = devices.filter((device) => device.interfaces.some((iface) => displayStatus(iface) === 'stale'));
  const outsideLab = devices.filter((device) => (device.location || '').toLowerCase() === 'outside our lab');
  const labDevices = devices.filter((device) => (device.location || '').toLowerCase() !== 'outside our lab');
  const toggleSection = (id: string) => setOpenSections((current) => ({ ...current, [id]: !current[id] }));
  const renderDevice = (device: Device) => (
    <button key={device.id} className={`device-list-item ${selectedDeviceId === device.id ? 'selected' : ''}`} onClick={() => onSelectDevice(device)}>
      <Server size={17} />
      <span>
        <strong>{device.display_name || device.name}</strong>
        <small>{firstIp(device.interfaces)}</small>
      </span>
    </button>
  );

  return (
    <aside className="sidebar">
      <CollapsibleSection
        id="lab"
        title={`Equipment (${labDevices.length})`}
        open={openSections.lab}
        onToggle={toggleSection}
        actions={<button className="button small" onClick={onCreateDevice}>Add</button>}
      >
        <div className="device-list">
        {labDevices.map(renderDevice)}
        </div>
      </CollapsibleSection>

      <CollapsibleSection
        id="outside"
        title={`Devices outside our lab (${outsideLab.length})`}
        open={openSections.outside}
        onToggle={toggleSection}
      >
        <div className="device-list">
          {outsideLab.map(renderDevice)}
        </div>
      </CollapsibleSection>

      <CollapsibleSection id="subnets" title={<><Boxes size={16} /> Subnets ({subnets.length})</>} open={openSections.subnets} onToggle={toggleSection}>
        <div className="device-list">
          {subnets.map((subnet) => (
            <button key={subnet.id} className="subnet-row" onClick={() => onSelectSubnet(subnet)}>
              <span>{subnet.name}</span>
              <small>{subnet.cidr}</small>
              {subnet.scan_enabled ? <b>Scan enabled</b> : null}
            </button>
          ))}
        </div>
      </CollapsibleSection>

      <CollapsibleSection id="offline" title={<><CircleOff size={16} /> Offline ({offline.length})</>} open={openSections.offline} onToggle={toggleSection} className="compact">
        <p>{offline.length} devices with offline last-known state</p>
      </CollapsibleSection>
      <CollapsibleSection id="stale" title={<><AlertTriangle size={16} /> Stale ({stale.length})</>} open={openSections.stale} onToggle={toggleSection} className="compact">
        <p>{stale.length} devices not checked in over 24 hours</p>
      </CollapsibleSection>
      <CollapsibleSection id="unknown" title={<><HelpCircle size={16} /> Unknown ({unknownDevices.length})</>} open={openSections.unknown} onToggle={toggleSection} className="compact">
        <p>{unknownDevices.length} observed unknown devices</p>
      </CollapsibleSection>
    </aside>
  );
}
