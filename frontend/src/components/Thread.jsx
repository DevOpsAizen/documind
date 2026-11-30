import { CircleAlert, RotateCcw, Sparkles, UserRound } from 'lucide-react'
import Sources from './Sources.jsx'

const clock = new Intl.DateTimeFormat(undefined, { hour: 'numeric', minute: '2-digit' })

export default function Thread({ messages, waiting, error, onRetry, availableIds }) {
  return (
    <div className="thread" role="log" aria-label="Conversation">
      {messages.map((message) => {
        const assistant = message.role === 'assistant'
        return (
          <article className={`message ${assistant ? 'message-assistant' : 'message-user'}`} key={message.id}>
            <span className="message-avatar" aria-hidden="true">
              {assistant ? <Sparkles size={16} /> : <UserRound size={16} />}
            </span>
            <div className="message-body">
              <div className="message-meta">
                <span>{assistant ? 'DocuMind' : 'You'}</span>
                <time dateTime={message.sentAt}>{clock.format(new Date(message.sentAt))}</time>
              </div>
              <div className="message-bubble">{message.text}</div>
              {message.sources.length > 0 && <Sources sources={message.sources} availableIds={availableIds} />}
            </div>
          </article>
        )
      })}
      {waiting && (
        <div className="message message-assistant" role="status">
          <span className="message-avatar" aria-hidden="true"><Sparkles size={16} /></span>
          <div className="message-body">
            <div className="message-meta"><span>DocuMind</span></div>
            <div className="message-bubble thinking">
              <span className="typing-dots" aria-hidden="true"><i /><i /><i /></span>
              Searching your documents...
            </div>
          </div>
        </div>
      )}
      {error && (
        <div className="chat-error" role="alert">
          <CircleAlert size={17} className="shrink-0" />
          <div className="min-w-0 grow"><strong>Couldn't get an answer</strong><p>{error.detail}</p></div>
          <button type="button" className="retry-answer" onClick={onRetry}><RotateCcw size={14} /> Retry</button>
        </div>
      )}
    </div>
  )
}
