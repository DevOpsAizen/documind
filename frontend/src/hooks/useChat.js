import { useEffect, useRef, useState } from 'react'
import { askQuestion, errorMessage } from '../services/api.js'

const historyKey = 'documind.chat.v1'

function readHistory() {
  try {
    const messages = JSON.parse(sessionStorage.getItem(historyKey))
    if (Array.isArray(messages)) {
      return messages.filter((item) => (
        ['user', 'assistant'].includes(item?.role)
        && typeof item.id === 'string'
        && typeof item.text === 'string'
        && Number.isFinite(Date.parse(item.sentAt))
        && Array.isArray(item.sources)
        && item.sources.every((source) => typeof source?.chunk_id === 'string')
      ))
    }
  } catch {
    // Chat still works when storage is disabled or its contents are unreadable.
  }
  return []
}

function message(role, text, sources = []) {
  const sentAt = new Date().toISOString()
  return { id: `${role}-${sentAt}`, role, text, sources, sentAt }
}

export function useChat() {
  const [messages, setMessages] = useState(readHistory)
  const [waiting, setWaiting] = useState(false)
  const [error, setError] = useState(null)
  const activeRequest = useRef(null)

  useEffect(() => {
    try {
      if (messages.length) sessionStorage.setItem(historyKey, JSON.stringify(messages))
      else sessionStorage.removeItem(historyKey)
    } catch {
      // Keep the conversation in memory if browser storage is unavailable.
    }
  }, [messages])

  useEffect(() => () => activeRequest.current?.abort(), [])

  async function send(question, { retry = false } = {}) {
    if (activeRequest.current || !question) return
    const request = new AbortController()
    activeRequest.current = request
    setError(null)
    setWaiting(true)
    if (!retry) setMessages((current) => [...current, message('user', question)])

    try {
      const answer = await askQuestion(question, request.signal)
      if (!request.signal.aborted) {
        setMessages((current) => [...current, message('assistant', answer.answer, answer.sources)])
      }
    } catch (failure) {
      if (!request.signal.aborted) {
        setError({ question, detail: errorMessage(failure, 'Could not get an answer. Please retry.') })
      }
    } finally {
      if (activeRequest.current === request) {
        activeRequest.current = null
        setWaiting(false)
      }
    }
  }

  function clear() {
    activeRequest.current?.abort()
    activeRequest.current = null
    setMessages([])
    setError(null)
    setWaiting(false)
  }

  return { messages, waiting, error, send, clear }
}
