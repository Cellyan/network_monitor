import { Save, Trash2 } from 'lucide-react';
import { useEffect, useState } from 'react';
import { TopologyApi } from '../api/topology';
import type { TopologyNodeRecord } from '../types/topology';

function parseSubtitle(metadataJson?: string | null): string {
  if (!metadataJson) return '';
  try {
    const metadata = JSON.parse(metadataJson) as { subtitle?: string; ip?: string };
    return metadata.subtitle || metadata.ip || '';
  } catch {
    return '';
  }
}

function metadataWithSubtitle(current: string | null | undefined, subtitle: string): string {
  let metadata: Record<string, unknown> = {};
  if (current) {
    try {
      metadata = JSON.parse(current) as Record<string, unknown>;
    } catch {
      metadata = {};
    }
  }
  metadata.subtitle = subtitle;
  return JSON.stringify(metadata);
}

interface TopologyNodeDrawerProps {
  node: TopologyNodeRecord;
  onClose: () => void;
  onChanged: () => Promise<void>;
}

export function TopologyNodeDrawer({ node, onClose, onChanged }: TopologyNodeDrawerProps) {
  const [label, setLabel] = useState(node.label);
  const [nodeType, setNodeType] = useState(node.node_type);
  const [subtitle, setSubtitle] = useState(parseSubtitle(node.metadata_json));

  useEffect(() => {
    setLabel(node.label);
    setNodeType(node.node_type);
    setSubtitle(parseSubtitle(node.metadata_json));
  }, [node.id, node.label, node.node_type, node.metadata_json]);

  async function saveNode() {
    await TopologyApi.patchNode(node.id, {
      label,
      node_type: nodeType,
      metadata_json: metadataWithSubtitle(node.metadata_json, subtitle)
    });
    await onChanged();
  }

  async function deleteNode() {
    if (!window.confirm(`Delete topology node ${node.label}? Connected wires are removed too.`)) return;
    await TopologyApi.deleteNode(node.id);
    onClose();
    await onChanged();
  }

  return (
    <aside className="drawer">
      <header>
        <div>
          <h2>{node.label}</h2>
          <p>Topology object</p>
        </div>
        <button className="icon-button" onClick={onClose} title="Close details">
          x
        </button>
      </header>
      <section className="drawer-section">
        <h3>Edit Object</h3>
        <label className="drawer-field">
          <span>Name</span>
          <input value={label} onChange={(event) => setLabel(event.target.value)} />
        </label>
        <label className="drawer-field">
          <span>Type</span>
          <select value={nodeType} onChange={(event) => setNodeType(event.target.value as TopologyNodeRecord['node_type'])}>
            <option value="device">Device</option>
            <option value="switch">Switch</option>
            <option value="router">Router</option>
            <option value="subnet">Subnet</option>
            <option value="group">Group</option>
            <option value="unknown">Unknown</option>
            <option value="other">Other</option>
          </select>
        </label>
        <label className="drawer-field">
          <span>Subtitle / IP</span>
          <input value={subtitle} onChange={(event) => setSubtitle(event.target.value)} placeholder="Optional subtitle or IP" />
        </label>
        <dl className="detail-list">
          <dt>X</dt>
          <dd>{Math.round(node.x_position)}</dd>
          <dt>Y</dt>
          <dd>{Math.round(node.y_position)}</dd>
        </dl>
        <button className="button" onClick={saveNode}>
          <Save size={16} />
          Save topology object
        </button>
        <button className="button danger" onClick={deleteNode}>
          <Trash2 size={16} />
          Delete topology object
        </button>
      </section>
    </aside>
  );
}
