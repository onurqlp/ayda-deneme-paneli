import React, { useCallback, useEffect, useMemo, useState } from 'react'

const STATUS_META = {
  kuyrukta: { label: 'Kuyrukta', tone: 'blue' },
  tuttu: { label: 'Tutan', tone: 'green' },
  bitti: { label: 'Bitti', tone: 'gray' },
  birakildi: { label: 'Bırakıldı', tone: 'yellow' },
}

const STATUS_KEYS = ['kuyrukta', 'tuttu', 'bitti', 'birakildi']

const SUMMARY_CARDS = [
  { key: 'total', label: 'Toplam', tone: 'accent' },
  { key: 'kuyrukta', label: 'Kuyrukta', tone: 'blue' },
  { key: 'tuttu', label: 'Tutan', tone: 'green' },
  { key: 'bitti', label: 'Bitti', tone: 'gray' },
  { key: 'birakildi', label: 'Bırakıldı', tone: 'yellow' },
]

const SORT_OPTIONS = [
  { value: 'default', label: 'Önerilen sıra' },
  { value: 'firstViews', label: 'İlk izlenme · çoktan aza' },
  { value: 'lastViews', label: 'Son izlenme · çoktan aza' },
  { value: 'dueAt', label: 'Kuyruk tarihi · yakından uzağa' },
  { value: 'lastChecked', label: 'Son kontrol · yeniden eskiye' },
]

const numberFormatter = new Intl.NumberFormat('tr-TR')
const dateFormatter = new Intl.DateTimeFormat('tr-TR', {
  day: '2-digit',
  month: 'short',
  year: 'numeric',
})
const dateTimeFormatter = new Intl.DateTimeFormat('tr-TR', {
  day: '2-digit',
  month: 'short',
  year: 'numeric',
  hour: '2-digit',
  minute: '2-digit',
})

function asFiniteNumber(value) {
  if (value === null || value === undefined || value === '') return null
  const parsed = typeof value === 'number' ? value : Number(value)
  return Number.isFinite(parsed) ? parsed : null
}

function asTimestamp(value) {
  if (!value) return null
  const timestamp = Date.parse(value)
  return Number.isFinite(timestamp) ? timestamp : null
}

function formatViews(value) {
  const number = asFiniteNumber(value)
  return number === null ? '—' : numberFormatter.format(number)
}

function formatDate(value) {
  const timestamp = asTimestamp(value)
  return timestamp === null ? '—' : dateFormatter.format(timestamp)
}

function formatDateTime(value) {
  const timestamp = asTimestamp(value)
  return timestamp === null ? '—' : dateTimeFormatter.format(timestamp)
}

function average(values) {
  if (!values.length) return null
  return values.reduce((total, value) => total + value, 0) / values.length
}

function normalizeText(value) {
  return String(value ?? '').toLocaleLowerCase('tr-TR')
}

function deriveSummary(items) {
  const result = { total: items.length, kuyrukta: 0, tuttu: 0, bitti: 0, birakildi: 0 }

  items.forEach((item) => {
    if (STATUS_KEYS.includes(item.status)) result[item.status] += 1
  })

  return result
}

function resolveSummary(data, items) {
  const derived = deriveSummary(items)
  const incoming = data?.summary

  if (!incoming || typeof incoming !== 'object') return derived

  const pick = (key) => {
    const value = asFiniteNumber(incoming[key])
    return value === null ? derived[key] : Math.max(0, Math.round(value))
  }

  return {
    total: pick('total'),
    kuyrukta: pick('kuyrukta'),
    tuttu: pick('tuttu'),
    bitti: pick('bitti'),
    birakildi: pick('birakildi'),
  }
}

function compareNullable(a, b, direction) {
  if (a === null && b === null) return 0
  if (a === null) return 1
  if (b === null) return -1
  return direction === 'asc' ? a - b : b - a
}

function sortItems(items, sortKey) {
  if (sortKey === 'default') return items

  const sorted = [...items]

  sorted.sort((a, b) => {
    if (sortKey === 'firstViews') {
      return compareNullable(asFiniteNumber(a.firstViews), asFiniteNumber(b.firstViews), 'desc')
    }
    if (sortKey === 'lastViews') {
      return compareNullable(asFiniteNumber(a.lastViews), asFiniteNumber(b.lastViews), 'desc')
    }
    if (sortKey === 'dueAt') {
      return compareNullable(asTimestamp(a.dueAt), asTimestamp(b.dueAt), 'asc')
    }
    if (sortKey === 'lastChecked') {
      return compareNullable(asTimestamp(a.lastChecked), asTimestamp(b.lastChecked), 'desc')
    }
    return 0
  })

  return sorted
}

function SearchIcon() {
  return (
    <svg className="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" aria-hidden="true">
      <circle cx="11" cy="11" r="6.5" />
      <path d="m16 16 4 4" />
    </svg>
  )
}

function ClockIcon() {
  return (
    <svg className="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <circle cx="12" cy="12" r="8.5" />
      <path d="M12 7.5V12l3 2" />
    </svg>
  )
}

function RefreshIcon() {
  return (
    <svg className="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d="M20 11a8 8 0 0 0-14.9-4M4 13a8 8 0 0 0 14.9 4" />
      <path d="M20 4v7h-7M4 20v-7h7" />
    </svg>
  )
}

function ExternalIcon() {
  return (
    <svg className="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d="M14 5h5v5M19 5l-8 8" />
      <path d="M18 13v4a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h4" />
    </svg>
  )
}

function SortIcon() {
  return (
    <svg className="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d="M8 6h12M8 12h9M8 18h6" />
      <path d="M4 5v14m0 0-2.5-2.5M4 19l2.5-2.5" />
    </svg>
  )
}

function ChevronDownIcon() {
  return (
    <svg className="icon chevron" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d="m6 9 6 6 6-6" />
    </svg>
  )
}

function CloseIcon() {
  return (
    <svg className="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" aria-hidden="true">
      <path d="m6 6 12 12M18 6 6 18" />
    </svg>
  )
}

function InboxIcon() {
  return (
    <svg className="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d="M4 13.5 6.4 6.8a2 2 0 0 1 1.9-1.3h7.4a2 2 0 0 1 1.9 1.3L20 13.5" />
      <path d="M4 13.5h4l1.2 2.2h5.6L16 13.5h4v3.7a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2z" />
    </svg>
  )
}

function SummaryCards({ summary }) {
  return (
    <section className="summary-grid" aria-label="Deneme özeti">
      {SUMMARY_CARDS.map((card) => (
        <article key={card.key} className={`summary-card summary-card--${card.tone}`}>
          <div className="summary-top">
            <span className="summary-label">{card.label}</span>
            <span className="summary-dot" aria-hidden="true" />
          </div>
          <strong className="summary-number">{numberFormatter.format(summary[card.key] ?? 0)}</strong>
        </article>
      ))}
    </section>
  )
}

function CadenceBar({ cadence }) {
  if (!cadence) return null
  const target = asFiniteNumber(cadence.dailyTarget)
  const sent = asFiniteNumber(cadence.todaySent) ?? 0
  const interval = asFiniteNumber(cadence.intervalMinutes)
  const startHour = asFiniteNumber(cadence.startHour)
  const ratio = target ? Math.min(100, (sent / target) * 100) : 0

  return (
    <section className="cadence-bar" aria-label="Günlük paylaşım ritmi">
      <div className="cadence-info">
        <span className="cadence-dot" aria-hidden="true" />
        <span className="cadence-text">
          Bugün paylaşılan deneme: <strong>{numberFormatter.format(sent)}</strong>
          {target ? <> / {numberFormatter.format(target)}</> : null}
          {interval ? <span className="cadence-muted"> · her {interval} dakikada bir</span> : null}
          {startHour !== null ? <span className="cadence-muted"> · {String(startHour).padStart(2, '0')}:00'de başlar</span> : null}
        </span>
      </div>
      {target ? (
        <div className="cadence-track" aria-hidden="true">
          <span className="cadence-fill" style={{ width: `${ratio}%` }} />
        </div>
      ) : null}
    </section>
  )
}

function CompareRow({ label, value, scale, tone }) {
  const width =
    value === null || scale <= 0
      ? 0
      : Math.min(100, Math.max(value > 0 ? 2 : 0, (value / scale) * 100))
  const roundedValue = value === null ? null : Math.round(value)

  return (
    <div className="compare-row">
      <span className="compare-label">{label}</span>
      <div
        className="compare-track"
        role="img"
        aria-label={`${label}: ${roundedValue === null ? 'veri yok' : `ortalama ${formatViews(roundedValue)} izlenme`}`}
      >
        <span className={`compare-fill compare-fill--${tone}`} style={{ width: `${width}%` }} />
      </div>
      <span className="compare-value">{formatViews(roundedValue)}</span>
    </div>
  )
}

function ComparisonCard({ items }) {
  const attemptItems = items.filter((item) => (asFiniteNumber(item.attemptCount) ?? 0) >= 2)
  const firstAverage = average(
    attemptItems.map((item) => asFiniteNumber(item.firstViews)).filter((value) => value !== null),
  )
  const lastAverage = average(
    attemptItems.map((item) => asFiniteNumber(item.lastViews)).filter((value) => value !== null),
  )
  const hasComparison = firstAverage !== null || lastAverage !== null
  const scale = Math.max(firstAverage ?? 0, lastAverage ?? 0, 1)

  return (
    <section className="comparison-card" aria-labelledby="comparison-title">
      <div className="section-heading">
        <div>
          <p className="section-kicker">2+ deneme</p>
          <h2 id="comparison-title">Deneme karşılaştırması</h2>
          <p className="section-description">İlk ve son denemedeki ortalama izlenme.</p>
        </div>
        <span className="sample-pill">{attemptItems.length} video</span>
      </div>

      {hasComparison ? (
        <div className="comparison-bars">
          <CompareRow label="İlk deneme" value={firstAverage} scale={scale} tone="first" />
          <CompareRow label="Son deneme" value={lastAverage} scale={scale} tone="last" />
        </div>
      ) : (
        <p className="comparison-empty">
          En az iki kez denenmiş videoların izlenme verisi henüz yok.
        </p>
      )}

      <p className="comparison-note">
        Ortalamalar, iki veya daha fazla denemesi olan videolardan hesaplanır.
      </p>
    </section>
  )
}

function AttemptMeter({ count, max }) {
  const safeCount = Math.max(0, Math.round(asFiniteNumber(count) ?? 0))
  const safeMax = Math.max(1, Math.round(asFiniteNumber(max) ?? 2))
  const pipTotal = Math.min(safeMax, 5)

  return (
    <span className="attempt-cell">
      <span className="attempt-pips" aria-hidden="true">
        {Array.from({ length: pipTotal }, (_, index) => (
          <span
            key={index}
            className={`attempt-pip${index < Math.min(safeCount, pipTotal) ? ' attempt-pip--filled' : ''}`}
          />
        ))}
      </span>
      <span className="attempt-label">
        {safeCount}/{safeMax}
      </span>
    </span>
  )
}

function EmptyState({ title, message, actionLabel, onAction, tone = 'neutral' }) {
  return (
    <div className={`empty-state empty-state--${tone}`}>
      <div className="empty-icon">
        <InboxIcon />
      </div>
      <h3>{title}</h3>
      <p>{message}</p>
      {actionLabel && onAction ? (
        <button type="button" className="button-secondary" onClick={onAction}>
          {actionLabel}
        </button>
      ) : null}
    </div>
  )
}

function LoadingState() {
  return (
    <div className="loading-state" role="status" aria-live="polite">
      <span className="spinner" aria-hidden="true" />
      <p>Panel verisi yükleniyor…</p>
    </div>
  )
}

function ErrorState({ detail, onRetry }) {
  return (
    <div className="state-panel">
      <EmptyState
        tone="danger"
        title="Veriye ulaşılamadı"
        message="Panel verisi okunamadı. public/panel_data.json dosyasının var olduğundan ve geçerli JSON içerdiğinden emin ol."
        actionLabel="Tekrar dene"
        onAction={onRetry}
      />
      {detail ? (
        <p className="error-detail">
          Teknik ayrıntı: <code>{detail}</code>
        </p>
      ) : null}
    </div>
  )
}

export default function App() {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [statusFilter, setStatusFilter] = useState('all')
  const [query, setQuery] = useState('')
  const [sortKey, setSortKey] = useState('default')

  const loadData = useCallback(async () => {
    setLoading(true)
    setError('')

    try {
      const response = await fetch('/panel_data.json', { cache: 'no-store' })
      if (!response.ok) throw new Error(`panel_data.json isteği başarısız (HTTP ${response.status})`)

      const payload = await response.json()
      if (!payload || typeof payload !== 'object' || !Array.isArray(payload.items)) {
        throw new Error('Beklenen veri şeması bulunamadı: "items" dizisi eksik.')
      }

      setData(payload)
    } catch (loadError) {
      setData(null)
      setError(loadError instanceof Error ? loadError.message : 'Bilinmeyen bir hata oluştu.')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    loadData()
  }, [loadData])

  const items = useMemo(() => (Array.isArray(data?.items) ? data.items : []), [data])
  const summary = useMemo(() => resolveSummary(data, items), [data, items])

  const statusCounts = useMemo(() => {
    const counts = { all: items.length }
    STATUS_KEYS.forEach((key) => {
      counts[key] = 0
    })
    items.forEach((item) => {
      if (STATUS_KEYS.includes(item.status)) counts[item.status] += 1
    })
    return counts
  }, [items])

  const visibleItems = useMemo(() => {
    const needle = normalizeText(query.trim())
    const filtered = items.filter((item) => {
      const matchesStatus = statusFilter === 'all' || item.status === statusFilter
      const matchesQuery = !needle || normalizeText(item.headline).includes(needle)
      return matchesStatus && matchesQuery
    })

    return sortItems(filtered, sortKey)
  }, [items, query, sortKey, statusFilter])

  const maxAttempts = Math.max(1, Math.round(asFiniteNumber(data?.settings?.maxAttempts) ?? 2))
  const updatedAtLabel = data?.updatedAt ? formatDateTime(data.updatedAt) : 'Bilinmiyor'

  return (
    <div className="app">
      <a className="skip-link" href="#panel-content">
        İçeriğe geç
      </a>

      <main id="panel-content" className="app-shell">
        <header className="topbar">
          <div className="hero-copy">
            <div className="brand-line">
              <span className="brand-mark" aria-hidden="true">
                A
              </span>
              <span className="eyebrow">AYDA · İçerik operasyonu</span>
            </div>
            <h1>
              AYDA <span>Deneme Döngüsü</span>
            </h1>
            <p className="subtitle">
              Her Reel'in ilk denemesi, ikinci şansı ve kuyruk tarihi tek ekranda.
            </p>
          </div>

          <div className="header-meta">
            <div className="updated-pill">
              <ClockIcon />
              <span className="updated-label">Son güncelleme</span>
              <strong>{updatedAtLabel}</strong>
            </div>
            <button
              type="button"
              className="icon-button"
              onClick={loadData}
              disabled={loading}
              aria-label="Verileri yenile"
              title="Verileri yenile"
            >
              <RefreshIcon />
            </button>
          </div>
        </header>

        {loading ? (
          <LoadingState />
        ) : error ? (
          <ErrorState detail={error} onRetry={loadData} />
        ) : (
          <div className="dashboard">
            <SummaryCards summary={summary} />
            <CadenceBar cadence={data?.cadence} />
            <ComparisonCard items={items} />

            <section className="list-panel" aria-labelledby="list-title">
              <div className="list-toolbar">
                <div className="toolbar-heading">
                  <div>
                    <p className="section-kicker">Reel takibi</p>
                    <h2 id="list-title">Denemeler</h2>
                  </div>
                  <span className="record-count">
                    {visibleItems.length} / {items.length} kayıt
                  </span>
                </div>

                <div className="toolbar-controls">
                  <div className="search-field">
                    <SearchIcon />
                    <input
                      type="search"
                      value={query}
                      onChange={(event) => setQuery(event.target.value)}
                      placeholder="Başlıkta ara…"
                      aria-label="Başlıkta ara"
                    />
                    {query ? (
                      <button
                        type="button"
                        className="search-clear"
                        onClick={() => setQuery('')}
                        aria-label="Aramayı temizle"
                      >
                        <CloseIcon />
                      </button>
                    ) : null}
                  </div>

                  <div className="chips" role="group" aria-label="Duruma göre filtrele">
                    <button
                      type="button"
                      className="chip"
                      aria-pressed={statusFilter === 'all'}
                      onClick={() => setStatusFilter('all')}
                    >
                      Tümü
                      <span className="chip-count">{statusCounts.all}</span>
                    </button>
                    {STATUS_KEYS.map((key) => {
                      const meta = STATUS_META[key]
                      return (
                        <button
                          key={key}
                          type="button"
                          className="chip"
                          aria-pressed={statusFilter === key}
                          onClick={() => setStatusFilter(key)}
                        >
                          <span className={`chip-dot chip-dot--${meta.tone}`} aria-hidden="true" />
                          {meta.label}
                          <span className="chip-count">{statusCounts[key]}</span>
                        </button>
                      )
                    })}
                  </div>

                  <div className="sort-field">
                    <SortIcon />
                    <select
                      value={sortKey}
                      onChange={(event) => setSortKey(event.target.value)}
                      aria-label="Kayıtları sırala"
                    >
                      {SORT_OPTIONS.map((option) => (
                        <option key={option.value} value={option.value}>
                          {option.label}
                        </option>
                      ))}
                    </select>
                    <ChevronDownIcon />
                  </div>
                </div>
              </div>

              {items.length === 0 ? (
                <EmptyState
                  title="Henüz kayıt yok"
                  message="panel_data.json içinde görüntülenecek deneme kaydı bulunmuyor."
                />
              ) : visibleItems.length === 0 ? (
                <EmptyState
                  title="Eşleşen kayıt yok"
                  message="Arama veya durum filtresini değiştirerek tekrar dene."
                  actionLabel="Filtreleri temizle"
                  onAction={() => {
                    setStatusFilter('all')
                    setQuery('')
                  }}
                />
              ) : (
                <div className="table-scroll">
                  <table className="data-table">
                    <caption className="sr-only">Deneme kayıtları</caption>
                    <thead>
                      <tr>
                        <th scope="col">Başlık</th>
                        <th scope="col" className="cell-number">
                          İlk izlenme
                        </th>
                        <th scope="col" className="cell-number">
                          Son izlenme
                        </th>
                        <th scope="col">Deneme</th>
                        <th scope="col">Durum</th>
                        <th scope="col">Kuyruk tarihi</th>
                        <th scope="col">Son kontrol</th>
                      </tr>
                    </thead>
                    <tbody>
                      {visibleItems.map((item, index) => {
                        const status = STATUS_META[item.status] ?? {
                          label: item.status || 'Bilinmiyor',
                          tone: 'gray',
                        }
                        const attemptCount = Math.max(0, Math.round(asFiniteNumber(item.attemptCount) ?? 0))

                        return (
                          <tr key={`${item.shortcode ?? item.link ?? 'item'}-${index}`}>
                            <td className="cell-title" data-label="Başlık">
                              <a
                                className="reel-link"
                                href={item.link}
                                target="_blank"
                                rel="noopener noreferrer"
                                title={item.headline || 'Reel'}
                              >
                                <span className="headline">{item.headline || 'Başlıksız Reel'}</span>
                                <ExternalIcon />
                              </a>
                              {item.shortcode ? <span className="shortcode">{item.shortcode}</span> : null}
                            </td>
                            <td className="cell-number" data-label="İlk izlenme">
                              <span className="metric">{formatViews(item.firstViews)}</span>
                            </td>
                            <td className="cell-number" data-label="Son izlenme">
                              <span className="metric">{formatViews(item.lastViews)}</span>
                            </td>
                            <td data-label="Deneme">
                              <AttemptMeter count={attemptCount} max={maxAttempts} />
                            </td>
                            <td data-label="Durum">
                              <span className={`badge badge--${status.tone}`}>{status.label}</span>
                            </td>
                            <td data-label="Kuyruk tarihi">
                              <span
                                className={`date-cell${item.status === 'kuyrukta' && item.dueAt ? ' date-cell--due' : ''}`}
                              >
                                {formatDate(item.dueAt)}
                              </span>
                            </td>
                            <td data-label="Son kontrol">
                              <span className="date-cell">{formatDateTime(item.lastChecked)}</span>
                            </td>
                          </tr>
                        )
                      })}
                    </tbody>
                  </table>
                </div>
              )}
            </section>
          </div>
        )}

        <footer className="app-footer">
          <span>AYDA · Deneme Döngüsü</span>
          <span>
            Kaynak: <code>panel_data.json</code>
          </span>
        </footer>
      </main>
    </div>
  )
}
