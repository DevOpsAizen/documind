import { useEffect, useRef, useState } from 'react'
import { deleteDocument, errorMessage, getDocuments, uploadDocument } from '../services/api.js'

export function useDocuments() {
  const [documents, setDocuments] = useState([])
  const [listState, setListState] = useState({ loading: true, error: null, attempt: 0 })
  const [jobs, setJobs] = useState([])
  const [uploadNotice, setUploadNotice] = useState(null)
  const uploadRunning = useRef(false)
  const sequence = useRef(0)

  useEffect(() => {
    const request = new AbortController()
    getDocuments(request.signal)
      .then((result) => {
        if (request.signal.aborted) return
        setDocuments(result)
        setListState((current) => ({ ...current, loading: false }))
      })
      .catch((failure) => {
        if (request.signal.aborted) return
        setListState((current) => ({
          ...current,
          loading: false,
          error: errorMessage(failure, 'Could not load your documents.'),
        }))
      })
    return () => request.abort()
  }, [listState.attempt])

  function reload() {
    if (!uploadRunning.current) {
      setListState((current) => ({ loading: true, error: null, attempt: current.attempt + 1 }))
    }
  }

  function updateJob(id, changes) {
    setJobs((current) => current.map((job) => (
      job.id === id && job.status !== 'error' ? { ...job, ...changes } : job
    )))
  }

  function dismissJob(id) {
    setJobs((current) => current.filter((job) => job.id !== id))
  }

  async function upload(files, health) {
    if (!files.length || listState.loading || uploadRunning.current) return
    const limit = health?.max_files_per_upload ?? 8
    if (files.length > limit) {
      setUploadNotice(`Select up to ${limit} files at a time.`)
      return
    }
    setUploadNotice(null)
    const maxBytes = health?.max_upload_bytes
    const batch = files.map((file) => {
      let detail = null
      if (!/\.pdf$/i.test(file.name)) detail = 'Only PDF files can be uploaded.'
      else if (maxBytes && file.size > maxBytes) detail = `Choose a PDF up to ${maxBytes / 1048576} MB.`
      return { file, id: ++sequence.current, name: file.name, status: detail ? 'error' : 'queued', detail }
    })
    setJobs(batch.map(({ id, name, status, detail }) => ({ id, name, status, detail })))
    uploadRunning.current = true
    for (const { id, file, status } of batch) {
      if (status === 'error') continue
      updateJob(id, { status: 'uploading', progress: 0 })
      try {
        const uploaded = await uploadDocument(file, ({ progress }) => {
          if (progress >= 1) updateJob(id, { status: 'indexing', progress: undefined })
          else updateJob(id, { progress: progress == null ? undefined : Math.floor(progress * 100) })
        })
        setDocuments((current) => [uploaded, ...current.filter((doc) => doc.id !== uploaded.id)])
        dismissJob(id)
      } catch (failure) {
        updateJob(id, {
          status: 'error',
          detail: errorMessage(failure, 'Could not upload this PDF.'),
        })
      }
    }
    uploadRunning.current = false
  }

  async function remove(id) {
    try {
      await deleteDocument(id)
    } catch (failure) {
      if (failure.response?.status !== 404) throw failure
    }
    setDocuments((current) => current.filter((document) => document.id !== id))
  }

  return {
    documents, listState, reload, upload, remove, jobs, dismissJob,
    activity: jobs.some((job) => job.status !== 'error'),
    uploadNotice, dismissNotice: () => setUploadNotice(null),
  }
}
