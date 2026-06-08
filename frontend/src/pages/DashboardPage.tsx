import { useCallback, useEffect, useMemo, useState, type PointerEvent as ReactPointerEvent } from 'react';
import { DevicesApi } from '../api/devices';
import { NetworkApi } from '../api/network';
import { SubnetsApi, TopologyApi, UnknownApi } from '../api/topology';
import { ArpTableDialog } from '../components/ArpTableDialog';
import { ConfirmDialog } from '../components/ConfirmDialog';
import { DeviceDrawer } from '../components/DeviceDrawer';
import { OperationLog } from '../components/OperationLog';
import { RediscoverDialog } from '../components/RediscoverDialog';
import { Sidebar } from '../components/Sidebar';
import { TopBar } from '../components/TopBar';
import { TopologyMap } from '../components/TopologyMap';
import { WireDrawer } from '../components/WireDrawer';
import type { Device, Subnet, UnknownDevice } from '../types/device';
import type { LastArpTable, NetworkAction, RediscoverRequest } from '../types/network';
import type { TopologyLinkRecord, TopologyPayload } from '../types/topology';
import { formatType } from '../utils/formatting';

type ConfirmMode = 'refresh-all' | null;

export function DashboardPage() {
  const [devices, setDevices] = useState<Device[]>([]);
  const [subnets, setSubnets] = useState<Subnet[]>([]);
  const [unknownDevices, setUnknownDevices] = useState<UnknownDevice[]>([]);
  const [topology, setTopology] = useState<TopologyPayload>({ nodes: [], links: [] });
  const [actions, setActions] = useState<NetworkAction[]>([]);
  const [selectedDevice, setSelectedDevice] = useState<Device | null>(null);
  const [selectedSubnet, setSelectedSubnet] = useState<Subnet | null>(null);
  const [selectedTopologyLink, setSelectedTopologyLink] = useState<TopologyLinkRecord | null>(null);
  const [query, setQuery] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [subnetFilter, setSubnetFilter] = useState('');
  const [typeFilter, setTypeFilter] = useState('');
  const [confirmMode, setConfirmMode] = useState<ConfirmMode>(null);
  const [rediscoverOpen, setRediscoverOpen] = useState(false);
  const [arpTable, setArpTable] = useState<LastArpTable | null>(null);
  const [topologyEditing, setTopologyEditing] = useState(false);
  const [leftWidth, setLeftWidth] = useState(285);
  const [rightWidth, setRightWidth] = useState(390);
  const [toast, setToast] = useState('');

  async function loadInventory() {
    const [deviceData, subnetData, topologyData, unknownData, actionData] = await Promise.all([
      DevicesApi.list(),
      SubnetsApi.list(),
      TopologyApi.get(),
      UnknownApi.list(),
      NetworkApi.actions()
    ]);
    setDevices(deviceData);
    setSubnets(subnetData);
    setTopology(topologyData);
    setUnknownDevices(unknownData);
    setActions(actionData);
    setSelectedDevice((current) => (current ? deviceData.find((device) => device.id === current.id) || null : null));
    setSelectedTopologyLink((current) => (current ? topologyData.links.find((link) => link.id === current.id) || null : null));
  }

  useEffect(() => {
    loadInventory().catch((error) => setToast(error.message));
  }, []);

  const filteredDevices = useMemo(() => {
    const needle = query.trim().toLowerCase();
    return devices.filter((device) => {
      const matchesQuery =
        !needle ||
        [device.name, device.display_name, device.device_type, device.vendor, device.model, device.location, device.owner]
          .filter(Boolean)
          .some((value) => String(value).toLowerCase().includes(needle));
      const matchesType = !typeFilter || formatType(device.device_type) === typeFilter;
      const matchesSubnet = !subnetFilter || device.interfaces.some((iface) => iface.expected_subnet === subnetFilter || iface.current_subnet === subnetFilter);
      const matchesStatus = !statusFilter || device.interfaces.some((iface) => iface.last_status === statusFilter);
      return matchesQuery && matchesType && matchesSubnet && matchesStatus;
    });
  }, [devices, query, statusFilter, subnetFilter, typeFilter]);

  const deviceTypes = useMemo(
    () => Array.from(new Set(devices.map((device) => (device.device_type ? formatType(device.device_type) : '')).filter(Boolean))) as string[],
    [devices]
  );

  async function createDevice() {
    const created = await DevicesApi.create({ name: 'New equipment', device_type: 'Device', maintenance_mode: false });
    await TopologyApi.createNode({
      node_type: 'device',
      device_id: created.id,
      label: created.display_name || created.name,
      x_position: 760 + (topology.nodes.length % 4) * 220,
      y_position: 420 + Math.floor(topology.nodes.length / 4) * 150,
      metadata_json: JSON.stringify({ subtitle: 'New equipment' })
    });
    await loadInventory();
    setSelectedDevice(created);
    setSelectedSubnet(null);
    setSelectedTopologyLink(null);
  }

  async function placeDevice(device: Device, x: number, y: number) {
    await TopologyApi.createNode({
      node_type: 'device',
      device_id: device.id,
      label: device.display_name || device.name,
      x_position: x,
      y_position: y,
      metadata_json: JSON.stringify({ subtitle: 'Placed equipment' })
    });
    setToast(`Placed ${device.display_name || device.name} on topology`);
    await loadInventory();
  }

  async function connectNodes(connection: { source: string | null; target: string | null }) {
    if (!connection.source || !connection.target) return;
    if (!/^\d+$/.test(connection.source) || !/^\d+$/.test(connection.target)) {
      setToast('Place new equipment on the topology before wiring it.');
      return;
    }
    if (connection.source === connection.target) return;
    await TopologyApi.createLink({
      source_node_id: Number(connection.source),
      target_node_id: Number(connection.target),
      label: null,
      color: '#66727f',
      line_style: 'solid'
    });
    setToast('Wire added');
    await loadInventory();
  }

  async function deleteDevice(device: Device) {
    try {
      await DevicesApi.remove(device.id);
      setSelectedDevice(null);
      setSelectedSubnet(null);
      setSelectedTopologyLink(null);
      setToast(`Deleted ${device.display_name || device.name}`);
      await loadInventory();
    } catch (error) {
      setToast(error instanceof Error ? error.message : 'Delete failed');
    }
  }

  const startLeftResize = useCallback((event: ReactPointerEvent<HTMLDivElement>) => {
    event.preventDefault();
    const startX = event.clientX;
    const startWidth = leftWidth;
    const onMove = (moveEvent: PointerEvent) => {
      setLeftWidth(Math.min(520, Math.max(220, startWidth + moveEvent.clientX - startX)));
    };
    const onUp = () => {
      window.removeEventListener('pointermove', onMove);
      window.removeEventListener('pointerup', onUp);
    };
    window.addEventListener('pointermove', onMove);
    window.addEventListener('pointerup', onUp);
  }, [leftWidth]);

  const startRightResize = useCallback((event: ReactPointerEvent<HTMLDivElement>) => {
    event.preventDefault();
    const startX = event.clientX;
    const startWidth = rightWidth;
    const onMove = (moveEvent: PointerEvent) => {
      setRightWidth(Math.min(620, Math.max(320, startWidth + startX - moveEvent.clientX)));
    };
    const onUp = () => {
      window.removeEventListener('pointermove', onMove);
      window.removeEventListener('pointerup', onUp);
    };
    window.addEventListener('pointermove', onMove);
    window.addEventListener('pointerup', onUp);
  }, [rightWidth]);

  async function runNetworkAction(action: 'ping' | 'refresh' | 'traceroute', interfaceId: number) {
    try {
      if (action === 'ping') {
        const result = await NetworkApi.ping(interfaceId);
        await loadInventory();
        return result.raw_output || `Ping result: ${result.status}`;
      }
      if (action === 'refresh') {
        await NetworkApi.refresh(interfaceId);
        await loadInventory();
        return;
      }
      const result = await NetworkApi.traceroute(interfaceId);
      await loadInventory();
      return result.raw_output;
    } catch (error) {
      const message = error instanceof Error ? error.message : 'Network action failed';
      setToast(message);
      return message;
    }
  }

  async function runRediscovery(payload: RediscoverRequest) {
    try {
      const result = await NetworkApi.rediscover(payload);
      const probeNote = result.probe_errors ? `; ${result.probe_errors} probe errors` : '';
      setToast(`Rediscovery matched ${result.matched} known MACs across ${result.subnets_scanned.length} enabled subnets${probeNote}`);
      setArpTable(await NetworkApi.lastArpTable());
      setRediscoverOpen(false);
      await loadInventory();
    } catch (error) {
      setToast(error instanceof Error ? error.message : 'Action failed');
    }
  }

  async function confirmAction() {
    const mode = confirmMode;
    setConfirmMode(null);
    try {
      if (mode === 'refresh-all') {
        const result = await NetworkApi.refreshAll();
        setToast(`Checked ${result.checked} saved IPs: ${result.online} online, ${result.offline} offline`);
      }
      await loadInventory();
    } catch (error) {
      setToast(error instanceof Error ? error.message : 'Action failed');
    }
  }

  async function clearOperationLog() {
    if (!window.confirm('Clear the operation log? This removes saved manual action history.')) return;
    await NetworkApi.clearActions();
    setActions([]);
    setToast('Operation log cleared');
  }

  async function showArpTable() {
    try {
      setArpTable(await NetworkApi.lastArpTable());
    } catch (error) {
      setToast(error instanceof Error ? error.message : 'Failed to load ARP table');
    }
  }

  return (
    <div className="app-shell">
      <TopBar
        query={query}
        statusFilter={statusFilter}
        subnetFilter={subnetFilter}
        typeFilter={typeFilter}
        subnets={subnets}
        deviceTypes={deviceTypes}
        onQuery={setQuery}
        onStatus={setStatusFilter}
        onSubnet={setSubnetFilter}
        onType={setTypeFilter}
        onRefreshAll={() => setConfirmMode('refresh-all')}
        onRediscover={() => setRediscoverOpen(true)}
        onShowArpTable={showArpTable}
        topologyEditing={topologyEditing}
        onToggleTopologyEditing={() => setTopologyEditing((current) => !current)}
      />
      <div className="workspace" style={{ gridTemplateColumns: `${leftWidth}px 7px minmax(0, 1fr) 7px ${rightWidth}px` }}>
        <Sidebar
          devices={filteredDevices}
          subnets={subnets}
          unknownDevices={unknownDevices}
          selectedDeviceId={selectedDevice?.id}
          onSelectDevice={(device) => {
            setSelectedDevice(device);
            setSelectedSubnet(null);
            setSelectedTopologyLink(null);
          }}
          onSelectSubnet={(subnet) => {
            setSelectedSubnet(subnet);
            setSelectedDevice(null);
            setSelectedTopologyLink(null);
          }}
          onCreateDevice={createDevice}
        />
        <div className="resize-handle" onPointerDown={startLeftResize} title="Resize device list" />
        <TopologyMap
          devices={filteredDevices}
          subnets={subnets}
          topology={topology}
          editing={topologyEditing}
          onSelectDevice={(device) => {
            setSelectedDevice(device);
            setSelectedSubnet(null);
            setSelectedTopologyLink(null);
          }}
          onSelectSubnet={(subnet) => {
            setSelectedSubnet(subnet);
            setSelectedDevice(null);
            setSelectedTopologyLink(null);
          }}
          onSelectTopologyLink={(link) => {
            setSelectedTopologyLink(link);
            setSelectedDevice(null);
            setSelectedSubnet(null);
          }}
          onMoveNode={async (nodeId, x, y) => {
            await TopologyApi.patchNode(nodeId, { x_position: x, y_position: y });
            await loadInventory();
          }}
          onPlaceDevice={placeDevice}
          onConnectNodes={connectNodes}
        />
        <div className="resize-handle" onPointerDown={startRightResize} title="Resize details drawer" />
        {selectedTopologyLink ? (
          <WireDrawer
            link={selectedTopologyLink}
            nodes={topology.nodes}
            onClose={() => setSelectedTopologyLink(null)}
            onChanged={loadInventory}
          />
        ) : (
          <DeviceDrawer
            device={selectedDevice}
            subnet={selectedSubnet}
            onClose={() => { setSelectedDevice(null); setSelectedSubnet(null); }}
            onChanged={loadInventory}
            onDeleteDevice={deleteDevice}
            onNetworkAction={runNetworkAction}
          />
        )}
      </div>
      <OperationLog actions={actions} onClear={clearOperationLog} />
      {toast ? (
        <div className="toast" onAnimationEnd={() => setToast('')}>
          {toast}
        </div>
      ) : null}
      {confirmMode === 'refresh-all' ? (
        <ConfirmDialog
          title="Refresh all known devices"
          body="This will ping saved IP addresses for known equipment only. It will not scan subnets or search for unknown devices."
          confirmLabel="Refresh all"
          onCancel={() => setConfirmMode(null)}
          onConfirm={confirmAction}
        />
      ) : null}
      {rediscoverOpen ? <RediscoverDialog subnets={subnets} onCancel={() => setRediscoverOpen(false)} onConfirm={runRediscovery} /> : null}
      {arpTable ? <ArpTableDialog table={arpTable} onClose={() => setArpTable(null)} /> : null}
    </div>
  );
}
