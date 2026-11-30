import { useEffect, useState } from 'react'
import { getHealth } from '../services/api.js'

export function useHealth() {
  const [state, setState] = useState({ health: null, offline: false })

  useEffect(() => {
    let request
    async function refresh() {
      request?.abort()
      const current = new AbortController()
      request = current
      try {
        const health = await getHealth(current.signal)
        if (!current.signal.aborted) setState({ health, offline: false })
      } catch {
        if (!current.signal.aborted) setState((previous) => ({ ...previous, offline: true }))
      }
    }

    refresh()
    const interval = window.setInterval(refresh, 60000)
    return () => {
      request?.abort()
      window.clearInterval(interval)
    }
  }, [])

  return state
}
