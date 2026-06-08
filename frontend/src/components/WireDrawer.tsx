import { Save, Trash2 } from 'lucide-react';
import { useEffect, useState } from 'react';
import { TopologyApi } from '../api/topology';
import type { TopologyLinkRecord, TopologyNodeRecord } from '../types/topology';

const WIRE_COLORS = ['#66727f', '#2f6fad', '#21845a', '#c13f3f', '#b47a16', '#7252a3', '#20242a'];

function nodeLabel(nodes: TopologyNodeRecord[], nodeId: number): string {
  return nodes.find((node) => node.id === nodeId)?.label || `Node ${nodeId}`;
}

interface WireDrawerProps {
  link: TopologyLinkRecord;
  nodes: TopologyNodeRecord[];
  onClose: () => void;
  onChanged: () => Promise<void>;
}

export function WireDrawer({ link, nodes, onClose, onChanged }: WireDrawerProps) {
  const [label, setLabel] = useState(link.label || '');
  const [sourcePort, setSourcePort] = useState(link.source_port || '');
  const [targetPort, setTargetPort] = useState(link.target_port || '');
  const [cableId, setCableId] = useState(link.cable_id || '');
  const [color, setColor] = useState(link.color || '#66727f');
  const [lineStyle, setLineStyle] = useState<TopologyLinkRecord['line_style']>(link.line_style || 'solid');
  const [notes, setNotes] = useState(link.notes || '');

  useEffect(() => {
    setLabel(link.label || '');
    setSourcePort(link.source_port || '');
    setTargetPort(link.target_port || '');
    setCableId(link.cable_id || '');
    setColor(link.color || '#66727f');
    setLineStyle(link.line_style || 'solid');
    setNotes(link.notes || '');
  }, [link.id, link.label, link.source_port, link.target_port, link.cable_id, link.color, link.line_style, link.notes]);

  async function saveWire() {
    await TopologyApi.patchLink(link.id, {
      label,
      source_port: sourcePort,
      target_port: targetPort,
      cable_id: cableId,
      color,
      line_style: lineStyle,
      notes
    });
    await onChanged();
  }

  async function deleteWire() {
    if (!window.confirm('Delete this wire?')) return;
    await TopologyApi.deleteLink(link.id);
    onClose();
    await onChanged();
  }

  return (
    <aside className="drawer">
      <header>
        <div>
          <h2>{label || 'Wire'}</h2>
          <p>{nodeLabel(nodes, link.source_node_id)} to {nodeLabel(nodes, link.target_node_id)}</p>
        </div>
        <button className="icon-button" onClick={onClose} title="Close details">
          x
        </button>
      </header>
      <section className="drawer-section">
        <h3>Edit Wire</h3>
        <label className="drawer-field">
          <span>Label</span>
          <input value={label} onChange={(event) => setLabel(event.target.value)} placeholder="uplink, fiber, trunk" />
        </label>
        <label className="drawer-field">
          <span>Source port</span>
          <input value={sourcePort} onChange={(event) => setSourcePort(event.target.value)} placeholder="Gi1/0/1" />
        </label>
        <label className="drawer-field">
          <span>Target port</span>
          <input value={targetPort} onChange={(event) => setTargetPort(event.target.value)} placeholder="eth0" />
        </label>
        <label className="drawer-field">
          <span>Cable ID</span>
          <input value={cableId} onChange={(event) => setCableId(event.target.value)} placeholder="Optional" />
        </label>
        <div className="drawer-field">
          <span>Color</span>
          <div className="wire-colors">
            {WIRE_COLORS.map((swatch) => (
              <button
                key={swatch}
                className={`wire-swatch ${swatch === color ? 'selected' : ''}`}
                style={{ background: swatch }}
                onClick={() => setColor(swatch)}
                title={swatch}
              />
            ))}
            <input type="color" value={color} onChange={(event) => setColor(event.target.value)} />
          </div>
        </div>
        <label className="drawer-field">
          <span>Line style</span>
          <select value={lineStyle} onChange={(event) => setLineStyle(event.target.value as TopologyLinkRecord['line_style'])}>
            <option value="solid">Solid</option>
            <option value="dotted">Dotted</option>
          </select>
        </label>
        <label className="drawer-field">
          <span>Notes</span>
          <textarea value={notes} onChange={(event) => setNotes(event.target.value)} />
        </label>
        <button className="button" onClick={saveWire}>
          <Save size={16} />
          Save wire
        </button>
        <button className="button danger" onClick={deleteWire}>
          <Trash2 size={16} />
          Delete wire
        </button>
      </section>
    </aside>
  );
}
