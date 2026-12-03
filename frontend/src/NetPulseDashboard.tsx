import { useEffect, useState, type FormEvent, type KeyboardEvent } from 'react'
import {
  getDevices,
  registerDevice,
  type Device,
  type DeviceCreate,
  type DeviceStatus,
  type DeviceType,
} from './api'
import './NetPulseDashboard.css'

const emptyDevice: DeviceCreate = {
  device_id: '',
  name: '',
  device_type: 'router',
  ip_address: '',
  status: 'online',
}

function errorMessage(error: unknown): string {
  return error instanceof Error ? error.message : 'An unexpected error occurred.'
}

function isIPv4(value: string): boolean {
  const octets = value.split('.')
  return octets.length === 4 && octets.every((octet) => {
    if (!/^[0-9]{1,3}$/.test(octet)) return false
    const number = Number(octet)
    return number >= 0 && number <= 255
  })
}

export default function NetPulseDashboard() {
  const [allDevices, setAllDevices] = useState<Device[]>([])
  const [visibleDevices, setVisibleDevices] = useState<Device[]>([])
  const [search, setSearch] = useState('')
  const [settledSearch, setSettledSearch] = useState('')
  const [statusFilter, setStatusFilter] = useState<DeviceStatus | ''>('')
  const [typeFilter, setTypeFilter] = useState<DeviceType | ''>('')
  const [refreshKey, setRefreshKey] = useState(0)
  const [summaryLoading, setSummaryLoading] = useState(true)
  const [devicesLoading, setDevicesLoading] = useState(true)
  const [summaryError, setSummaryError] = useState('')
  const [devicesError, setDevicesError] = useState('')
  const [formOpen, setFormOpen] = useState(false)
  const [form, setForm] = useState<DeviceCreate>(emptyDevice)
  const [formError, setFormError] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [notice, setNotice] = useState('')

  useEffect(() => {
    const timer = window.setTimeout(() => setSettledSearch(search.trim()), 250)
    return () => window.clearTimeout(timer)
  }, [search])

  useEffect(() => {
    const controller = new AbortController()
    setSummaryLoading(true)
    setSummaryError('')

    getDevices({}, controller.signal)
      .then(setAllDevices)
      .catch((error: unknown) => {
        if (!controller.signal.aborted) setSummaryError(errorMessage(error))
      })
      .finally(() => {
        if (!controller.signal.aborted) setSummaryLoading(false)
      })

    return () => controller.abort()
  }, [refreshKey])

  useEffect(() => {
    const controller = new AbortController()
    setDevicesLoading(true)
    setDevicesError('')

    getDevices(
      {
        search: settledSearch,
        status: statusFilter || undefined,
        device_type: typeFilter || undefined,
      },
      controller.signal,
    )
      .then(setVisibleDevices)
      .catch((error: unknown) => {
        if (!controller.signal.aborted) setDevicesError(errorMessage(error))
      })
      .finally(() => {
        if (!controller.signal.aborted) setDevicesLoading(false)
      })

    return () => controller.abort()
  }, [settledSearch, statusFilter, typeFilter, refreshKey])

  const onlineCount = allDevices.filter((device) => device.status === 'online').length
  const offlineCount = allDevices.filter((device) => device.status === 'offline').length
  const filtersActive = Boolean(search.trim() || statusFilter || typeFilter)

  function clearFilters() {
    setSearch('')
    setSettledSearch('')
    setStatusFilter('')
    setTypeFilter('')
  }

  function closeForm() {
    if (!submitting) setFormOpen(false)
  }

  function handleDialogKeyDown(event: KeyboardEvent<HTMLElement>) {
    if (event.key === 'Escape' && !submitting) setFormOpen(false)
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setFormError('')
    setNotice('')

    const normalized: DeviceCreate = {
      ...form,
      device_id: form.device_id.trim(),
      name: form.name.trim(),
      ip_address: form.ip_address.trim(),
    }
    if (!normalized.device_id || !normalized.name || !normalized.ip_address) {
      setFormError('Complete every required field before registering the device.')
      return
    }
    if (!isIPv4(normalized.ip_address)) {
      setFormError('Enter a valid IPv4 address, for example 192.168.1.10.')
      return
    }

    setSubmitting(true)
    try {
      const created = await registerDevice(normalized)
      setFormOpen(false)
      setForm(emptyDevice)
      setNotice(`${created.name} was registered successfully.`)
      setRefreshKey((key) => key + 1)
    } catch (error) {
      setFormError(errorMessage(error))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="app-shell">
      <header className="topbar">
        <a className="brand" href="#main" aria-label="NetPulse device inventory">
          <span className="brand-mark" aria-hidden="true">NP</span>
          <span className="brand-copy">
            <strong>NETPULSE</strong>
            <span>NETWORK OPERATIONS</span>
          </span>
        </a>
        <div className="connection-state">
          <span className="connection-dot" aria-hidden="true" />
          <span>API CONNECTED</span>
        </div>
      </header>

      <main id="main" className="workspace">
        <section className="page-heading" aria-labelledby="page-title">
          <div>
            <p className="eyebrow">INVENTORY / LIVE VIEW</p>
            <h1 id="page-title">Device inventory</h1>
            <p className="page-subtitle">Network assets and current operational status</p>
          </div>
          <div className="heading-actions">
            <button
              className="button button-secondary"
              type="button"
              onClick={() => setRefreshKey((key) => key + 1)}
              disabled={summaryLoading || devicesLoading}
            >
              <span aria-hidden="true">↻</span> Refresh
            </button>
            <button
              className="button button-primary"
              type="button"
              onClick={() => {
                setFormError('')
                setNotice('')
                setFormOpen(true)
              }}
            >
              <span aria-hidden="true">+</span> Add device
            </button>
          </div>
        </section>

        {notice && <p className="notice" role="status">{notice}</p>}
        {summaryError && (
          <div className="alert alert-error" role="alert">
            <span>{summaryError}</span>
            <button type="button" onClick={() => setRefreshKey((key) => key + 1)}>Retry</button>
          </div>
        )}

        <section className="metrics" aria-label="Full inventory summary">
          <article className="metric metric-total">
            <div className="metric-heading"><span>Total devices</span><span className="metric-symbol" aria-hidden="true">▤</span></div>
            <strong>{summaryLoading ? '—' : allDevices.length}</strong>
            <span className="metric-foot">Registered inventory</span>
          </article>
          <article className="metric metric-online">
            <div className="metric-heading"><span>Online</span><span className="metric-symbol" aria-hidden="true">●</span></div>
            <strong>{summaryLoading ? '—' : onlineCount}</strong>
            <span className="metric-foot">Operational devices</span>
          </article>
          <article className="metric metric-offline">
            <div className="metric-heading"><span>Offline</span><span className="metric-symbol" aria-hidden="true">◌</span></div>
            <strong>{summaryLoading ? '—' : offlineCount}</strong>
            <span className="metric-foot">Require attention</span>
          </article>
        </section>

        <section className="inventory-panel" aria-labelledby="inventory-title">
          <div className="inventory-heading">
            <div>
              <h2 id="inventory-title">All devices</h2>
              <p>Inventory records from the NetPulse API</p>
            </div>
            <span className="record-count" aria-live="polite">
              {devicesLoading ? 'Loading…' : `${visibleDevices.length} shown`}
            </span>
          </div>

          <div className="filters" aria-label="Device search and filters">
            <label className="search-field">
              <span className="field-label">Search devices</span>
              <span className="search-control">
                <span aria-hidden="true">⌕</span>
                <input
                  type="search"
                  placeholder="Name, ID or IP address"
                  value={search}
                  onChange={(event) => setSearch(event.target.value)}
                />
              </span>
            </label>
            <label>
              <span className="field-label">Status</span>
              <select value={statusFilter} onChange={(event) => setStatusFilter(event.target.value as DeviceStatus | '')}>
                <option value="">All statuses</option>
                <option value="online">Online</option>
                <option value="offline">Offline</option>
              </select>
            </label>
            <label>
              <span className="field-label">Device type</span>
              <select value={typeFilter} onChange={(event) => setTypeFilter(event.target.value as DeviceType | '')}>
                <option value="">All types</option>
                <option value="router">Router</option>
                <option value="switch">Switch</option>
                <option value="server">Server</option>
              </select>
            </label>
            <button className="clear-button" type="button" onClick={clearFilters} disabled={!filtersActive}>
              Clear filters
            </button>
          </div>

          {devicesError && <p className="alert alert-error" role="alert">{devicesError}</p>}
          {devicesLoading ? (
            <div className="table-state" role="status">Loading device inventory…</div>
          ) : devicesError ? null : visibleDevices.length === 0 ? (
            <div className="table-state empty-state">
              <strong>{allDevices.length === 0 ? 'No devices registered' : 'No matching devices'}</strong>
              <span>{allDevices.length === 0 ? 'Register a device to populate the inventory.' : 'Adjust or clear the selected search and filters.'}</span>
            </div>
          ) : (
            <div className="table-scroll">
              <table>
                <thead>
                  <tr>
                    <th scope="col">Device ID</th>
                    <th scope="col">Name</th>
                    <th scope="col">Type</th>
                    <th scope="col">IP address</th>
                    <th scope="col">Status</th>
                  </tr>
                </thead>
                <tbody>
                  {visibleDevices.map((device) => (
                    <tr key={device.device_id}>
                      <td className="device-id">{device.device_id}</td>
                      <td className="device-name">{device.name}</td>
                      <td><span className={`type-label type-${device.device_type}`}>{device.device_type}</span></td>
                      <td className="ip-address">{device.ip_address}</td>
                      <td>
                        <span className={`status-label status-${device.status}`}>
                          <span className="status-dot" aria-hidden="true" />
                          {device.status}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
          {!devicesLoading && !devicesError && filtersActive && (
            <p className="filter-context">Filtered results · summary cards show the full inventory</p>
          )}
        </section>
        <footer className="page-footer">
          <span>NETPULSE / DEVICE OPERATIONS</span>
          <span>Live data · SQLite</span>
        </footer>
      </main>

      {formOpen && (
        <div
          className="modal-backdrop"
          onMouseDown={(event) => {
            if (event.target === event.currentTarget) closeForm()
          }}
        >
          <section className="device-dialog" role="dialog" aria-modal="true" aria-labelledby="dialog-title" onKeyDown={handleDialogKeyDown}>
            <div className="dialog-heading">
              <div>
                <p className="eyebrow">NEW RECORD</p>
                <h2 id="dialog-title">Add device</h2>
              </div>
              <button className="dialog-close" type="button" aria-label="Close form" onClick={closeForm} disabled={submitting}>×</button>
            </div>
            <form onSubmit={handleSubmit}>
              <label>
                <span>Device ID <span className="required-mark">*</span></span>
                <input required value={form.device_id} onChange={(event) => setForm({ ...form, device_id: event.target.value })} autoFocus />
              </label>
              <label>
                <span>Device name <span className="required-mark">*</span></span>
                <input required value={form.name} onChange={(event) => setForm({ ...form, name: event.target.value })} />
              </label>
              <div className="form-row">
                <label>
                  <span>Device type <span className="required-mark">*</span></span>
                  <select value={form.device_type} onChange={(event) => setForm({ ...form, device_type: event.target.value as DeviceType })}>
                    <option value="router">Router</option>
                    <option value="switch">Switch</option>
                    <option value="server">Server</option>
                  </select>
                </label>
                <label>
                  <span>Status</span>
                  <select value={form.status ?? 'online'} onChange={(event) => setForm({ ...form, status: event.target.value as DeviceStatus })}>
                    <option value="online">Online</option>
                    <option value="offline">Offline</option>
                  </select>
                </label>
              </div>
              <label>
                <span>IPv4 address <span className="required-mark">*</span></span>
                <input required inputMode="decimal" title="Enter a valid IPv4 address" placeholder="192.168.1.10" value={form.ip_address} onChange={(event) => setForm({ ...form, ip_address: event.target.value })} />
              </label>
              {formError && <p className="form-error" role="alert">{formError}</p>}
              <div className="dialog-actions">
                <button className="button button-secondary" type="button" onClick={closeForm} disabled={submitting}>Cancel</button>
                <button className="button button-primary" type="submit" disabled={submitting}>
                  {submitting ? 'Registering…' : 'Register device'}
                </button>
              </div>
            </form>
          </section>
        </div>
      )}
    </div>
  )
}