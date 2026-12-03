export type DeviceStatus = 'online' | 'offline'
export type DeviceType = 'router' | 'switch' | 'server'

export interface Device {
  device_id: string
  name: string
  device_type: DeviceType
  ip_address: string
  status: DeviceStatus
}

export interface DeviceFilters {
  search?: string
  status?: DeviceStatus
  device_type?: DeviceType
}

export type DeviceCreate = Omit<Device, 'status'> & {
  status?: DeviceStatus
}

async function readResponse<T>(response: Response): Promise<T> {
  const body: unknown = await response.json().catch(() => null)
  if (!response.ok) {
    if (typeof body === 'object' && body !== null && 'detail' in body) {
      const detail = body.detail
      if (typeof detail === 'string') throw new Error(detail)
      if (Array.isArray(detail)) {
        const messages = detail
          .map((item) =>
            typeof item === 'object' && item !== null && 'msg' in item
              ? String(item.msg)
              : '',
          )
          .filter(Boolean)
        if (messages.length > 0) throw new Error(messages.join('. '))
      }
    }
    throw new Error(`Request failed with status ${response.status}`)
  }
  return body as T
}

export async function getDevices(
  filters: DeviceFilters = {},
  signal?: AbortSignal,
): Promise<Device[]> {
  const query = new URLSearchParams()
  if (filters.search?.trim()) query.set('search', filters.search.trim())
  if (filters.status) query.set('status', filters.status)
  if (filters.device_type) query.set('device_type', filters.device_type)

  const suffix = query.size > 0 ? `?${query.toString()}` : ''
  const response = await fetch(`/devices${suffix}`, {
    headers: { Accept: 'application/json' },
    signal,
  })
  return readResponse<Device[]>(response)
}

export async function registerDevice(device: DeviceCreate): Promise<Device> {
  const response = await fetch('/devices', {
    method: 'POST',
    headers: {
      Accept: 'application/json',
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(device),
  })
  return readResponse<Device>(response)
}