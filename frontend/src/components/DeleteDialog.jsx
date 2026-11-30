import { LoaderCircle, Trash2 } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { errorMessage } from '../services/api.js'

export default function DeleteDialog({ document, onRemove, onClose }) {
  const ref = useRef(null)
  const [pending, setPending] = useState(false)
  const [issue, setIssue] = useState(null)

  useEffect(() => {
    const dialog = ref.current
    dialog.showModal()
    return () => dialog.close()
  }, [])

  async function remove() {
    if (pending) return
    setPending(true)
    setIssue(null)
    try {
      await onRemove(document.id)
      onClose()
    } catch (failure) {
      setIssue(errorMessage(failure, 'Could not remove this PDF. Please retry.'))
      setPending(false)
    }
  }

  return (
    <dialog
      className="delete-dialog"
      ref={ref}
      aria-labelledby="delete-title"
      aria-describedby="delete-description"
      onCancel={(event) => { event.preventDefault(); if (!pending) onClose() }}
    >
      <div className="delete-icon"><Trash2 size={20} /></div>
      <h2 id="delete-title">Remove this PDF?</h2>
      <p id="delete-description">
        <strong>{document.name}</strong> and its search index will be removed. Existing answers will stay in this chat.
      </p>
      {issue && <p className="delete-issue" role="alert">{issue}</p>}
      <div className="delete-actions flex justify-end gap-2.5">
        <button type="button" className="cancel-button" onClick={onClose} disabled={pending} autoFocus>Cancel</button>
        <button type="button" className="delete-button" onClick={remove} disabled={pending}>
          {pending ? <><LoaderCircle size={15} className="animate-spin" /> Removing...</> : 'Remove PDF'}
        </button>
      </div>
    </dialog>
  )
}
