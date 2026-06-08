import { Copy, ExternalLink, Network, Plus, RefreshCw, Route, Save, Trash2, Upload } from 'lucide-react';
import { useEffect, useState, type FormEvent } from 'react';
import { DevicesApi } from '../api/devices';
import { SubnetsApi } from '../api/topology';
import type { Comment, Device, NetworkInterface, Subnet } from '../types/device';
import { formatDate, formatType } from '../utils/formatting';
import { StatusBadge } from './StatusBadge';

interface DeviceDrawerProps {
  device?: Device | null;
  subnet?: Subnet | null;
  onClose: () => void;
  onChanged: () => void;
  onDeleteDevice: (device: Device) => Promise<void>;
  onNetworkAction: (action: 'ping' | 'refresh' | 'traceroute', interfaceId: number) => Promise<string | void>;
}

const emptyDevice = {
  name: '',
  display_name: '',
  device_type: '',
  vendor: '',
  model: '',
  serial_number: '',
  location: '',
  room: '',
  rack: '',
  owner: '',
  description: '',
  maintenance_mode: false
};

export function DeviceDrawer({ device, subnet, onClose, onChanged, onDeleteDevice, onNetworkAction }: DeviceDrawerProps) {
  const [form, setForm] = useState<Partial<Device>>(emptyDevice);
  const [newInterface, setNewInterface] = useState<Partial<NetworkInterface>>({ label: '', mac_address: '', current_ip: '', expected_subnet: '' });
  const [comments, setComments] = useState<Comment[]>([]);
  const [commentBody, setCommentBody] = useState('');
  const [actionOutput, setActionOutput] = useState('');
  const [actionDialog, setActionDialog] = useState<{ title: string; output: string } | null>(null);
  const [subnetForm, setSubnetForm] = useState<Partial<Subnet>>({});

  useEffect(() => {
    setActionOutput('');
    setActionDialog(null);
    setForm(device ? { ...device, device_type: device.device_type ? formatType(device.device_type) : '' } : emptyDevice);
    setNewInterface({ label: '', mac_address: '', current_ip: '', expected_subnet: '' });
    if (device) {
      DevicesApi.comments(device.id).then(setComments).catch(() => setComments([]));
    } else {
      setComments([]);
    }
    if (subnet) {
      setSubnetForm({ ...subnet });
    }
  }, [device?.id, subnet?.id]);

  async function saveSubnet() {
    if (!subnet) return;
    await SubnetsApi.patch(subnet.id, subnetForm);
    onChanged();
  }

  async function runActionWithOutput(action: 'ping' | 'traceroute', iface: NetworkInterface) {
    const title = `${action === 'ping' ? 'Ping' : 'Traceroute'} ${iface.current_ip || iface.label || iface.mac_address}`;
    const output = (await onNetworkAction(action, iface.id)) || `${title} complete`;
    setActionOutput(output);
    setActionDialog({ title, output });
  }

  if (subnet && !device) {
    return (
      <aside className="drawer">
        <header>
          <div>
            <h2>{subnet.name}</h2>
            <p>Subnet details</p>
          </div>
          <button className="icon-button" onClick={onClose} title="Close details">
            x
          </button>
        </header>
        <dl className="detail-list">
          <dt>CIDR</dt>
          <dd>{subnet.cidr}</dd>
          <dt>VLAN</dt>
          <dd>{subnet.vlan || 'Not configured'}</dd>
          <dt>Scan enabled</dt>
          <dd>{subnet.scan_enabled ? 'Yes' : 'No'}</dd>
        </dl>
        <section className="drawer-section">
          <h3>Subnet Settings</h3>
          <label className="drawer-field">
            <span>Name</span>
            <input value={subnetForm.name || ''} onChange={(event) => setSubnetForm({ ...subnetForm, name: event.target.value })} />
          </label>
          <label className="drawer-field">
            <span>CIDR</span>
            <input value={subnetForm.cidr || ''} onChange={(event) => setSubnetForm({ ...subnetForm, cidr: event.target.value })} />
          </label>
          <label className="drawer-field">
            <span>Default gateway / reachable router IP</span>
            <input value={subnetForm.gateway_ip || ''} onChange={(event) => setSubnetForm({ ...subnetForm, gateway_ip: event.target.value })} placeholder="192.168.1.1" />
          </label>
          <label className="drawer-field">
            <span>VLAN</span>
            <input value={subnetForm.vlan || ''} onChange={(event) => setSubnetForm({ ...subnetForm, vlan: event.target.value })} />
          </label>
          <label className="drawer-field">
            <span>Location</span>
            <input value={subnetForm.location || ''} onChange={(event) => setSubnetForm({ ...subnetForm, location: event.target.value })} />
          </label>
          <label className="check-row">
            <input
              type="checkbox"
              checked={Boolean(subnetForm.scan_enabled)}
              onChange={(event) => setSubnetForm({ ...subnetForm, scan_enabled: event.target.checked })}
            />
            Scan enabled
          </label>
          <button className="button" onClick={saveSubnet}>
            <Save size={16} />
            Save subnet
          </button>
        </section>
      </aside>
    );
  }

  if (!device) {
    return (
      <aside className="drawer empty-drawer">
        <h2>Select a node</h2>
        <p>Equipment and subnet details appear here. Last-known network state is only updated after manual actions.</p>
      </aside>
    );
  }

  async function saveDevice() {
    if (!device) return;
    await DevicesApi.patch(device.id, form);
    onChanged();
  }

  async function addInterface() {
    if (!device || !newInterface.mac_address) return;
    await DevicesApi.addInterface(device.id, newInterface);
    setNewInterface({ label: '', mac_address: '', current_ip: '', expected_subnet: '' });
    onChanged();
  }

  async function addComment() {
    if (!device || !commentBody.trim()) return;
    const comment = await DevicesApi.addComment(device.id, commentBody.trim());
    setComments([comment, ...comments]);
    setCommentBody('');
  }

  const primaryInterface = device.interfaces[0];

  async function saveInterface(event: FormEvent<HTMLFormElement>, iface: NetworkInterface) {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    const optional = (key: string) => String(data.get(key) || '').trim() || null;
    const macAddress = String(data.get('mac_address') || '').trim();
    if (!macAddress) {
      setActionOutput('MAC address is required. Use Delete MAC to remove this entry.');
      return;
    }
    await DevicesApi.patchInterface(iface.id, {
      label: optional('label'),
      mac_address: macAddress,
      current_ip: optional('current_ip'),
      expected_ip: optional('expected_ip'),
      expected_subnet: optional('expected_subnet'),
      current_subnet: optional('current_subnet')
    });
    setActionOutput('MAC address saved');
    onChanged();
  }

  async function deleteInterface(iface: NetworkInterface) {
    if (!window.confirm(`Delete MAC ${iface.mac_address}?`)) return;
    await DevicesApi.deleteInterface(iface.id);
    setActionOutput('MAC address deleted');
    onChanged();
  }

  return (
    <aside className="drawer">
      <header>
        <div>
          <h2>{device.display_name || device.name}</h2>
          <p>{formatType(device.device_type)}{device.location ? ` / ${device.location}` : ''}</p>
        </div>
        <div className="drawer-header-actions">
          <button
            className="button danger"
            onClick={() => {
              if (window.confirm(`Delete ${device.display_name || device.name}? This also removes its MAC addresses, comments, and photo assignment.`)) {
                onDeleteDevice(device);
              }
            }}
          >
            <Trash2 size={16} />
            Delete equipment
          </button>
          <button className="icon-button" onClick={onClose} title="Close details">
            x
          </button>
        </div>
      </header>

      <div className="photo-panel">
        {device.photo_path ? <img src={device.photo_path} alt={`${device.name} photo`} /> : <div className="photo-placeholder">No photo</div>}
        <label className="button secondary file-button">
          <Upload size={16} />
          Photo
          <input
            type="file"
            accept="image/*"
            onChange={async (event) => {
              const file = event.target.files?.[0];
              if (file) {
                await DevicesApi.uploadPhoto(device.id, file);
                onChanged();
              }
            }}
          />
        </label>
      </div>

      <StatusBadge iface={primaryInterface} />

      <section className="drawer-section">
        <h3>Inventory</h3>
        <div className="form-grid">
          <input value={form.name || ''} onChange={(event) => setForm({ ...form, name: event.target.value })} placeholder="Name" />
          <input value={form.display_name || ''} onChange={(event) => setForm({ ...form, display_name: event.target.value })} placeholder="Display name" />
          <input value={form.device_type || ''} onChange={(event) => setForm({ ...form, device_type: event.target.value })} placeholder="Type" />
          <input value={form.vendor || ''} onChange={(event) => setForm({ ...form, vendor: event.target.value })} placeholder="Vendor" />
          <input value={form.model || ''} onChange={(event) => setForm({ ...form, model: event.target.value })} placeholder="Model" />
          <input value={form.serial_number || ''} onChange={(event) => setForm({ ...form, serial_number: event.target.value })} placeholder="Serial number" />
          <input value={form.location || ''} onChange={(event) => setForm({ ...form, location: event.target.value })} placeholder="Location" />
          <input value={form.owner || ''} onChange={(event) => setForm({ ...form, owner: event.target.value })} placeholder="Owner" />
        </div>
        <textarea value={form.description || ''} onChange={(event) => setForm({ ...form, description: event.target.value })} placeholder="Description" />
        <label className="check-row">
          <input
            type="checkbox"
            checked={Boolean(form.maintenance_mode)}
            onChange={(event) => setForm({ ...form, maintenance_mode: event.target.checked })}
          />
          Maintenance mode
        </label>
        <button className="button" onClick={saveDevice}>
          <Save size={16} />
          Save
        </button>
      </section>

      <section className="drawer-section">
        <h3>MAC Addresses</h3>
        {device.interfaces.map((iface) => (
          <form key={iface.id} className="interface-row interface-edit-form" onSubmit={(event) => saveInterface(event, iface)}>
            <div className="interface-edit-grid">
              <label>
                <span>Label</span>
                <input name="label" defaultValue={iface.label || ''} placeholder="eth0, mgmt, uplink" />
              </label>
              <label>
                <span>MAC address</span>
                <input
                  name="mac_address"
                  defaultValue={iface.mac_address}
                  placeholder="aa:bb:cc:dd:ee:ff"
                  pattern="^([0-9a-fA-F]{2}[:-]){5}[0-9a-fA-F]{2}$|^[0-9a-fA-F]{4}\\.[0-9a-fA-F]{4}\\.[0-9a-fA-F]{4}$"
                />
              </label>
              <label>
                <span>Current IP</span>
                <input name="current_ip" defaultValue={iface.current_ip || ''} placeholder="192.168.1.20" />
              </label>
              <label>
                <span>Expected IP</span>
                <input name="expected_ip" defaultValue={iface.expected_ip || ''} placeholder="Optional" />
              </label>
              <label>
                <span>Expected subnet</span>
                <input name="expected_subnet" defaultValue={iface.expected_subnet || ''} placeholder="192.168.1.0/24" />
              </label>
              <label>
                <span>Current subnet</span>
                <input name="current_subnet" defaultValue={iface.current_subnet || ''} placeholder="Optional" />
              </label>
              <small>Checked: {formatDate(iface.last_checked_at)} / Latency: {iface.last_latency_ms ?? 'n/a'} ms</small>
            </div>
            <div className="row-actions">
              <button type="submit" className="icon-button" title="Save MAC">
                <Save size={16} />
              </button>
              <button type="button" className="icon-button danger-icon" title="Delete MAC" onClick={() => deleteInterface(iface)}>
                <Trash2 size={16} />
              </button>
              <button type="button" className="icon-button" title="Ping" onClick={() => runActionWithOutput('ping', iface)}>
                <Network size={16} />
              </button>
              <button type="button" className="icon-button" title="Refresh device" onClick={() => onNetworkAction('refresh', iface.id).then(() => setActionOutput('Refresh complete'))}>
                <RefreshCw size={16} />
              </button>
              <button type="button" className="icon-button" title="Traceroute" onClick={() => runActionWithOutput('traceroute', iface)}>
                <Route size={16} />
              </button>
              {iface.current_ip ? (
                <a className="icon-button" title="Open web UI" href={`http://${iface.current_ip}`} target="_blank" rel="noreferrer">
                  <ExternalLink size={16} />
                </a>
              ) : null}
              <button type="button" className="icon-button" title="Copy IP" onClick={() => iface.current_ip && navigator.clipboard.writeText(iface.current_ip)}>
                <Copy size={16} />
              </button>
            </div>
          </form>
        ))}
        <div className="interface-add-form">
          <label>
            <span>Label</span>
            <input value={newInterface.label || ''} onChange={(event) => setNewInterface({ ...newInterface, label: event.target.value })} placeholder="eth0, mgmt, uplink" />
          </label>
          <label>
            <span>MAC address</span>
            <input
              value={newInterface.mac_address || ''}
              onChange={(event) => setNewInterface({ ...newInterface, mac_address: event.target.value })}
              placeholder="aa:bb:cc:dd:ee:ff"
              pattern="^([0-9a-fA-F]{2}[:-]){5}[0-9a-fA-F]{2}$|^[0-9a-fA-F]{4}\\.[0-9a-fA-F]{4}\\.[0-9a-fA-F]{4}$"
            />
          </label>
          <label>
            <span>Current IP</span>
            <input value={newInterface.current_ip || ''} onChange={(event) => setNewInterface({ ...newInterface, current_ip: event.target.value })} placeholder="192.168.1.20" />
          </label>
          <label>
            <span>Expected IP</span>
            <input value={newInterface.expected_ip || ''} onChange={(event) => setNewInterface({ ...newInterface, expected_ip: event.target.value })} placeholder="Optional" />
          </label>
          <label>
            <span>Expected subnet</span>
            <input value={newInterface.expected_subnet || ''} onChange={(event) => setNewInterface({ ...newInterface, expected_subnet: event.target.value })} placeholder="192.168.1.0/24" />
          </label>
          <label>
            <span>Current subnet</span>
            <input value={newInterface.current_subnet || ''} onChange={(event) => setNewInterface({ ...newInterface, current_subnet: event.target.value })} placeholder="Optional" />
          </label>
          <button className="button" onClick={addInterface}>
            <Plus size={15} />
            Add MAC
          </button>
        </div>
      </section>

      {actionOutput ? <pre className="action-output">{actionOutput}</pre> : null}

      {actionDialog ? (
        <div className="modal-backdrop" role="presentation">
          <div className="output-dialog" role="dialog" aria-modal="true" aria-labelledby="network-output-title">
            <header>
              <h2 id="network-output-title">{actionDialog.title}</h2>
              <button className="button secondary small" onClick={() => setActionDialog(null)}>
                Close
              </button>
            </header>
            <pre className="action-output dialog-output">{actionDialog.output}</pre>
          </div>
        </div>
      ) : null}

      <section className="drawer-section">
        <h3>Comments</h3>
        <div className="inline-form comment-form">
          <input value={commentBody} onChange={(event) => setCommentBody(event.target.value)} placeholder="Add a note" />
          <button className="button small" onClick={addComment}>
            Add
          </button>
        </div>
        <div className="timeline">
          {comments.map((comment) => (
            <article key={comment.id}>
              <strong>{comment.author}</strong>
              <p>{comment.body}</p>
              <time>{formatDate(comment.created_at)}</time>
            </article>
          ))}
        </div>
      </section>
    </aside>
  );
}
