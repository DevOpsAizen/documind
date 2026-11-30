import { ChevronRight, FileText, PanelLeft } from 'lucide-react'

function connectionBadge(health, offline) {
  if (offline) return { label: 'Backend offline', tone: 'muted' }
  if (!health) return { label: 'Connecting', tone: 'muted' }
  if (health.storage === 'unavailable') return { label: 'Storage unavailable', tone: 'warning' }
  if (health.embeddings === 'unavailable') return { label: 'Encoder unavailable', tone: 'warning' }
  if (health.groq === 'not_configured') return { label: 'Groq key needed', tone: 'warning' }
  if (health.groq === 'unavailable') return { label: 'Groq unavailable', tone: 'warning' }
  return { label: 'RAG ready', tone: 'ready' }
}

export default function WorkspaceHeader({ health, offline, count, drawerOpen, onOpen, menuRef }) {
  const badge = connectionBadge(health, offline)
  return (
    <header className="workspace-header flex shrink-0 items-center justify-between">
      <div className="flex min-w-0 items-center gap-2.5">
        <button
          className="icon-button mobile-menu"
          type="button"
          onClick={onOpen}
          aria-label="Open sidebar"
          aria-controls="workspace-sidebar"
          aria-expanded={drawerOpen}
          ref={menuRef}
        >
          <PanelLeft size={20} />
        </button>
        <div className="breadcrumb flex items-center gap-2.5">
          <span className="breadcrumb-brand">DocuMind</span>
          <ChevronRight size={13} aria-hidden="true" />
          <span className="breadcrumb-page">Document chat</span>
        </div>
      </div>
      <div className="header-meta flex shrink-0 items-center" aria-live="polite">
        <span className="status-badge" data-tone={badge.tone}>
          <span className="status-dot" aria-hidden="true" />
          {badge.label}
        </span>
        <span className="document-count" title={`${count} indexed ${count === 1 ? 'PDF' : 'PDFs'}`}>
          <FileText size={14} aria-hidden="true" />
          {count} {count === 1 ? 'PDF' : 'PDFs'}
        </span>
      </div>
    </header>
  )
}
