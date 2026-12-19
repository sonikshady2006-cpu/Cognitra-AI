import { useRef, useState } from 'react'
import axios from 'axios'
import {
  Upload, FileText, Search, Plus, Trash2,
  Download, CheckCircle, LoaderCircle, FolderOpen
} from 'lucide-react'
import './Documents.css'

function Documents() {
  const [files, setFiles] = useState([])
  const [search, setSearch] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const fileRef = useRef(null)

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
      const response = await axios.post(
        'http://127.0.0.1:8000/upload',
        formData
      )

      setFiles(prev => [
        {
          id: Date.now(),
          name: file.name,
          size: (file.size / (1024 * 1024)).toFixed(2) + ' MB',
          date: new Date().toLocaleDateString(),
          file,
          result: response.data
        },
        ...prev
      ])
    } catch (err) {
      setError(
        err.response?.data?.detail ||
        err.message ||
        'Upload failed. Check your backend.'
      )
    } finally {
      setLoading(false)
      if (fileRef.current) fileRef.current.value = ''
    }
  }

  const deleteFile = (id) => {
    setFiles(prev => prev.filter(file => file.id !== id))
  }

  const downloadFile = (file) => {
    const url = URL.createObjectURL(file.file)
    const link = document.createElement('a')
    link.href = url
    link.download = file.name
    link.click()
    URL.revokeObjectURL(url)
  }

  const filteredFiles = files.filter(file =>
    file.name.toLowerCase().includes(search.toLowerCase())
  )

  return (
    <div className="documents-page">

      <div className="documents-header">
        <div>
          <span className="documents-eyebrow">
            YOUR KNOWLEDGE COLLECTION
          </span>
          <h1>My Documents</h1>
          <p>Manage and organize your personal knowledge library.</p>
        </div>

        <button
          className="document-upload-button"
          onClick={() => fileRef.current.click()}
          disabled={loading}
        >
          <Plus size={18} /> Upload PDF
        </button>
      </div>

      <input
        ref={fileRef}
        type="file"
        accept=".pdf,application/pdf"
        hidden
        onChange={e => uploadFile(e.target.files[0])}
      />

      <div
        className="document-dropzone"
        onDragOver={e => e.preventDefault()}
        onDrop={e => {
          e.preventDefault()
          uploadFile(e.dataTransfer.files[0])
        }}
      >
        <div className="dropzone-icon">
          <Upload size={28} />
        </div>

        <h2>Upload your documents</h2>
        <p>Drag and drop a PDF here or select a file from your device.</p>

        <button
          onClick={() => fileRef.current.click()}
          disabled={loading}
        >
          Select PDF
        </button>

        <small>PDF files only</small>

        {loading && (
          <div className="upload-loading">
            <LoaderCircle size={17} />
            Uploading and processing your document...
          </div>
        )}
      </div>

      {error && <div className="document-error">{error}</div>}

      <div className="document-library-heading">
        <div>
          <h2>Uploaded documents</h2>
          <p>{files.length} documents uploaded in this session</p>
        </div>
      </div>

      <div className="document-search">
        <Search size={18} />
        <input
          type="text"
          placeholder="Search your documents..."
          value={search}
          onChange={e => setSearch(e.target.value)}
        />
      </div>

      {filteredFiles.length === 0 ? (
        <div className="empty-documents">
          <FolderOpen size={42} />
          <h3>No documents found</h3>
          <p>Upload a PDF to start building your knowledge library.</p>
        </div>
      ) : (
        <div className="managed-document-list">
          {filteredFiles.map(file => (
            <div className="managed-document" key={file.id}>
              <div className="managed-file-icon">
                <FileText size={24} />
              </div>

              <div className="managed-file-info">
                <strong>{file.name}</strong>
                <span>{file.size} · {file.date}</span>
                <small>
                  <CheckCircle size={13} /> Uploaded successfully
                </small>
              </div>

              <div className="managed-file-actions">
                <button
                  title="Download"
                  onClick={() => downloadFile(file)}
                >
                  <Download size={18} />
                </button>

                <button
                  title="Remove from this view"
                  onClick={() => deleteFile(file.id)}
                >
                  <Trash2 size={18} />
                </button>
              </div>
            </div>
          ))}
        </div>
      )}

      <p className="document-footnote">
        Uploaded files are stored by your backend. This page currently
        displays uploads from the current browser session only.
      </p>

    </div>
  )
}

export default Documents