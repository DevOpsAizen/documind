import { ChevronRight, CircleAlert, LoaderCircle } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import Composer from './components/Composer.jsx'
import Sidebar from './components/Sidebar.jsx'
import Thread from './components/Thread.jsx'
import Welcome from './components/Welcome.jsx'
import WorkspaceHeader from './components/WorkspaceHeader.jsx'
import { useChat } from './hooks/useChat.js'
import { useDocuments } from './hooks/useDocuments.js'
import { useHealth } from './hooks/useHealth.js'

export default function App() {
  const { health, offline } = useHealth()
  const library = useDocuments()
  const chat = useChat()
  const [draft, setDraft] = useState('')
  const [composerIssue, setComposerIssue] = useState(null)
  const [drawerOpen, setDrawerOpen] = useState(false)
  const composerRef = useRef(null)
  const fileRef = useRef(null)
  const menuRef = useRef(null)
  const closeRef = useRef(null)
  const scrollRef = useRef(null)
  const canBrowse = !library.listState.loading && !library.activity
  const availableIds = library.listState.loading || library.listState.error
    ? null : new Set(library.documents.map((document) => document.id))
  const hasUploadNotice = library.uploadNotice || library.jobs.some((job) => job.status === 'error')

  useEffect(() => {
    const viewport = scrollRef.current
    viewport.scrollTop = chat.messages.length ? viewport.scrollHeight : 0
  }, [chat.messages, chat.waiting, chat.error])

  useEffect(() => {
    function preventFileNavigation(event) {
      if (Array.from(event.dataTransfer.types).includes('Files')) event.preventDefault()
    }
    window.addEventListener('dragover', preventFileNavigation)
    window.addEventListener('drop', preventFileNavigation)
    return () => {
      window.removeEventListener('dragover', preventFileNavigation)
      window.removeEventListener('drop', preventFileNavigation)
    }
  }, [])

  useEffect(() => {
    if (!drawerOpen) return undefined
    closeRef.current?.focus()
    const media = window.matchMedia('(max-width: 767px)')
    function onResize(event) {
      if (!event.matches) setDrawerOpen(false)
    }
    function onKeyDown(event) {
      if (event.key === 'Escape' && !document.querySelector('.delete-dialog[open]')) {
        setDrawerOpen(false)
        requestAnimationFrame(() => menuRef.current?.focus())
      }
    }
    media.addEventListener('change', onResize)
    window.addEventListener('keydown', onKeyDown)
    return () => {
      media.removeEventListener('change', onResize)
      window.removeEventListener('keydown', onKeyDown)
    }
  }, [drawerOpen])

  function closeDrawer() {
    setDrawerOpen(false)
    requestAnimationFrame(() => menuRef.current?.focus())
  }

  function updateDraft(value) {
    setDraft(value)
    setComposerIssue(null)
  }

  function pickExample(prompt) {
    updateDraft(prompt)
    requestAnimationFrame(() => {
      composerRef.current?.focus()
      const placeholder = prompt.indexOf('[topic]')
      if (placeholder >= 0) composerRef.current?.setSelectionRange(placeholder, placeholder + 7)
    })
  }

  function startChat() {
    chat.clear()
    updateDraft('')
    setDrawerOpen(false)
    requestAnimationFrame(() => composerRef.current?.focus())
  }

  function submit() {
    const question = draft.trim()
    if (!question || chat.waiting) return
    if (!library.documents.length && !library.listState.error) {
      const detail = library.listState.loading || library.activity
        ? 'Wait until a PDF is ready to ask a question.'
        : 'Upload a PDF before asking a question.'
      setComposerIssue(detail)
      return
    }
    chat.send(question)
    updateDraft('')
  }

  function browse() {
    if (canBrowse) fileRef.current?.click()
  }

  function uploadFiles(files) {
    library.upload(files, health)
    setComposerIssue(null)
  }

  return (
    <div className="workspace-shell flex h-dvh min-h-0 w-full overflow-hidden">
      <input
        type="file"
        accept=".pdf,application/pdf"
        multiple
        hidden
        ref={fileRef}
        onChange={(event) => {
          uploadFiles(Array.from(event.target.files))
          event.target.value = ''
        }}
      />
      {drawerOpen && <button className="drawer-scrim" type="button" tabIndex={-1} aria-label="Dismiss sidebar" onClick={closeDrawer} />}
      <Sidebar
        drawerOpen={drawerOpen}
        closeRef={closeRef}
        onClose={closeDrawer}
        onNewChat={startChat}
        onClear={startChat}
        canClear={!!(draft || chat.messages.length || chat.waiting)}
        onBrowse={browse}
        onFiles={uploadFiles}
        library={library}
        health={health}
      />
      <main className="workspace-main flex min-w-0 flex-1 flex-col" inert={drawerOpen || undefined}>
        <WorkspaceHeader
          health={health}
          offline={offline}
          count={library.documents.length}
          drawerOpen={drawerOpen}
          onOpen={() => setDrawerOpen(true)}
          menuRef={menuRef}
        />
        <div className="chat-scroll min-h-0 flex-1 overflow-y-auto" ref={scrollRef}>
          {chat.messages.length ? (
            <Thread
              messages={chat.messages}
              waiting={chat.waiting}
              error={chat.error}
              onRetry={() => chat.send(chat.error.question, { retry: true })}
              availableIds={availableIds}
            />
          ) : <Welcome onSelect={pickExample} />}
        </div>
        {(library.activity || hasUploadNotice) && (
          <button className="mobile-activity" type="button" onClick={() => setDrawerOpen(true)}>
            {library.activity ? <LoaderCircle size={15} className="animate-spin" /> : <CircleAlert size={15} />}
            <span className="grow text-left">{library.activity ? 'Uploading or indexing PDFs' : 'Review upload notices'}</span>
            <ChevronRight size={16} />
          </button>
        )}
        <Composer
          inputRef={composerRef}
          draft={draft}
          onChange={updateDraft}
          onSubmit={submit}
          onBrowse={browse}
          canBrowse={canBrowse}
          waiting={chat.waiting}
          issue={composerIssue}
        />
      </main>
    </div>
  )
}
