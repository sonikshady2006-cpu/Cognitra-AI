
import { useEffect, useState } from 'react'

import Chat from './pages/Chat'
import Documents from './pages/Documents'
import SettingsPage from './pages/Settings'

import {
  LayoutDashboard,
  MessageSquare,
  Files,
  Settings as SettingsIcon,
  Plus,
  FileText,
  Clock,
  Sparkles,
  ArrowUpRight,
  Menu,
  X,
  Database
} from 'lucide-react'

import './App.css'

const API = 'http://127.0.0.1:8001'

const navigation = [
  { name: 'Dashboard', icon: LayoutDashboard },
  { name: 'AI Assistant', icon: MessageSquare },
  { name: 'My Documents', icon: Files }
]

function App() {
  const [active, setActive] = useState('Dashboard')
  const [mobileMenu, setMobileMenu] = useState(false)

  const [documents, setDocuments] = useState([])
  const [conversationCount, setConversationCount] = useState(0)
  const [loadingDashboard, setLoadingDashboard] = useState(true)
  const [backendError, setBackendError] = useState('')

  // Load dashboard information without authentication
  async function loadDashboard() {
    try {
      setLoadingDashboard(true)
      setBackendError('')

      const [documentResponse, conversationResponse] =
        await Promise.all([
          fetch(`${API}/documents`),
          fetch(`${API}/conversations`)
        ])

      if (!documentResponse.ok || !conversationResponse.ok) {
        throw new Error('Could not load dashboard information.')
      }

      const documentData = await documentResponse.json()
      const conversationData = await conversationResponse.json()

      setDocuments(
        Array.isArray(documentData)
          ? documentData
          : documentData.documents || []
      )

      const chats = Array.isArray(conversationData)
        ? conversationData
        : conversationData.conversations || []

      setConversationCount(chats.length)

    } catch (error) {
      console.error('Dashboard error:', error)
      setBackendError(error.message)
    } finally {
      setLoadingDashboard(false)
    }
  }

  useEffect(() => {
    loadDashboard()
  }, [])

  return (
    <div className="app-layout">

      {/* SIDEBAR */}

      <aside className={`sidebar ${mobileMenu ? 'sidebar-open' : ''}`}>

        <div className="brand">
          <div className="brand-icon">
            <Sparkles size={24} />
          </div>

          <div>
            <h2>Cognitra<span> AI</span></h2>
            <p>YOUR AI MEMORY SPACE</p>
          </div>

          <button
            className="close-menu"
            onClick={() => setMobileMenu(false)}
          >
            <X size={20} />
          </button>
        </div>

        <div className="workspace">
          <span className="workspace-icon">
            <Database size={18} />
          </span>

          <div>
            <strong>My Workspace</strong>
            <small>Personal space</small>
          </div>
        </div>

        <p className="nav-heading">WORKSPACE</p>

        <nav className="navigation">
          {navigation.map(({ name, icon: Icon }) => (
            <button
              key={name}
              className={`nav-item ${active === name ? 'active' : ''}`}
              onClick={() => {
                setActive(name)
                setMobileMenu(false)
              }}
            >
              <Icon size={19} />
              <span>{name}</span>

              {name === 'AI Assistant' && (
                <span className="new-tag">AI</span>
              )}
            </button>
          ))}
        </nav>

        <p className="nav-heading tools-heading">PREFERENCES</p>

        <button
          className={`nav-item ${active === 'Settings' ? 'active' : ''}`}
          onClick={() => {
            setActive('Settings')
            setMobileMenu(false)
          }}
        >
          <SettingsIcon size={19} />
          <span>Settings</span>
        </button>

        <div className="sidebar-bottom">

          <div className="upgrade-card">
            <div className="upgrade-icon">
              <Sparkles size={20} />
            </div>

            <strong>Your knowledge, organized.</strong>
            <p>Make the most of your personal AI memory.</p>
          </div>

          <div className="profile">
            <div className="avatar">C</div>

            <div className="profile-info">
              <strong>Cognitra AI</strong>
              <small>Personal workspace</small>
            </div>
          </div>

        </div>
      </aside>

      {/* MAIN CONTENT */}

      <main className="main-content">

        <header className="topbar">

          <button
            className="mobile-menu"
            onClick={() => setMobileMenu(true)}
          >
            <Menu size={23} />
          </button>

          <div className="breadcrumb">
            Workspace <span>/</span> <strong>{active}</strong>
          </div>

        </header>

        <div className="dashboard">

          {active === 'AI Assistant' ? (

            <Chat key="assistant" />

          ) : active === 'My Documents' ? (

            <Documents key="documents" />

          ) : active === 'Settings' ? (

            <SettingsPage />

          ) : (

            <>

              {/* WELCOME SECTION */}

              <section className="welcome-section">

                <div>
                  <div className="welcome-label">
                    <Sparkles size={15} />
                    YOUR PERSONAL KNOWLEDGE SPACE
                  </div>

                  <h1>
                    Welcome to your <span>AI workspace.</span>
                  </h1>

                  <p>
                    Everything you save, remember and discover —
                    all in one place.
                  </p>
                </div>

                <button
                  className="primary-button"
                  onClick={() => setActive('My Documents')}
                >
                  <Plus size={19} /> Upload Document
                </button>

              </section>

              {/* DASHBOARD ERROR */}

              {backendError && (
                <p style={{
                  color: '#c45b5b',
                  marginBottom: '15px'
                }}>
                  {backendError}
                  <button
                    onClick={loadDashboard}
                    style={{ marginLeft: '10px' }}
                  >
                    Retry
                  </button>
                </p>
              )}

              {/* STATISTICS */}

              <section className="stats-grid">

                <div className="stat-card">

                  <div className="stat-top">
                    <div className="stat-icon purple-bg">
                      <Files size={21} />
                    </div>

                    <span className="stat-label">YOUR LIBRARY</span>
                  </div>

                  <h2>
                    {loadingDashboard ? '...' : documents.length}
                  </h2>

                  <p>Total documents</p>

                  <div className="stat-footer">
                    Your saved documents
                  </div>

                </div>

                <div className="stat-card">

                  <div className="stat-top">
                    <div className="stat-icon blue-bg">
                      <MessageSquare size={21} />
                    </div>

                    <span className="stat-label">AI ACTIVITY</span>
                  </div>

                  <h2>
                    {loadingDashboard ? '...' : conversationCount}
                  </h2>

                  <p>Saved conversations</p>

                  <div className="stat-footer">
                    Your AI chat history
                  </div>

                </div>

              </section>

              {/* AI BANNER */}

              <section className="ai-banner">

                <div className="ai-banner-content">

                  <div className="ai-pill">
                    <Sparkles size={14} /> POWERED BY AI
                  </div>

                  <h2>
                    Your documents have answers.
                    <br />
                    Let's discover them.
                  </h2>

                  <p>
                    Ask questions and explore information
                    across your saved documents.
                  </p>

                  <button onClick={() => setActive('AI Assistant')}>
                    Start asking <ArrowUpRight size={18} />
                  </button>

                </div>

                <div className="ai-art">
                  <div className="art-circle circle-one" />
                  <div className="art-circle circle-two" />

                  <div className="art-center">
                    <Sparkles size={48} />
                  </div>

                  <div className="floating-icon">
                    <FileText size={25} />
                  </div>
                </div>

              </section>

              {/* RECENT DOCUMENTS */}

              <section className="documents-section">

                <div className="section-heading">

                  <div>
                    <h2>Recent documents</h2>
                    <p>Your latest uploaded documents.</p>
                  </div>

                  <button
                    className="view-all"
                    onClick={() => setActive('My Documents')}
                  >
                    View library <ArrowUpRight size={16} />
                  </button>

                </div>

                {loadingDashboard ? (

                  <p>Loading documents...</p>

                ) : documents.length === 0 ? (

                  <p>No documents uploaded yet. Upload your first PDF.</p>

                ) : (

                  documents.slice(0, 4).map(doc => (

                    <div
                      key={doc.id}
                      className="document-item"
                      style={{
                        display: 'flex',
                        alignItems: 'center',
                        gap: '12px',
                        padding: '14px',
                        marginTop: '10px',
                        background: '#ffffff',
                        borderRadius: '12px',
                        border: '1px solid #eeeaf5'
                      }}
                    >
                      <FileText size={22} />

                      <div>
                        <strong>{doc.filename}</strong>

                        <p style={{
                          fontSize: '12px',
                          marginTop: '4px'
                        }}>
                          {doc.upload_date || doc.uploaded_at || 'Uploaded document'}
                        </p>
                      </div>

                    </div>

                  ))

                )}

              </section>

              {/* UPLOAD SECTION */}

              <section className="upload-section">

                <div className="upload-content">

                  <div className="upload-symbol">
                    <Clock size={24} />
                  </div>

                  <div>
                    <h3>Continue building your knowledge library</h3>

                    <p>
                      Manage your PDFs and ask questions
                      about their contents.
                    </p>
                  </div>

                </div>

                <button
                  className="secondary-button"
                  onClick={() => setActive('My Documents')}
                >
                  <Plus size={18} /> Add documents
                </button>

              </section>

              <footer className="footer">
                <span>© 2026 Cognitra AI</span>
                <span>Intelligence for your knowledge.</span>
              </footer>

            </>

          )}

        </div>
      </main>
    </div>
  )
}

export default App
