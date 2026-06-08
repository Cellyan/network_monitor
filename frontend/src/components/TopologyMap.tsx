import { useEffect, useMemo } from 'react';
import { Background, ConnectionMode, Controls, Position, ReactFlow, type Connection, type Edge, type Node, useEdgesState, useNodesState } from '@xyflow/react';
import type { Device, Subnet } from '../types/device';
import type { TopologyLinkRecord, TopologyNodeRecord, TopologyPayload } from '../types/topology';
import { DeviceNode } from './DeviceNode';

const nodeTypes = { deviceNode: DeviceNode };
const GRID_SIZE = 24;

function nodeSubtitle(metadataJson?: string | null): string | undefined {
  if (!metadataJson) return undefined;
  try {
    const metadata = JSON.parse(metadataJson) as { subtitle?: string; ip?: string };
    const subtitle = metadata.subtitle || metadata.ip;
    if (!subtitle || ['new equipment', 'placed equipment'].includes(subtitle.toLowerCase())) {
      return undefined;
    }
    return subtitle;
  } catch {
    return undefined;
  }
}

interface TopologyMapProps {
  devices: Device[];
  subnets: Subnet[];
  topology: TopologyPayload;
  editing: boolean;
  onSelectDevice: (device: Device) => void;
  onSelectSubnet: (subnet: Subnet) => void;
  onSelectTopologyLink: (link: TopologyLinkRecord) => void;
  onMoveNode: (nodeId: number, x: number, y: number) => void;
  onPlaceDevice: (device: Device, x: number, y: number) => void;
  onConnectNodes: (connection: Connection) => void;
}

function minimapColor(kind: string): string {
  const colors: Record<string, string> = {
    device: '#2f6fad',
    switch: '#21845a',
    router: '#7252a3',
    subnet: '#b47a16',
    group: '#66727f',
    other: '#9aa4ae'
  };
  return colors[kind] || '#9aa4ae';
}

function snap(value: number): number {
  return Math.round(value / GRID_SIZE) * GRID_SIZE;
}

function nodeKind(node: TopologyNodeRecord, device?: Device): TopologyNodeRecord['node_type'] {
  const kind = (device?.device_type || node.node_type).toLowerCase();
  if (['device', 'switch', 'router', 'subnet', 'group', 'unknown', 'other'].includes(kind)) {
    return kind as TopologyNodeRecord['node_type'];
  }
  return 'device';
}

function CustomMiniMap({ nodes, edges }: { nodes: Node[]; edges: Edge[] }) {
  const width = 190;
  const height = 126;
  const nodeWidth = 190;
  const nodeHeight = 86;
  const positions = nodes.map((node) => ({ id: node.id, x: node.position.x, y: node.position.y, kind: String(node.data?.kind || 'other') }));
  if (!positions.length) {
    return <div className="custom-minimap" />;
  }

  const minX = Math.min(...positions.map((node) => node.x));
  const minY = Math.min(...positions.map((node) => node.y));
  const maxX = Math.max(...positions.map((node) => node.x + nodeWidth));
  const maxY = Math.max(...positions.map((node) => node.y + nodeHeight));
  const spanX = Math.max(1, maxX - minX);
  const spanY = Math.max(1, maxY - minY);
  const scale = Math.min((width - 18) / spanX, (height - 18) / spanY);
  const offsetX = (width - spanX * scale) / 2;
  const offsetY = (height - spanY * scale) / 2;
  const pointById = new Map(
    positions.map((node) => [
      node.id,
      {
        x: offsetX + (node.x - minX + nodeWidth / 2) * scale,
        y: offsetY + (node.y - minY + nodeHeight / 2) * scale
      }
    ])
  );

  return (
    <svg className="custom-minimap" viewBox={`0 0 ${width} ${height}`} role="img" aria-label="Topology minimap">
      <rect x="0" y="0" width={width} height={height} rx="8" />
      {edges.map((edge) => {
        const source = pointById.get(edge.source);
        const target = pointById.get(edge.target);
        if (!source || !target) return null;
        const color = typeof edge.style?.stroke === 'string' ? edge.style.stroke : '#66727f';
        const dash = typeof edge.style?.strokeDasharray === 'string' ? edge.style.strokeDasharray : undefined;
        return <line key={edge.id} x1={source.x} y1={source.y} x2={target.x} y2={target.y} stroke={color} strokeDasharray={dash} />;
      })}
      {positions.map((node) => (
        <rect
          key={node.id}
          x={offsetX + (node.x - minX) * scale}
          y={offsetY + (node.y - minY) * scale}
          width={Math.max(5, nodeWidth * scale)}
          height={Math.max(4, nodeHeight * scale)}
          rx="2"
          fill={minimapColor(node.kind)}
        />
      ))}
    </svg>
  );
}

export function TopologyMap({
  devices,
  subnets,
  topology,
  editing,
  onSelectDevice,
  onSelectSubnet,
  onSelectTopologyLink,
  onMoveNode,
  onPlaceDevice,
  onConnectNodes
}: TopologyMapProps) {
  const initialNodes = useMemo<Node[]>(() => {
    const representedDeviceIds = new Set(topology.nodes.map((node) => node.device_id).filter(Boolean));
    return topology.nodes.length > 0
      ? [
          ...topology.nodes.map((node) => {
            const device = node.device || devices.find((candidate) => candidate.id === node.device_id);
            const subnet = node.subnet || subnets.find((candidate) => candidate.id === node.subnet_id);
            const hasDeviceIp = Boolean(device?.interfaces.some((iface) => iface.current_ip));
            return {
              id: String(node.id),
              type: 'deviceNode',
              position: { x: snap(node.x_position), y: snap(node.y_position) },
              sourcePosition: Position.Right,
              targetPosition: Position.Left,
              draggable: editing,
              connectable: editing,
              data: {
                label: device?.display_name || device?.name || node.label,
                kind: nodeKind(node, device),
                device,
                subnet,
                subtitle: hasDeviceIp ? undefined : nodeSubtitle(node.metadata_json),
                topologyId: node.id,
                topologyNode: node,
                draggable: editing
              }
            };
          }),
          ...devices
            .filter((device) => !representedDeviceIds.has(device.id))
            .map((device, index) => ({
              id: `unsaved-device-${device.id}`,
              type: 'deviceNode',
              position: { x: snap(820 + (index % 3) * 240), y: snap(120 + Math.floor(index / 3) * 160) },
              sourcePosition: Position.Right,
              targetPosition: Position.Left,
              draggable: editing,
              connectable: false,
              data: { label: device.display_name || device.name, kind: 'device', device, subtitle: 'Drag to place', draggable: editing, unsavedDevice: device }
            }))
        ]
      : [
          ...devices.map((device, index) => ({
            id: `device-${device.id}`,
            type: 'deviceNode',
            position: { x: snap(80 + (index % 3) * 260), y: snap(80 + Math.floor(index / 3) * 170) },
            sourcePosition: Position.Right,
            targetPosition: Position.Left,
            draggable: editing,
            connectable: editing,
            data: { label: device.display_name || device.name, kind: 'device', device, draggable: editing }
          })),
          ...subnets.map((subnet, index) => ({
            id: `subnet-${subnet.id}`,
            type: 'deviceNode',
            position: { x: snap(80 + (index % 2) * 320), y: snap(420 + Math.floor(index / 2) * 160) },
            sourcePosition: Position.Right,
            targetPosition: Position.Left,
            draggable: editing,
            connectable: editing,
            data: { label: subnet.name, kind: 'subnet', subnet, draggable: editing }
          }))
        ];
  }, [devices, editing, subnets, topology.nodes]);

  const initialEdges = useMemo<Edge[]>(
    () =>
      topology.links.map((link) => ({
        id: String(link.id),
        source: String(link.source_node_id),
        target: String(link.target_node_id),
        sourceHandle: 'out',
        targetHandle: 'in',
        label: link.label || undefined,
        style: { stroke: link.color || '#66727f', strokeWidth: 2.5, strokeDasharray: link.line_style === 'dotted' ? '2 7' : undefined, strokeLinecap: 'round' },
        labelStyle: { fill: '#20242a', fontWeight: 700 },
        labelBgStyle: { fill: '#ffffff', fillOpacity: 0.92 },
        className: 'topology-edge',
        data: { topologyLink: link }
      })),
    [topology.links]
  );

  const [nodes, setNodes, onNodesChange] = useNodesState(initialNodes);
  const [edges, setEdges, onEdgesChange] = useEdgesState(initialEdges);

  useEffect(() => {
    setNodes(initialNodes);
  }, [initialNodes, setNodes]);

  useEffect(() => {
    setEdges(initialEdges);
  }, [initialEdges, setEdges]);

  return (
    <main className="map-region">
      <div className="map-caption">
        <strong>Topology</strong>
        <span>{editing ? 'Drag nodes to move them. Drag from side handles to create wires. Click nodes or wires to edit them.' : 'View mode: click nodes or wires to inspect details. Use Edit mode to move nodes or create wires.'}</span>
      </div>
      <ReactFlow
        nodes={nodes}
        edges={edges}
        nodeTypes={nodeTypes}
        className={editing ? 'topology-flow topology-flow-editing' : 'topology-flow'}
        fitView
        nodesDraggable={editing}
        nodesConnectable={editing}
        panOnDrag={editing ? [1, 2] : [0, 1, 2]}
        selectionOnDrag={editing}
        panOnScroll={false}
        zoomOnScroll={true}
        zoomOnPinch={true}
        zoomOnDoubleClick={true}
        preventScrolling={true}
        snapToGrid={editing}
        snapGrid={[GRID_SIZE, GRID_SIZE]}
        connectionMode={ConnectionMode.Loose}
        connectionRadius={40}
        elementsSelectable
        selectNodesOnDrag={false}
        autoPanOnNodeDrag={false}
        autoPanOnConnect={false}
        nodeDragThreshold={1}
        paneClickDistance={3}
        nodeClickDistance={3}
        edgesFocusable
        edgesReconnectable={editing}
        onNodesChange={onNodesChange}
        onEdgesChange={onEdgesChange}
        onConnect={(connection) => {
          if (editing) onConnectNodes(connection);
        }}
        onEdgeClick={(_, edge) => {
          const topologyLink = edge.data?.topologyLink as TopologyLinkRecord | undefined;
          if (topologyLink) onSelectTopologyLink(topologyLink);
        }}
        onNodeClick={(_, node) => {
          const device = node.data.device as Device | undefined;
          const subnet = node.data.subnet as Subnet | undefined;
          if (device) onSelectDevice(device);
          else if (subnet) onSelectSubnet(subnet);
        }}
        onNodeDragStop={(_, node) => {
          const topologyId = node.data.topologyId as number | undefined;
          const unsavedDevice = node.data.unsavedDevice as Device | undefined;
          const snappedPosition = { x: snap(node.position.x), y: snap(node.position.y) };
          setNodes((current) =>
            current.map((currentNode) =>
              currentNode.id === node.id ? { ...currentNode, position: snappedPosition } : currentNode
            )
          );
          if (editing && topologyId) onMoveNode(topologyId, snappedPosition.x, snappedPosition.y);
          if (editing && !topologyId && unsavedDevice) onPlaceDevice(unsavedDevice, snappedPosition.x, snappedPosition.y);
        }}
      >
        <Background gap={GRID_SIZE} size={1.4} color="#c4ccd5" />
        <Controls />
      </ReactFlow>
      <CustomMiniMap nodes={nodes} edges={edges} />
    </main>
  );
}
