export interface FoundationStatus {
  application: 'Black Tiger Martial Arts Tracker';
  version: string;
  status: 'ready';
}

export async function getStatus(signal: AbortSignal): Promise<FoundationStatus> {
  const response = await fetch('/api/v1/status', { signal, cache: 'no-store', credentials: 'same-origin' });
  if (!response.ok) throw new Error('Unavailable');
  const value: unknown = await response.json();
  if (typeof value !== 'object' || value === null ||
      !('application' in value) || value.application !== 'Black Tiger Martial Arts Tracker' ||
      !('status' in value) || value.status !== 'ready' ||
      !('version' in value) || typeof value.version !== 'string' ||
      value.version.length < 1 || value.version.length > 80) {
    throw new Error('Unavailable');
  }
  return { application: value.application, version: value.version, status: value.status };
}
