import React, { useCallback, useEffect, useMemo, useState } from 'react'

const TABS = [
  { id: 'akis', label: 'Akış', title: 'Akış' },
  { id: 'tutanlar', label: 'Tutanlar', title: 'Tutanlar & Neyi Tuttu?' },
  { id: 'matris', label: 'Matris', title: 'Seri × Hook Matrisi' },
  { id: 'arsiv', label: 'Arşiv', title: 'Arşiv' },
]

const TAB_IDS = TABS.map((tab) => tab.id)

const FILTER_CHIPS = [
  { key: 'all', label: 'Tümü', tone: 'accent' },
  { key: 'kuyrukta', label: 'Kuyrukta', tone: 'blue' },
  { key: 'tuttu', label: 'Tutan', tone: 'green' },
  { key: 'bitti', label: 'Tutmadı', tone: 'gray' },
  { key: 'kapatildi', label: 'Kapatıldı', tone: 'yellow' },
]

const STATUS_META = {
  kuyrukta: { label: 'Kuyrukta', tone: 'blue' },
  tuttu: { label: 'Tutan', tone: 'green' },
  bitti: { label: 'Tutmadı', tone: 'gray' },
  'veri-yok': { label: 'Metrik bekleniyor', tone: 'gray' },
  kapatildi: { label: 'Kapatıldı', tone: 'yellow' },
}

const SUMMARY_CARDS = [
  { key: 'total', label: 'Toplam', tone: 'accent' },
  { key: 'kuyrukta', label: 'Kuyrukta', tone: 'blue' },
  { key: 'tuttu', label: 'Tutan', tone: 'green' },
  { key: 'avgViews', label: 'Ort. izlenme', tone: 'accent' },
]

const HOOK_KEYS = ['soru', 'kalip', 'sahne-gag', 'bilgi']

const HOOK_LABELS = {
  soru: 'Soru',
  kalip: 'Kalıp',
  'sahne-gag': 'Sahne/Gag',
  bilgi: 'Bilgi',
}

const SORT_OPTIONS = [
  { value: 'default', label: 'Kuyruk sırası' },
  { value: 'views', label: 'İzlenme · çoktan aza' },
  { value: 'dueAt', label: 'Kuyruk tarihi · yakından uzağa' },
  { value: 'sentAt', label: 'Yayın tarihi · yeniden eskiye' },
]

const numberFormatter = new Intl.NumberFormat('tr-TR')
const percentFormatter = new Intl.NumberFormat('tr-TR', { maximumFractionDigits: 1 })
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

function orDash(value) {
  if (value === null || value === undefined || value === '') return '—'
  return String(value)
}

function formatViews(value) {
  const number = asFiniteNumber(value)
  return number === null ? '—' : numberFormatter.format(number)
}

function formatRounded(value) {
  const number = asFiniteNumber(value)
  return number === null ? '—' : numberFormatter.format(Math.round(number))
}

function formatPercent(rate) {
  const number = asFiniteNumber(rate)
  if (number === null) return '—'
  const percent = number > 1 ? number : number * 100
  return `${percentFormatter.format(percent)}%`
}

function formatDateTime(value) {
  const timestamp = asTimestamp(value)
  return timestamp === null ? '—' : dateTimeFormatter.format(timestamp)
}

function formatSeconds(value) {
  const number = asFiniteNumber(value)
  return number === null ? '—' : `${number}s`
}

function normalizeText(value) {
  return String(value ?? '').toLocaleLowerCase('tr-TR')
}

function normalizeStatus(value) {
  const status = typeof value === 'string' ? value : ''
  return status === 'birakildi' ? 'kapatildi' : status
}

function hookLabel(value) {
  return HOOK_LABELS[value] ?? orDash(value)
}

function statusMeta(value) {
  const status = normalizeStatus(value)
  return STATUS_META[status] ?? { label: orDash(value), tone: 'gray' }
}

function fileNameFromPath(value) {
  if (!value) return '—'
  const parts = String(value).split(/[\\/]/).filter(Boolean)
  return parts.length ? parts[parts.length - 1] : '—'
}

function asArray(value) {
  return Array.isArray(value) ? value : []
}

function renderRichText(text) {
  const value = orDash(text)
  return value.split(/(\*\*[^*]+\*\*)/g).map((part, index) =>
    part.startsWith('**') && part.endsWith('**') ? (
      <strong key={index}>{part.slice(2, -2)}</strong>
    ) : (
      <React.Fragment key={index}>{part}</React.Fragment>
    ),
  )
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
    if (sortKey === 'views') {
      return compareNullable(asFiniteNumber(a.views), asFiniteNumber(b.views), 'desc')
    }
    if (sortKey === 'dueAt') {
      return compareNullable(asTimestamp(a.dueAt), asTimestamp(b.dueAt), 'asc')
    }
    if (sortKey === 'sentAt') {
      return compareNullable(asTimestamp(a.sentAt), asTimestamp(b.sentAt), 'desc')
    }
    return 0
  })
  return sorted
}

function readTabFromHash() {
  const hash = typeof window === 'undefined' ? '' : window.location.hash.replace(/^#/, '')
  return TAB_IDS.includes(hash) ? hash : 'akis'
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

function SparkIcon() {
  return (
    <svg className="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d="m12 3 1.9 5.6L19.5 10l-5.6 1.9L12 17.5l-1.9-5.6L4.5 10l5.6-1.4z" />
      <path d="M18.5 16.5 19 18l1.5.5L19 19l-.5 1.5L18 19l-1.5-.5L18 18z" />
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
          <strong className="summary-number">
            {card.key === 'avgViews' ? formatRounded(summary?.[card.key]) : formatViews(summary?.[card.key])}
          </strong>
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

function SearchField({ value, onChange, placeholder, ariaLabel }) {
  return (
    <div className="search-field">
      <SearchIcon />
      <input
        type="search"
        value={value}
        onChange={(event) => onChange(event.target.value)}
        placeholder={placeholder}
        aria-label={ariaLabel}
      />
      {value ? (
        <button
          type="button"
          className="search-clear"
          onClick={() => onChange('')}
          aria-label="Aramayı temizle"
        >
          <CloseIcon />
        </button>
      ) : null}
    </div>
  )
}

function FlowView({
  data,
  items,
  statusFilter,
  setStatusFilter,
  query,
  setQuery,
  sortKey,
  setSortKey,
}) {
  const statusCounts = useMemo(() => {
    const counts = { all: items.length }
    FILTER_CHIPS.forEach((chip) => {
      if (chip.key !== 'all') counts[chip.key] = 0
    })
    items.forEach((item) => {
      const status = normalizeStatus(item.status)
      if (status in counts) counts[status] += 1
    })
    return counts
  }, [items])

  const visibleItems = useMemo(() => {
    const needle = normalizeText(query.trim())
    const filtered = items.filter((item) => {
      const matchesStatus = statusFilter === 'all' || normalizeStatus(item.status) === statusFilter
      const matchesQuery = !needle || normalizeText(item.headline).includes(needle)
      return matchesStatus && matchesQuery
    })
    return sortItems(filtered, sortKey)
  }, [items, query, sortKey, statusFilter])

  const recommendation = data?.analysis?.recommendation

  return (
    <div className="dashboard">
      <SummaryCards summary={data?.summary} />
      <CadenceBar cadence={data?.cadence} />
      <section className="insight-box" aria-label="Yayın ayarı ve veri kalitesi">
        <div>
          <p>Yeni yayın modu: <strong>{data?.settings?.audienceMode === 'acik' ? 'Herkese açık' : 'Deneme (Trial Reel)'}</strong>. Mevcut kuyruk değiştirilmez.</p>
          <p>Yayınlanan: {formatViews(data?.summary?.published)} · İzlenmesi ölçülen: {formatViews(data?.summary?.measured)}. Eksik metrikler sıfır sayılmaz.</p>
          <p>Yayın türü doğrulanamayan kayıtlar “bilinmiyor” gösterilir. Eski açık/deneme üstünlüğü iddiası bu belirsizlik giderilmeden kullanılamaz.</p>
        </div>
      </section>

      <section className="list-panel" aria-labelledby="list-title">
        <div className="list-toolbar">
          <div className="toolbar-heading">
            <div>
              <p className="section-kicker">Reel takibi</p>
              <h2 id="list-title">Deneme akışı</h2>
            </div>
            <span className="record-count">
              {visibleItems.length} / {items.length} kayıt
            </span>
          </div>

          <div className="toolbar-controls">
            <SearchField
              value={query}
              onChange={setQuery}
              placeholder="Başlıkta ara…"
              ariaLabel="Başlıkta ara"
            />

            <div className="chips" role="group" aria-label="Duruma göre filtrele">
              {FILTER_CHIPS.map((chip) => (
                <button
                  key={chip.key}
                  type="button"
                  className="chip"
                  aria-pressed={statusFilter === chip.key}
                  onClick={() => setStatusFilter(chip.key)}
                >
                  {chip.key !== 'all' ? (
                    <span className={`chip-dot chip-dot--${chip.tone}`} aria-hidden="true" />
                  ) : null}
                  {chip.label}
                  <span className="chip-count">{statusCounts[chip.key] ?? 0}</span>
                </button>
              ))}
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
              <caption className="sr-only">Yeni içerik kayıtları</caption>
              <thead>
                <tr>
                  <th scope="col">Başlık</th>
                  <th scope="col">Deneme / Açık</th>
                  <th scope="col">Kaynak</th>
                  <th scope="col">Seri</th>
                  <th scope="col">Hook tipi</th>
                  <th scope="col" className="cell-number">İzlenme</th>
                  <th scope="col">Durum</th>
                  <th scope="col">Kuyruk tarihi</th>
                  <th scope="col">Yayın tarihi</th>
                </tr>
              </thead>
              <tbody>
                {visibleItems.map((item, index) => {
                  const status = statusMeta(item.status)
                  const isDue = normalizeStatus(item.status) === 'kuyrukta' && item.dueAt

                  return (
                    <tr key={`${item.id ?? item.headline ?? 'item'}-${index}`}>
                      <td className="cell-title" data-label="Başlık">
                        <span className="headline">{item.headline || 'Başlıksız Reel'}</span>
                        {item.id ? <span className="shortcode">{item.id}</span> : null}
                      </td>
                      <td data-label="Deneme / Açık">
                        <span className="series-tag">{item.audience === 'deneme' ? 'Deneme' : item.audience === 'acik' ? 'Açık' : orDash(item.audience)}</span>
                      </td>
                      <td data-label="Kaynak">
                        <span className="series-tag">{item.kaynak === 'yeni' ? 'Yeni 99' : 'Geçmiş'}</span>
                      </td>
                      <td data-label="Seri">
                        <span className="series-tag">{orDash(item.series)}</span>
                      </td>
                      <td data-label="Hook tipi">
                        <span className="hook-tag">{hookLabel(item.hookType)}</span>
                      </td>
                      <td className="cell-number" data-label="İzlenme">
                        <span className="metric">{formatViews(item.views)}</span>
                      </td>
                      <td data-label="Durum">
                        <span className={`badge badge--${status.tone}`}>{status.label}</span>
                      </td>
                      <td data-label="Kuyruk tarihi">
                        <span className={`date-cell${isDue ? ' date-cell--due' : ''}`}>
                          {formatDateTime(item.dueAt)}
                        </span>
                      </td>
                      <td data-label="Yayın tarihi">
                        <span className="date-cell">{formatDateTime(item.sentAt)}</span>
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {recommendation ? (
        <section className="recommendation-band" aria-label="Üretim önerisi">
          <div className="band-icon" aria-hidden="true">
            <SparkIcon />
          </div>
          <div className="band-body">
            <p className="section-kicker">Üretim önerisi</p>
            <p className="band-text">{renderRichText(recommendation)}</p>
          </div>
        </section>
      ) : null}
    </div>
  )
}

function MetricTile({ label, value }) {
  return (
    <div className="metric-tile">
      <span className="metric-tile-label">{label}</span>
      <strong className="metric-tile-value">{value}</strong>
    </div>
  )
}

function Proof({ label, value }) {
  return (
    <div className="proof-item">
      <h4>{label}</h4>
      <p>{orDash(value)}</p>
    </div>
  )
}

function HeldCard({ item }) {
  const link = typeof item.externalLink === 'string' && item.externalLink.trim() ? item.externalLink : null
  const lines = asArray(item.lines)

  return (
    <article className="held-card">
      <div className="held-card-head">
        <div className="held-card-title">
          <p className="section-kicker">
            {orDash(item.series)} · {hookLabel(item.hookType)}
            {item.audience ? ` · ${item.audience === 'deneme' ? 'Deneme' : item.audience === 'acik' ? 'Açık' : item.audience}` : ''}
          </p>
          <h3>{item.headline || 'Başlıksız Reel'}</h3>
          {item.id ? <span className="shortcode">{item.id}</span> : null}
        </div>
        <div className="held-views">
          <strong>{formatViews(item.views)}</strong>
          <span>izlenme</span>
        </div>
      </div>

      <div className="held-meta">
        <span className="tag">Hook: {hookLabel(item.hookType)}</span>
        <span className="tag">Format: {orDash(item.format)}</span>
        <span className="tag">Altyazı: {orDash(item.subtitleType)}</span>
        <span className="tag">Seri: {orDash(item.series)}</span>
        {link ? (
          <a className="held-link" href={link} target="_blank" rel="noopener noreferrer">
            Reel'i aç
            <ExternalIcon />
          </a>
        ) : null}
      </div>

      <div className="held-metrics">
        <MetricTile label="İzlenme" value={formatViews(item.views)} />
        <MetricTile label="Tepki" value={formatViews(item.reactions)} />
        <MetricTile label="Kaydetme" value={formatViews(item.saves)} />
        <MetricTile label="Paylaşım" value={formatViews(item.shares)} />
        <MetricTile label="Erişim" value={formatViews(item.reach)} />
      </div>

      <details className="held-details">
        <summary>
          İçerik kanıtları ve sahne detayı
          <ChevronDownIcon />
        </summary>
        <div className="held-details-body">
          <div className="detail-pair">
            <Proof label="Hook1" value={item.headline} />
            <Proof label="Hook2" value={item.hook2} />
          </div>

          <div className="detail-block">
            <h4>Söz satırları</h4>
            {lines.length ? (
              <ol className="lines-list">
                {lines.map((line, index) => (
                  <li key={index}>{orDash(line)}</li>
                ))}
              </ol>
            ) : (
              <p>—</p>
            )}
          </div>

          <div className="detail-block">
            <h4>Sahne</h4>
            <p className="scene-line">
              <span className="scene-file" title={orDash(item.source)}>
                {fileNameFromPath(item.source)}
              </span>
              <span className="scene-time">
                {formatSeconds(item.t0)} – {formatSeconds(item.t1)}
              </span>
            </p>
          </div>

          <div className="proof-grid">
            <Proof label="Söz kanıtı" value={item.sozKaniti} />
            <Proof label="Ekran kanıtı" value={item.ekranKaniti} />
            <Proof label="Kazanım kanıtı" value={item.kazanimKaniti} />
            <Proof label="Gerekçe" value={item.gerekce} />
          </div>

          <div className="detail-block">
            <h4>Etkileşim</h4>
            <div className="held-metrics held-metrics--compact">
              <MetricTile label="Tepki" value={formatViews(item.reactions)} />
              <MetricTile label="Kaydetme" value={formatViews(item.saves)} />
              <MetricTile label="Paylaşım" value={formatViews(item.shares)} />
              <MetricTile label="Erişim" value={formatViews(item.reach)} />
            </div>
          </div>

          {link ? (
            <a className="held-link held-link--block" href={link} target="_blank" rel="noopener noreferrer">
              Instagram'da görüntüle
              <ExternalIcon />
            </a>
          ) : null}
        </div>
      </details>
    </article>
  )
}

function HeldView({ analysis }) {
  const insight = analysis?.insight
  const heldVideos = asArray(analysis?.heldVideos)
  const bySeries = analysis?.bySeries && typeof analysis.bySeries === 'object' ? analysis.bySeries : {}
  const seriesEntries = Object.entries(bySeries)
  const top5 = asArray(analysis?.top20 ?? analysis?.top5)
  const byAudience = analysis?.byAudience && typeof analysis.byAudience === 'object' ? analysis.byAudience : {}
  const audienceEntries = Object.entries(byAudience).filter(([, stat]) => (stat?.published ?? 0) > 0)
  const threshold = asFiniteNumber(analysis?.threshold)

  return (
    <div className="dashboard">
      {insight ? (
        <section className="insight-box" aria-label="Tespit">
          <div className="band-icon" aria-hidden="true">
            <SparkIcon />
          </div>
          <div className="band-body">
            <p className="section-kicker">Neyi tuttu? · Tespit</p>
            <p className="band-text">{renderRichText(insight)}</p>
          </div>
        </section>
      ) : null}

      <section className="content-panel" aria-labelledby="held-title">
        <div className="section-heading">
          <div>
            <p className="section-kicker">Tutan videolar</p>
            <h2 id="held-title">{threshold !== null ? `Eşik: ${formatViews(threshold)} izlenme` : 'Tutan videolar'}</h2>
            <p className="section-description">Tutma eşiğini geçen videoların hook, söz ve sahne kanıtları.</p>
          </div>
          <span className="sample-pill">{heldVideos.length} video</span>
        </div>

        {heldVideos.length === 0 ? (
          <EmptyState
            title="Henüz tutan video yok"
            message="Tutma eşiğini geçen bir video görünmüyor. Yeni yayınlar işlendikçe burada listelenecek."
          />
        ) : (
          <div className="held-list">
            {heldVideos.map((item, index) => (
              <HeldCard key={`${item?.id ?? item?.headline ?? 'held'}-${index}`} item={item || {}} />
            ))}
          </div>
        )}
      </section>

      <section className="content-panel" aria-labelledby="audience-title">
        <div className="section-heading">
          <div>
            <p className="section-kicker">Deneme mi, açık mı?</p>
            <h2 id="audience-title">Yayın türü karşılaştırması</h2>
            <p className="section-description">Hangi yayın türü daha çok tutuyor? Tüm geçmiş + yeni veriler üzerinden.</p>
          </div>
        </div>
        {audienceEntries.length === 0 ? (
          <EmptyState title="Yayın türü verisi yok" message="Henüz yayınlanan içerik bulunmuyor." />
        ) : (
          <div className="series-bars">
            {audienceEntries.map(([aud, stat]) => {
              const rate = asFiniteNumber(stat?.holdRate)
              const width = rate === null ? 0 : Math.min(100, Math.max(0, rate * 100))
              return (
                <div className="series-row" key={aud}>
                  <div className="series-top">
                    <span className="series-name">{aud === 'deneme' ? 'Deneme (Trial Reel)' : aud === 'acik' ? 'Herkese açık' : aud}</span>
                    <span className="series-numbers">
                      <strong>{formatViews(stat?.held)} / {formatViews(stat?.published)}</strong>
                      <span className="series-rate">{formatPercent(stat?.holdRate)}</span>
                    </span>
                  </div>
                  <div className="series-track" aria-hidden="true">
                    <span className="series-fill" style={{ width: `${width}%` }} />
                  </div>
                  <div className="series-foot">
                    <span>Ort. izlenme: <strong>{formatViews(stat?.avgViews)}</strong></span>
                    <span>Planlanan: {formatViews(stat?.planned)}</span>
                  </div>
                </div>
              )
            })}
          </div>
        )}
      </section>

      <section className="content-panel" aria-labelledby="series-title">
        <div className="section-heading">
          <div>
            <p className="section-kicker">Seri performansı</p>
            <h2 id="series-title">Seri bazlı tutma</h2>
            <p className="section-description">Yayınlanan videolar içinde tutan oranı ve ortalama izlenme.</p>
          </div>
        </div>

        {seriesEntries.length === 0 ? (
          <EmptyState title="Seri verisi yok" message="Seri bazlı tutma verisi henüz hesaplanmamış." />
        ) : (
          <div className="series-bars">
            {seriesEntries.map(([series, stat]) => {
              const rate = asFiniteNumber(stat?.holdRate)
              const width = rate === null ? 0 : Math.min(100, Math.max(0, rate * 100))
              return (
                <div className="series-row" key={series}>
                  <div className="series-top">
                    <span className="series-name">{series}</span>
                    <span className="series-numbers">
                      <strong>{formatViews(stat?.held)} / {formatViews(stat?.published)}</strong>
                      <span className="series-rate">{formatPercent(stat?.holdRate)}</span>
                    </span>
                  </div>
                  <div className="series-track" aria-hidden="true">
                    <span className="series-fill" style={{ width: `${width}%` }} />
                  </div>
                  <div className="series-foot">
                    <span>Ort. izlenme: <strong>{formatViews(stat?.avgViews)}</strong></span>
                    <span>Planlanan: {formatViews(stat?.planned)}</span>
                  </div>
                </div>
              )
            })}
          </div>
        )}
      </section>

      <section className="content-panel" aria-labelledby="top5-title">
        <div className="section-heading">
          <div>
            <p className="section-kicker">Sıralama</p>
            <h2 id="top5-title">En çok izlenen 20 video</h2>
          </div>
          <span className="sample-pill">{top5.length} video</span>
        </div>

        {top5.length === 0 ? (
          <EmptyState title="Sıralama verisi yok" message="İzlenme verisi bulunan video henüz yok." />
        ) : (
          <ol className="top-list">
            {top5.map((item, index) => (
              <li className="top-row" key={`${item?.id ?? item?.headline ?? 'top'}-${index}`}>
                <span className="top-rank">{index + 1}</span>
                <div className="top-info">
                  <span className="top-headline">{orDash(item?.headline)}</span>
                  <span className="top-meta">
                    {orDash(item?.series)} · {hookLabel(item?.hookType)}
                    {item?.id ? <span className="shortcode shortcode--inline">{item.id}</span> : null}
                  </span>
                </div>
                <strong className="top-views">{formatViews(item?.views)}</strong>
              </li>
            ))}
          </ol>
        )}
      </section>
    </div>
  )
}

function MatrixCell({ cell, maxRate }) {
  if (!cell || typeof cell !== 'object') {
    return <span className="matrix-empty">—</span>
  }

  const rate = asFiniteNumber(cell.rate)
  const normalized = rate === null ? null : rate > 1 ? rate / 100 : rate
  const heat = normalized === null ? 0 : maxRate > 0 ? Math.min(1, normalized / maxRate) : 0
  const className = `matrix-cell${rate === null ? ' matrix-cell--empty' : ''}`

  return (
    <span className={className} style={{ '--heat': heat }}>
      <span className="matrix-ratio">
        {formatViews(cell.held)} / {formatViews(cell.published)}
      </span>
      <span className="matrix-rate">{formatPercent(cell.rate)}</span>
    </span>
  )
}

function MatrixView({ analysis }) {
  const bySeries = analysis?.bySeries && typeof analysis.bySeries === 'object' ? analysis.bySeries : {}
  const matrix = analysis?.matrix && typeof analysis.matrix === 'object' ? analysis.matrix : {}
  const hookTotals = analysis?.hookTotals && typeof analysis.hookTotals === 'object' ? analysis.hookTotals : {}
  const byFormat = analysis?.byFormat && typeof analysis.byFormat === 'object' ? analysis.byFormat : {}
  const emojiImpact = analysis?.emojiImpact && typeof analysis.emojiImpact === 'object' ? analysis.emojiImpact : {}
  const byAudience = analysis?.byAudience && typeof analysis.byAudience === 'object' ? analysis.byAudience : {}
  const formatEntries = Object.entries(byFormat).filter(([, stat]) => (stat?.published ?? 0) > 0)
  const seriesEntries = Object.entries(bySeries)
  const threshold = asFiniteNumber(analysis?.threshold)

  let maxRate = 0
  seriesEntries.forEach(([series]) => {
    HOOK_KEYS.forEach((hook) => {
      const rate = asFiniteNumber(matrix?.[series]?.[hook]?.rate)
      if (rate !== null) maxRate = Math.max(maxRate, rate > 1 ? rate / 100 : rate)
    })
  })

  return (
    <div className="dashboard">
      <section className="content-panel" aria-labelledby="matrix-title">
        <div className="section-heading">
          <div>
            <p className="section-kicker">Analiz</p>
            <h2 id="matrix-title">Seri × Hook Matrisi</h2>
            <p className="section-description">Hangi seride hangi hook tipi tuttu? Yeni üretim kararı için.</p>
            {threshold !== null ? (
              <p className="section-description">Tutma eşiği: <strong>{formatViews(threshold)} izlenme</strong> · Hücreler: tutan / yayınlanan ve tutma oranı.</p>
            ) : null}
          </div>
        </div>

        {seriesEntries.length === 0 ? (
          <EmptyState
            title="Matris verisi yok"
            message="Seri ve hook kombinasyonlarına ait veri henüz üretilmemiş."
          />
        ) : (
          <div className="matrix-scroll">
            <table className="matrix-table">
              <caption className="sr-only">Seri ve hook tipine göre tutma oranları</caption>
              <thead>
                <tr>
                  <th scope="col">Seri</th>
                  {HOOK_KEYS.map((hook) => (
                    <th scope="col" key={hook}>{HOOK_LABELS[hook]}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {seriesEntries.map(([series]) => (
                  <tr key={series}>
                    <th scope="row" className="matrix-series">{series}</th>
                    {HOOK_KEYS.map((hook) => (
                      <td key={hook}>
                        <MatrixCell cell={matrix?.[series]?.[hook]} maxRate={maxRate} />
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
              {Object.keys(hookTotals).length ? (
                <tfoot>
                  <tr>
                    <th scope="row">Genel toplam</th>
                    {HOOK_KEYS.map((hook) => (
                      <td key={hook}>
                        <MatrixCell cell={hookTotals[hook]} maxRate={maxRate} />
                      </td>
                    ))}
                  </tr>
                </tfoot>
              ) : null}
            </table>
          </div>
        )}
      </section>

      <section className="content-panel" aria-labelledby="format-title">
        <div className="section-heading">
          <div>
            <p className="section-kicker">Format analizi</p>
            <h2 id="format-title">Hangi format tutuyor?</h2>
            <p className="section-description">Tüm geçmiş + yeni yayınlarda formata göre tutma oranı ve ortalama izlenme.</p>
          </div>
        </div>
        {formatEntries.length === 0 ? (
          <EmptyState title="Format verisi yok" message="Yayınlanan içerik olmadığında format analizi oluşmaz." />
        ) : (
          <div className="series-bars">
            {formatEntries.map(([format, stat]) => {
              const rate = asFiniteNumber(stat?.holdRate)
              const width = rate === null ? 0 : Math.min(100, Math.max(0, rate * 100))
              return (
                <div className="series-row" key={format}>
                  <div className="series-top">
                    <span className="series-name">{format}</span>
                    <span className="series-numbers">
                      <strong>{formatViews(stat?.held)} / {formatViews(stat?.published)}</strong>
                      <span className="series-rate">{formatPercent(stat?.holdRate)}</span>
                    </span>
                  </div>
                  <div className="series-track" aria-hidden="true">
                    <span className="series-fill" style={{ width: `${width}%` }} />
                  </div>
                  <div className="series-foot">
                    <span>Ort. izlenme: <strong>{formatViews(stat?.avgViews)}</strong></span>
                    <span>En iyi: {orDash(stat?.topVideo?.headline)}</span>
                  </div>
                </div>
              )
            })}
          </div>
        )}
      </section>

      <section className="content-panel" aria-labelledby="compare-title">
        <div className="section-heading">
          <div>
            <p className="section-kicker">Yayın türü & emoji</p>
            <h2 id="compare-title">Deneme / Açık ve Emoji Etkisi</h2>
          </div>
        </div>
        <div className="held-metrics">
          {Object.entries(byAudience).filter(([, s]) => (s?.published ?? 0) > 0).map(([aud, stat]) => (
            <MetricTile
              key={aud}
              label={aud === 'deneme' ? 'Deneme (tutma / ort.)' : aud === 'acik' ? 'Açık (tutma / ort.)' : 'Bilinmiyor (tutma / ort.)'}
              value={`${formatPercent(stat?.holdRate)} · ${formatViews(stat?.avgViews)}`}
            />
          ))}
          {Object.entries(emojiImpact).filter(([, s]) => (s?.published ?? 0) > 0).map(([kind, stat]) => (
            <MetricTile
              key={kind}
              label={`Emoji ${kind} (tutma / ort.)`}
              value={`${formatPercent(stat?.holdRate)} · ${formatViews(stat?.avgViews)}`}
            />
          ))}
        </div>
      </section>
    </div>
  )
}

function ArchiveView({ archive }) {
  const [query, setQuery] = useState('')
  const items = asArray(archive?.items)

  const counts = useMemo(() => {
    const result = { kapatildi: 0, tuttu: 0, bitti: 0 }
    items.forEach((item) => {
      const status = normalizeStatus(item?.status)
      if (status in result) result[status] += 1
    })
    return result
  }, [items])

  const visibleItems = useMemo(() => {
    const needle = normalizeText(query.trim())
    if (!needle) return items
    return items.filter((item) => normalizeText(item?.headline).includes(needle))
  }, [items, query])

  return (
    <div className="dashboard">
      {archive?.reason ? (
        <section className="archive-reason" aria-label="Kapatılma nedeni">
          <div className="band-icon" aria-hidden="true">
            <InboxIcon />
          </div>
          <div className="band-body">
            <p className="section-kicker">Kapatılma nedeni</p>
            <p className="band-text">{archive.reason}</p>
          </div>
        </section>
      ) : null}

      <section className="content-panel" aria-labelledby="archive-title">
        <div className="section-heading">
          <div>
            <p className="section-kicker">Geçmiş kayıtlar</p>
            <h2 id="archive-title">Arşiv</h2>
          </div>
          <span className="sample-pill">{formatViews(archive?.total ?? items.length)} kayıt</span>
        </div>

        <div className="archive-stats">
          <div className="stat-pill stat-pill--accent">
            <span>Toplam</span>
            <strong>{formatViews(archive?.total ?? items.length)}</strong>
          </div>
          <div className="stat-pill stat-pill--yellow">
            <span>Kapatıldı</span>
            <strong>{formatViews(counts.kapatildi)}</strong>
          </div>
          <div className="stat-pill stat-pill--green">
            <span>Tuttu</span>
            <strong>{formatViews(counts.tuttu)}</strong>
          </div>
          <div className="stat-pill stat-pill--gray">
            <span>Bitti</span>
            <strong>{formatViews(counts.bitti)}</strong>
          </div>
        </div>

        {items.length ? (
          <div className="list-toolbar list-toolbar--embedded">
            <div className="toolbar-controls">
              <SearchField
                value={query}
                onChange={setQuery}
                placeholder="Arşiv başlığında ara…"
                ariaLabel="Arşiv başlığında ara"
              />
            </div>
          </div>
        ) : null}

        {items.length === 0 ? (
          <EmptyState
            title="Arşiv kaydı yok"
            message="Kapatılan eski denemeler burada listelenir."
          />
        ) : visibleItems.length === 0 ? (
          <EmptyState
            title="Eşleşen kayıt yok"
            message="Farklı bir başlık arayarak tekrar dene."
            actionLabel="Aramayı temizle"
            onAction={() => setQuery('')}
          />
        ) : (
          <div className="table-scroll">
            <table className="data-table">
              <caption className="sr-only">Arşiv kayıtları</caption>
              <thead>
                <tr>
                  <th scope="col">Başlık</th>
                  <th scope="col" className="cell-number">İlk izlenme</th>
                  <th scope="col" className="cell-number">Deneme</th>
                  <th scope="col">Durum</th>
                  <th scope="col">Son kontrol</th>
                </tr>
              </thead>
              <tbody>
                {visibleItems.map((item, index) => {
                  const status = statusMeta(item?.status)
                  return (
                    <tr key={`${item?.headline ?? 'archive'}-${index}`}>
                      <td className="cell-title" data-label="Başlık">
                        <span className="headline">{item?.headline || 'Başlıksız Reel'}</span>
                      </td>
                      <td className="cell-number" data-label="İlk izlenme">
                        <span className="metric">{formatViews(item?.firstViews)}</span>
                      </td>
                      <td className="cell-number" data-label="Deneme">
                        <span className="metric">{formatViews(item?.attemptCount)}</span>
                      </td>
                      <td data-label="Durum">
                        <span className={`badge badge--${status.tone}`}>{status.label}</span>
                      </td>
                      <td data-label="Son kontrol">
                        <span className="date-cell">{formatDateTime(item?.lastChecked)}</span>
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
  )
}

export default function App() {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [activeTab, setActiveTab] = useState(readTabFromHash)
  const [statusFilter, setStatusFilter] = useState('all')
  const [query, setQuery] = useState('')
  const [sortKey, setSortKey] = useState('default')

  useEffect(() => {
    const syncTab = () => setActiveTab(readTabFromHash())
    window.addEventListener('hashchange', syncTab)
    return () => window.removeEventListener('hashchange', syncTab)
  }, [])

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

  const items = useMemo(() => asArray(data?.items), [data])
  const analysis = data?.analysis && typeof data.analysis === 'object' ? data.analysis : {}
  const archive = data?.archive && typeof data.archive === 'object' ? data.archive : {}
  const updatedAtLabel = data?.updatedAt ? formatDateTime(data.updatedAt) : 'Bilinmiyor'
  const heldCount = asArray(analysis.heldVideos).length

  return (
    <div className="app">
      <a
        className="skip-link"
        href="#panel-content"
        onClick={(event) => {
          event.preventDefault()
          const main = document.getElementById('panel-content')
          if (main) main.focus()
        }}
      >
        İçeriğe geç
      </a>

      <main id="panel-content" className="app-shell" tabIndex={-1}>
        <header className="topbar">
          <div className="hero-copy">
            <div className="brand-line">
              <span className="brand-mark" aria-hidden="true">
                A
              </span>
              <span className="eyebrow">AYDA · Yeni içerik analizi</span>
            </div>
            <h1>
              AYDA <span>İçerik Analiz Paneli</span>
            </h1>
            <p className="subtitle">
              Yeni üretilen Reel'ler, tutan içeriklerin kanıtları, seri × hook matrisi ve eski deneme arşivi tek ekranda.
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

        <nav className="tab-bar" aria-label="Panel sekmeleri">
          {TABS.map((tab) => {
            const count = tab.id === 'tutanlar' ? heldCount : tab.id === 'arsiv' ? asArray(archive.items).length : null
            return (
              <a
                key={tab.id}
                className="tab"
                href={`#${tab.id}`}
                aria-current={activeTab === tab.id ? 'page' : undefined}
                title={tab.title}
              >
                {tab.label}
                {count !== null ? <span className="tab-count">{formatViews(count)}</span> : null}
              </a>
            )
          })}
        </nav>

        {loading ? (
          <LoadingState />
        ) : error ? (
          <ErrorState detail={error} onRetry={loadData} />
        ) : activeTab === 'tutanlar' ? (
          <HeldView analysis={analysis} />
        ) : activeTab === 'matris' ? (
          <MatrixView analysis={analysis} />
        ) : activeTab === 'arsiv' ? (
          <ArchiveView archive={archive} />
        ) : (
          <FlowView
            data={data}
            items={items}
            statusFilter={statusFilter}
            setStatusFilter={setStatusFilter}
            query={query}
            setQuery={setQuery}
            sortKey={sortKey}
            setSortKey={setSortKey}
          />
        )}

        <footer className="app-footer">
          <span>AYDA · Yeni İçerik Analiz Paneli</span>
          <span>
            Kaynak: <code>panel_data.json</code>
          </span>
        </footer>
      </main>
    </div>
  )
}
