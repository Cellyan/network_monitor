import { Plus, Save, Trash2 } from 'lucide-react';
import { useMemo, useState } from 'react';
import { TopologyApi } from '../api/topology';
import type { TopologyLinkRecord, TopologyNodeRecord, TopologyPayload } from '../types/topology';

const WIRE_COLORS = ['#66727f', '#2f6fad', '#21845a', '#c13f3f', '#b47a16', '#7252a3', '#20242a'];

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

function nodeName(nodes: TopologyNodeRecord[], nodeId: number): string {
  return nodes.find((node) => node.id === nodeId)?.label || `Node ${nodeId}`;
}

interface TopologyEditorProps {
  topology: TopologyPayload;
  onChanged: () => Promise<void>;
}

export function TopologyEditor({ topology, onChanged }: TopologyEditorProps) {
  const [newLink, setNewLink] = useState({ source_node_id: '', target_node_id: '', label: '', color: '#66727f' });
  const sortedNodes = useMemo(() => [...topology.nodes].sort((a, b) => a.id - b.id), [topology.nodes]);

  async function patchNode(node: TopologyNodeRecord, payload: Record<string, unknown>) {
    await TopologyApi.patchNode(node.id, payload);
    await onChanged();
  }

  async function patchLink(link: TopologyLinkRecord, payload: Record<string, unknown>) {
    await TopologyApi.patchLink(link.id, payload);
    await onChanged();
  }

  async function addLink() {
    if (!newLink.source_node_id || !newLink.target_node_id || newLink.source_node_id === newLink.target_node_id) return;
    await TopologyApi.createLink({
      source_node_id: Number(newLink.source_node_id),
      target_node_id: Number(newLink.target_node_id),
      label: newLink.label || null,
      color: newLink.color
    });
    setNewLink({ source_node_id: '', target_node_id: '', label: '', color: '#66727f' });
    await onChanged();
  }

  return (
    <section className="topology-editor">
      <header>
        <strong>Topology Editor</strong>
        <span>Edit seeded topology nodes, wire labels, ports, and colors.</span>
      </header>
      <div className="topology-editor-grid">
        <div className="editor-panel">
          <h3>Nodes</h3>
          <div className="editor-list">
            {sortedNodes.map((node) => (
              <div key={node.id} className="editor-row node-editor-row">
                <select defaultValue={node.node_type} onBlur={(event) => patchNode(node, { node_type: event.target.value })}>
                  <option value="device">Device</option>
                  <option value="switch">Switch</option>
                  <option value="router">Router</option>
                  <option value="subnet">Subnet</option>
                  <option value="group">Group</option>
                  <option value="other">Other</option>
                </select>
                <input defaultValue={node.label} onBlur={(event) => patchNode(node, { label: event.target.value })} />
                <input
                  defaultValue={parseSubtitle(node.metadata_json)}
                  placeholder="Subtitle/IP"
                  onBlur={(event) => patchNode(node, { metadata_json: metadataWithSubtitle(node.metadata_json, event.target.value) })}
                />
              </div>
            ))}
          </div>
        </div>
        <div className="editor-panel">
          <h3>Wires</h3>
          <div className="new-link-form">
            <select value={newLink.source_node_id} onChange={(event) => setNewLink({ ...newLink, source_node_id: event.target.value })}>
              <option value="">Source</option>
              {sortedNodes.map((node) => (
                <option key={node.id} value={node.id}>
                  {node.label}
                </option>
              ))}
            </select>
            <select value={newLink.target_node_id} onChange={(event) => setNewLink({ ...newLink, target_node_id: event.target.value })}>
              <option value="">Target</option>
              {sortedNodes.map((node) => (
                <option key={node.id} value={node.id}>
                  {node.label}
                </option>
              ))}
            </select>
            <input value={newLink.label} onChange={(event) => setNewLink({ ...newLink, label: event.target.value })} placeholder="Wire label" />
            <input type="color" value={newLink.color} onChange={(event) => setNewLink({ ...newLink, color: event.target.value })} aria-label="New wire color" />
            <button className="button small" onClick={addLink}>
              <Plus size={15} />
              Add wire
            </button>
          </div>
          <div className="editor-list">
            {topology.links.map((link) => (
              <div key={link.id} className="editor-row wire-editor-row">
                <span>{nodeName(topology.nodes, link.source_node_id)} {'->'} {nodeName(topology.nodes, link.target_node_id)}</span>
                <input defaultValue={link.label || ''} placeholder="Label" onBlur={(event) => patchLink(link, { label: event.target.value })} />
                <input defaultValue={link.source_port || ''} placeholder="Source port" onBlur={(event) => patchLink(link, { source_port: event.target.value })} />
                <input defaultValue={link.target_port || ''} placeholder="Target port" onBlur={(event) => patchLink(link, { target_port: event.target.value })} />
                <div className="wire-colors">
                  {WIRE_COLORS.map((color) => (
                    <button
                      key={color}
                      className={`wire-swatch ${color === (link.color || '#66727f') ? 'selected' : ''}`}
                      style={{ background: color }}
                      onClick={() => patchLink(link, { color })}
                      title={color}
                    />
                  ))}
                  <input type="color" defaultValue={link.color || '#66727f'} onBlur={(event) => patchLink(link, { color: event.target.value })} />
                </div>
                <button className="icon-button" title="Delete wire" onClick={async () => { await TopologyApi.deleteLink(link.id); await onChanged(); }}>
                  <Trash2 size={16} />
                </button>
              </div>
            ))}
          </div>
        </div>
      </div>
    </section>
  );
}
