import { api, jsonRequest } from './client';
import type { Subnet, UnknownDevice } from '../types/device';
import type { TopologyPayload } from '../types/topology';

export const TopologyApi = {
  get: () => api<TopologyPayload>('/api/topology'),
  createNode: (payload: Record<string, unknown>) => api('/api/topology/nodes', jsonRequest('POST', payload)),
  patchNode: (id: number, payload: Record<string, unknown>) => api(`/api/topology/nodes/${id}`, jsonRequest('PATCH', payload)),
  deleteNode: (id: number) => api(`/api/topology/nodes/${id}`, jsonRequest('DELETE')),
  createLink: (payload: Record<string, unknown>) => api('/api/topology/links', jsonRequest('POST', payload)),
  patchLink: (id: number, payload: Record<string, unknown>) => api(`/api/topology/links/${id}`, jsonRequest('PATCH', payload)),
  deleteLink: (id: number) => api(`/api/topology/links/${id}`, jsonRequest('DELETE'))
};

export const SubnetsApi = {
  list: () => api<Subnet[]>('/api/subnets'),
  create: (payload: Partial<Subnet>) => api<Subnet>('/api/subnets', jsonRequest('POST', payload)),
  patch: (id: number, payload: Partial<Subnet>) => api<Subnet>(`/api/subnets/${id}`, jsonRequest('PATCH', payload))
};

export const UnknownApi = {
  list: () => api<UnknownDevice[]>('/api/unknown-devices'),
  ignore: (id: number) => api(`/api/unknown-devices/${id}/ignore`, jsonRequest('POST'))
};
