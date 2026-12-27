
import { useEffect, useRef, useState } from 'react'
import axios from 'axios'
import {
  Upload,
  FileText,
  Search,
  Plus,
  Trash2,
  Download,
  LoaderCircle,
  FolderOpen
} from 'lucide-react'
import './Documents.css'

const API = 'http://127.0.0.1:8000'

const authConfig = () => ({
  headers: {
    Authorization: `Bearer ${localStorage.getItem('cognitra_token')}`
  }
})

function Documents() {
  const [files, setFiles] = useState([])
  const [search, setSearch] = useState('')
  const [loading, setLoading] = useState(false)
  const [downloadingId, setDownloadingId] = useState(null)
  const [error, setError] = useState('')

  const fileRef = useRef(null)

  const loadDocuments = async () => {
    try {
      const response = await axios.get(
        `${API}/documents`,
        authConfig()
      )

      setFiles(response.data.documents || [])
      setError('')
    } catch (err) {
      setError(
        err.response?.data?.detail ||
        'Unable to load documents. Please check your login and backend.'
      )
    }
  }

  useEffect(() => {
    loadDocuments()
  }, [])

  const uploadFile = async (file) => {
    if (!file) return

    if (!file.name.toLowerCase().endsWith('.pdf')) {
      setError('Please select a PDF file.')
      return
    }

    const formData = new FormData()
    formData.append('file', file)

    setLoading(true)
    setError('')

    try {
      await axios.post(
  `${API}/upload`,
  formData,
  authConfig()
)

      await loadDocuments()

    } catch (err) {
      setError(
        err.response?.data?.detail ||
        err.message ||
        'Upload failed. Check your backend.'
      )
    } finally {
      setLoading(false)

      if (fileRef.current) {
        fileRef.current.value = ''
      }
    }
  }

  const downloadFile = async (file) => {
    setDownloadingId(file.id)
    setError('')

    try {
      const response = await axios.get(
        `${API}/documents/${file.id}/download`,
        {
          ...authConfig(),
          responseType: 'blob'
        }
      )

      const blob = new Blob([response.data], {
        type: 'application/pdf'
      })

      const url = window.URL.createObjectURL(blob)
      const link = document.createElement('a')

      link.href = url
      link.download = file.filename || 'document.pdf'

      document.body.appendChild(link)
      link.click()
      document.body.removeChild(link)

      window.URL.revokeObjectURL(url)

    } catch (err) {
      setError(
        err.response?.data?.detail ||
        'Unable to download PDF. Please try again.'
      )
    } finally {
      setDownloadingId(null)
    }
  }

  const deleteFile = async (id) => {
    const confirmed = window.confirm(
      'Are you sure you want to delete this document?'
    )

    if (!confirmed) return

    try {
      await axios.delete(
        `${API}/documents/${id}`,
        authConfig()
      )

      await loadDocuments()

    } catch (err) {
      setError(
        err.response?.data?.detail ||
        'Unable to delete document.'
      )
    }
  }

  const filteredFiles = files.filter(file =>
    (file.filename || '')
      .toLowerCase()
      .includes(search.toLowerCase())
  )

  return (
    <div className="documents-page">

      <div className="documents-header">
        <div>
          <h1>My Documents</h1>
          <p>Manage and search your uploaded documents.</p>
        </div>

        <button
          className="upload-button"
          onClick={() => fileRef.current?.click()}
          disabled={loading}
        >
          {loading ? (
            <LoaderCircle size={18} />
          ) : (
            <Upload size={18} />
          )}

          {loading ? 'Uploading...' : 'Upload PDF'}
        </button>

        <input
          ref={fileRef}
          type="file"
          accept=".pdf,application/pdf"
          hidden
          onChange={e => uploadFile(e.target.files?.[0])}
        />
      </div>

      {error && (
        <p className="error-message">{error}</p>
      )}

      <div className="documents-toolbar">
        <div className="search-box">
          <Search size={18} />

          <input
            type="text"
            placeholder="Search documents..."
            value={search}
            onChange={e => setSearch(e.target.value)}
          />
        </div>
      </div>

      <div className="documents-list">

        {filteredFiles.length === 0 ? (

          <div className="empty-documents">
            <FolderOpen size={42} />

            <h3>
              {files.length === 0
                ? 'No documents yet'
                : 'No matching documents'}
            </h3>

            <p>Upload a PDF to get started.</p>

            <button onClick={() => fileRef.current?.click()}>
              <Plus size={17} />
              Add Document
            </button>
          </div>

        ) : (

          filteredFiles.map(file => (
            <div className="managed-document" key={file.id}>

              <FileText size={25} />

              <div className="document-info">
                <strong>{file.filename}</strong>
                <span>
                  {file.upload_date || 'Uploaded document'}
                </span>
              </div>

              <button
                type="button"
                title="Download document"
                onClick={() => downloadFile(file)}
                disabled={downloadingId === file.id}
              >
                {downloadingId === file.id ? (
                  <LoaderCircle size={19} />
                ) : (
                  <Download size={19} />
                )}
              </button>

              <button
                type="button"
                title="Delete document"
                onClick={() => deleteFile(file.id)}
              >
                <Trash2 size={18} />
              </button>

            </div>
          ))

        )}

      </div>
    </div>
  )
}

export default Documents
