import { AlignLeft, ArrowUpRight, ChartNoAxesCombined, FileText, Layers3, Search, Sparkles } from 'lucide-react'
import { createElement } from 'react'

const examples = [
  { prompt: 'Summarize this document.', hint: 'Get the big picture in a few lines', icon: AlignLeft, tone: 'violet' },
  { prompt: 'What are the main findings?', hint: 'Pull out the most important results', icon: ChartNoAxesCombined, tone: 'blue' },
  { prompt: 'Explain the important concepts.', hint: 'Break down the ideas in plain language', icon: Layers3, tone: 'green' },
  { prompt: 'What does the document say about [topic]?', hint: 'Look up a specific detail', icon: Search, tone: 'amber' },
]

export default function Welcome({ onSelect }) {
  return (
    <section className="welcome" aria-labelledby="welcome-title">
      <div className="hero-art" aria-hidden="true">
        <span className="hero-orbit" />
        <span className="hero-page"><FileText size={39} strokeWidth={1.55} /></span>
        <span className="hero-spark"><Sparkles size={22} strokeWidth={1.9} /></span>
        <span className="hero-cross">+</span>
        <span className="hero-point" />
      </div>
      <p className="welcome-kicker"><Sparkles size={13} aria-hidden="true" /> Document-grounded AI</p>
      <h1 id="welcome-title">Ask your <span>documents.</span></h1>
      <p className="welcome-intro">
        Upload PDFs and ask questions about them. Get clear answers with page citations you can check.
      </p>

      <div className="starters">
        <h2 className="section-label starter-label">Start with a question</h2>
        <div className="starter-grid grid gap-2.5 sm:grid-cols-2">
          {examples.map(({ prompt, hint, icon, tone }) => (
            <button className="starter-card" type="button" key={prompt} onClick={() => onSelect(prompt)}>
              <span className="starter-icon" data-tone={tone}>{createElement(icon, { size: 17, strokeWidth: 2 })}</span>
              <span className="starter-copy">
                <span className="starter-prompt">{prompt}</span>
                <span className="starter-hint">{hint}</span>
              </span>
              <ArrowUpRight className="starter-arrow" size={15} aria-hidden="true" />
            </button>
          ))}
        </div>
      </div>
    </section>
  )
}
