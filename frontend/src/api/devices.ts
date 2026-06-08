import { api, jsonRequest } from './client';
import type { Comment, Device, DevicePort, NetworkInterface } from '../types/device';

export const DevicesApi = {
  list: () => api<Device[]>('/api/devices'),
  create: (payload: Partial<Device>) => api<Device>('/api/devices', jsonRequest('POST', payload)),
  patch: (id: number, payload: Partial<Device>) => api<Device>(`/api/devices/${id}`, jsonRequest('PATCH', payload)),
  remove: (id: number) => api(`/api/devices/${id}`, jsonRequest('DELETE')),
  addInterface: (deviceId: number, payload: Partial<NetworkInterface>) =>
    api<NetworkInterface>(`/api/devices/${deviceId}/interfaces`, jsonRequest('POST', payload)),
  patchInterface: (id: number, payload: Partial<NetworkInterface>) =>
    api<NetworkInterface>(`/api/interfaces/${id}`, jsonRequest('PATCH', payload)),
  deleteInterface: (id: number) => api(`/api/interfaces/${id}`, jsonRequest('DELETE')),
  configurePorts: (deviceId: number, payload: { port_count: number; port_columns: number }) =>
    api<Device>(`/api/devices/${deviceId}/ports/layout`, jsonRequest('PUT', payload)),
  patchPort: (deviceId: number, portId: number, payload: Partial<DevicePort>) =>
    api<DevicePort>(`/api/devices/${deviceId}/ports/${portId}`, jsonRequest('PATCH', payload)),
  comments: (deviceId: number) => api<Comment[]>(`/api/devices/${deviceId}/comments`),
  addComment: (deviceId: number, body: string) =>
    api<Comment>(`/api/devices/${deviceId}/comments`, jsonRequest('POST', { author: 'local-admin', body })),
  uploadPhoto: (deviceId: number, file: File) => {
    const formData = new FormData();
    formData.append('photo', file);
    return api<Device>(`/api/devices/${deviceId}/photo`, { method: 'POST', body: formData });
  }
};
