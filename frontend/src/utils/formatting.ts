export function formatDate(value?: string | null): string {
  if (!value) return 'Not checked';
  return new Intl.DateTimeFormat(undefined, {
    dateStyle: 'medium',
    timeStyle: 'short'
  }).format(new Date(value));
}

export function firstIp(interfaces: { current_ip?: string | null }[]): string {
  return interfaces.find((iface) => iface.current_ip)?.current_ip || 'No current IP';
}

export function formatType(value?: string | null): string {
  if (!value) return 'Equipment';
  return value
    .split(/([\s/_-]+)/)
    .map((part) => (/^[a-z]/i.test(part) ? part.charAt(0).toUpperCase() + part.slice(1) : part))
    .join('');
}
