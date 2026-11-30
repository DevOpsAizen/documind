import { CloudUpload } from 'lucide-react'
import { useState } from 'react'

function hasFiles(event) {
  return Array.from(event.dataTransfer.types).includes('Files')
}

export default function UploadZone({ onBrowse, onFiles, disabled, maxSize }) {
  const [dragging, setDragging] = useState(false)

  return (
    <div
      className="upload-target"
      onDragEnter={(event) => {
        if (!hasFiles(event)) return
        event.preventDefault()
        if (!disabled) setDragging(true)
      }}
      onDragOver={(event) => {
        if (!hasFiles(event)) return
        event.preventDefault()
        event.dataTransfer.dropEffect = disabled ? 'none' : 'copy'
      }}
      onDragLeave={() => setDragging(false)}
      onDrop={(event) => {
        if (!hasFiles(event)) return
        event.preventDefault()
        setDragging(false)
        if (!disabled) onFiles(Array.from(event.dataTransfer.files))
      }}
    >
      <button type="button" className="upload-zone" data-dragging={dragging} onClick={onBrowse} disabled={disabled}>
        <span className="upload-icon"><CloudUpload size={20} /></span>
        <span className="upload-title">{dragging ? 'Drop to upload' : 'Upload PDFs'}</span>
        <span className="upload-hint">Drag &amp; drop or click to browse</span>
        <span className="upload-limit">PDF only{maxSize && ` / up to ${maxSize} MB each`}</span>
      </button>
    </div>
  )
}
