import { ArrowUpRight, Link2 } from 'lucide-react'
import { documentUrl } from '../services/api.js'

export default function Sources({ sources, availableIds }) {
  return (
    <section className="sources-panel" aria-label="Answer sources">
      <h3 className="sources-label section-label"><Link2 size={15} /> Sources <span>{sources.length}</span></h3>
      <ol className="source-list">
        {sources.map((source, index) => {
          const available = !availableIds || availableIds.has(source.document_id)
          const nameAndPage = (
            <>
              <span className="source-filename truncate" title={source.document_name}>{source.document_name}</span>
              <span className="source-page">Page {source.page_number}</span>
            </>
          )
          return (
            <li className="source-card" key={source.chunk_id}>
              <span className="source-number" aria-hidden="true">{String(index + 1).padStart(2, '0')}</span>
              <div className="min-w-0">
                {available ? (
                  <a
                    className="source-title"
                    href={documentUrl(source.document_id, source.page_number)}
                    target="_blank"
                    rel="noopener noreferrer"
                    aria-label={`Open ${source.document_name} at page ${source.page_number} (new tab)`}
                  >
                    {nameAndPage}<ArrowUpRight size={14} className="shrink-0" />
                  </a>
                ) : (
                  <div className="source-title source-removed">{nameAndPage}<span>PDF removed</span></div>
                )}
                <blockquote>{source.snippet}</blockquote>
              </div>
            </li>
          )
        })}
      </ol>
    </section>
  )
}
