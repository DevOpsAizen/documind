import { ArrowUp, CircleAlert, LoaderCircle, Paperclip } from 'lucide-react'
import { useLayoutEffect } from 'react'

export default function Composer({ inputRef, draft, onChange, onSubmit, onBrowse, canBrowse, waiting, issue }) {
  useLayoutEffect(() => {
    const input = inputRef.current
    input.style.height = 'auto'
    input.style.height = `${Math.min(input.scrollHeight, 144)}px`
  }, [draft, inputRef])

  function onKeyDown(event) {
    if (event.key === 'Enter' && !event.shiftKey && !event.nativeEvent.isComposing) {
      event.preventDefault()
      onSubmit()
    }
  }

  return (
    <footer className="composer-dock shrink-0">
      <form className="composer-form" onSubmit={(event) => { event.preventDefault(); onSubmit() }}>
        <label htmlFor="question" className="sr-only">Ask a question about your documents</label>
        <textarea
          id="question"
          ref={inputRef}
          value={draft}
          onChange={(event) => onChange(event.target.value)}
          onKeyDown={onKeyDown}
          rows={1}
          maxLength={2000}
          placeholder="Ask a question about your documents..."
          aria-describedby={issue ? 'composer-issue' : undefined}
        />
        <div className="composer-tools flex items-center justify-between gap-3">
          <button type="button" className="attach-button icon-button" onClick={onBrowse} disabled={!canBrowse} aria-label="Attach PDFs" title="Attach PDFs">
            <Paperclip size={19} />
          </button>
          <button type="submit" className="send-button" disabled={waiting || !draft.trim()} aria-label="Send question" title="Send question">
            {waiting ? <LoaderCircle className="animate-spin" size={18} /> : <ArrowUp size={20} strokeWidth={2.4} />}
          </button>
        </div>
      </form>
      {issue ? (
        <p className="composer-issue" id="composer-issue" role="alert"><CircleAlert size={13} /> {issue}</p>
      ) : (
        <div className="composer-note">
          <span>Answers use text from your PDFs.</span>
          <span className="key-hint"><kbd>Enter</kbd> to send <span className="note-dot" /> <kbd>Shift + Enter</kbd> for a new line</span>
        </div>
      )}
    </footer>
  )
}
