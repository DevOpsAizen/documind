import { ArrowUpRight, Database, FileText, FolderOpen, Plus, Trash2, X } from 'lucide-react'
import { useState } from 'react'
import { documentUrl } from '../services/api.js'
import DeleteDialog from './DeleteDialog.jsx'
import UploadZone from './UploadZone.jsx'

export default function Sidebar({
  drawerOpen, closeRef, onClose, onNewChat, onClear, canClear, onBrowse, onFiles, library, health,
}) {
  const { documents, activity, jobs, listState, reload, remove, dismissJob, uploadNotice, dismissNotice } = library
  const [deletion, setDeletion] = useState(null)
  const maxSize = health ? health.max_upload_bytes / (1024 * 1024) : null

  return (
    <aside id="workspace-sidebar" className="sidebar" data-open={drawerOpen} aria-label="Document workspace">
      <div className="sidebar-brand flex shrink-0 items-center gap-3">
        <img src={`${import.meta.env.BASE_URL}documind.svg`} alt="" width="40" height="40" />
        <div className="min-w-0 grow">
          <div className="wordmark">DocuMind</div>
          <div className="brand-caption">PDF intelligence</div>
        </div>
        <button type="button" className="icon-button mobile-menu" ref={closeRef} onClick={onClose} aria-label="Close sidebar">
          <X size={19} />
        </button>
      </div>

      <div className="sidebar-actions shrink-0">
        <button type="button" className="new-chat flex w-full items-center gap-2.5" onClick={onNewChat}>
          <Plus size={19} strokeWidth={2.2} />
          New chat
        </button>
      </div>

      <section className="library min-h-0 flex-1" aria-labelledby="library-title">
        <div className="library-label flex items-center justify-between gap-2">
          <h2 id="library-title" className="section-label">Your documents</h2>
          <span className="library-count">{documents.length}</span>
        </div>
        <UploadZone onBrowse={onBrowse} onFiles={onFiles} disabled={listState.loading || activity} maxSize={maxSize} />

        {listState.error && (
          <div className="library-issue" role="alert">
            <p>{listState.error}</p>
            <button type="button" className="text-button" onClick={reload}>Try again</button>
          </div>
        )}

        {uploadNotice && (
          <div className="library-issue flex items-start justify-between gap-2" role="alert">
            <p>{uploadNotice}</p>
            <button type="button" onClick={dismissNotice} className="dismiss-issue" aria-label="Dismiss upload notice"><X size={14} /></button>
          </div>
        )}
        {jobs.length > 0 && (
          <ul className="upload-jobs" aria-label="Upload activity">
            {jobs.map(({ id, name, detail, status, progress }) => (
              <li className="upload-job" key={id} data-status={status}>
                <div className="flex items-start justify-between gap-2">
                  <div className="min-w-0 grow" role={status === 'error' ? 'alert' : 'status'}>
                    <p className="upload-job-name truncate" title={name}>{name}</p>
                    <p className="upload-job-copy">{detail ?? ({
                      queued: 'Queued',
                      uploading: 'Uploading PDF',
                      indexing: 'Extracting text and indexing',
                    })[status]}</p>
                  </div>
                  {status === 'uploading' && progress != null && <span className="progress-label">{progress}%</span>}
                  {status === 'error' && (
                    <button type="button" onClick={() => dismissJob(id)} className="dismiss-issue" aria-label={`Dismiss error for ${name}`}><X size={14} /></button>
                  )}
                </div>
                {status === 'uploading' && progress != null && (
                  <progress className="progress-track" aria-label={`Upload progress for ${name}`} max={100} value={progress} />
                )}
                {(status === 'indexing' || (status === 'uploading' && progress == null)) && (
                  <div className="progress-track progress-indeterminate" aria-hidden="true" />
                )}
              </li>
            ))}
          </ul>
        )}
        {documents.length > 0 && (
          <ul className="document-list" aria-label="Indexed PDFs">
            {documents.map((document) => (
              <li className="document-row flex items-center gap-2.5" key={document.id}>
                <a
                  className="document-link flex min-w-0 grow items-center gap-2.5"
                  href={documentUrl(document.id)}
                  target="_blank"
                  rel="noopener noreferrer"
                  aria-label={`Open ${document.name} (new tab)`}
                >
                  <span className="document-icon"><FileText size={16} /></span>
                  <span className="min-w-0 grow">
                    <span className="document-name block truncate" title={document.name}>{document.name}</span>
                    <span className="document-detail">{document.page_count} {document.page_count === 1 ? 'page' : 'pages'} / Indexed</span>
                  </span>
                  <ArrowUpRight className="document-preview-icon shrink-0" size={13} aria-hidden="true" />
                </a>
                <button
                  type="button"
                  className="icon-button remove-document"
                  aria-label={`Remove ${document.name}`}
                  title={`Remove ${document.name}`}
                  onClick={() => setDeletion(document)}
                  disabled={activity || listState.loading}
                ><Trash2 size={15} /></button>
              </li>
            ))}
          </ul>
        )}
        {documents.length === 0 && !activity && !listState.error && (
          <div className="empty-docs flex items-center gap-2.5">
            <FolderOpen size={19} className="shrink-0" />
            <div>
              <p>{listState.loading ? 'Loading documents' : 'No PDFs yet'}</p>
              <small>{listState.loading ? 'Checking your workspace...' : 'Uploaded files will appear here.'}</small>
            </div>
          </div>
        )}
      </section>

      <div className="sidebar-footer shrink-0">
        <button className="clear-chat flex w-full items-center gap-2.5" type="button" onClick={onClear} disabled={!canClear}>
          <Trash2 size={15} /> Clear chat
        </button>
        <p className="index-caption flex items-center gap-2"><Database size={13} /> Local document index</p>
      </div>
      {deletion && <DeleteDialog document={deletion} onRemove={remove} onClose={() => setDeletion(null)} />}
    </aside>
  )
}
