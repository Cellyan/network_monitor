import { api, jsonRequest } from './client';
import type { LastArpTable, NetworkAction, PingResult, RediscoverRequest, RediscoverResult, RefreshAllResult } from '../types/network';

export const NetworkApi = {
  actions: () => api<NetworkAction[]>('/api/network/actions'),
  clearActions: () => api('/api/network/actions', jsonRequest('DELETE')),
  ping: (interfaceId: number) => api<PingResult>(`/api/interfaces/${interfaceId}/ping`, jsonRequest('POST')),
  refresh: (interfaceId: number) => api(`/api/interfaces/${interfaceId}/refresh`, jsonRequest('POST')),
  traceroute: (interfaceId: number) => api<{ raw_output: string; status: string }>(`/api/interfaces/${interfaceId}/traceroute`, jsonRequest('POST')),
  refreshAll: () => api<RefreshAllResult>('/api/network/refresh-all', jsonRequest('POST', { include_maintenance: false })),
  rediscover: (payload: RediscoverRequest) => api<RediscoverResult>('/api/network/rediscover-ips', jsonRequest('POST', payload)),
  lastArpTable: () => api<LastArpTable>('/api/network/last-arp-table')
};
