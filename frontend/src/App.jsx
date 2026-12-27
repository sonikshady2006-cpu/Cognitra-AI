
import { useEffect, useState } from 'react'
import axios from 'axios'

import Chat from './pages/Chat'
import Documents from './pages/Documents'
import SettingsPage from './pages/Settings'
import Login from './pages/Login'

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
  MoreHorizontal,
  Menu,
  X,
  Database
} from 'lucide-react'

import './App.css'

const API = 'http://127.0.0.1:8000'

const navigation = [
  { name: 'Dashboard', icon: LayoutDashboard },
  { name: 'AI Assistant', icon: MessageSquare },
  { name: 'My Documents', icon: Files }
]

function App() {
  const [active, setActive] = useState('Dashboard')
  const [mobileMenu, setMobileMenu] = useState(false)
  const [showLogin, setShowLogin] = useState(true)
  const [user, setUser] = useState(null)
  const [checkingAuth, setCheckingAuth] = useState(true)
  const [loginLoading, setLoginLoading] = useState(false)
  const [profileMenuOpen, setProfileMenuOpen] = useState(false)

  const [documents, setDocuments] = useState([])
  const [conversationCount, setConversationCount] = useState(0)
  const [loadingDashboard, setLoadingDashboard] = useState(false)

  const getAuthHeaders = () => ({
    Authorization: `Bearer ${localStorage.getItem('cognitra_token')}`
  })

  useEffect(() => {
    const verifySession = async () => {
      const token = localStorage.getItem('cognitra_token')

      if (!token) {
        setShowLogin(true)
        setCheckingAuth(false)
        return
      }

      try {
        const response = await axios.get(`${API}/auth/me`, {
          headers: { Authorization: `Bearer ${token}` }
        })

        setUser(response.data.user)
        setShowLogin(false)
      } catch {
        localStorage.removeItem('cognitra_token')
        localStorage.removeItem('cognitra_user')
        setUser(null)
        setShowLogin(true)
      } finally {
        setCheckingAuth(false)
      }
    }

    verifySession()
  }, [])

  const handleLogin = async ({ email, password }) => {
    try {
      setLoginLoading(true)

      const response = await axios.post(`${API}/login`, {
        email,
        password
      })

      localStorage.setItem('cognitra_token', response.data.token)
      localStorage.setItem(
        'cognitra_user',
        JSON.stringify(response.data.user)
      )

      setUser(response.data.user)
      setActive('Dashboard')
      setShowLogin(false)
      setProfileMenuOpen(false)

      alert(`Welcome, ${response.data.user.name}!`)
    } catch (error) {
  console.error('LOGIN ERROR:', error)
  console.error('LOGIN RESPONSE:', error.response?.data)
  console.error('LOGIN STATUS:', error.response?.status)

  alert(
    error.response?.data?.detail ||
    error.message ||
    'Login failed.'
  )
} finally {
      setLoginLoading(false)
    }
  }

  const handleLogout = async () => {
    const token = localStorage.getItem('cognitra_token')

    try {
      if (token) {
        await axios.post(
          `${API}/logout`,
          {},
          { headers: { Authorization: `Bearer ${token}` } }
        )
      }
    } catch (error) {
      console.error('Logout request failed:', error)
    } finally {
      localStorage.removeItem('cognitra_token')
      localStorage.removeItem('cognitra_user')

      setUser(null)
      setDocuments([])
      setConversationCount(0)
      setActive('Dashboard')
      setProfileMenuOpen(false)
      setShowLogin(true)
    }
  }

  useEffect(() => {
    if (!user || showLogin) return

    const loadDashboard = async () => {
      try {
        setLoadingDashboard(true)

        const headers = getAuthHeaders()

        const [documentResponse, conversationResponse] =
          await Promise.all([
            axios.get(`${API}/documents`, { headers }),
            axios.get(`${API}/conversations`, { headers })
          ])

        setDocuments(documentResponse.data.documents || [])
        setConversationCount(
          (conversationResponse.data.conversations || []).length
        )
      } catch (error) {
        console.error('Dashboard loading failed:', error)
      } finally {
        setLoadingDashboard(false)
      }
    }

    loadDashboard()
  }, [user, showLogin, active])

  if (checkingAuth) {
    return (
      <div className="login-page">
        <div className="login-card">
          <Sparkles size={30} />
          <h2>Loading Cognitra AI...</h2>
          <p>Checking your account.</p>
        </div>
      </div>
    )
  }

  if (showLogin) {
    return (
      <Login
        onBack={() => {}}
        onLogin={handleLogin}
        loading={loginLoading}
      />
    )
  }

  return (
    <div className="app-layout">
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

          <div className="profile-container">
            <button
              className="profile"
              type="button"
              onClick={() => setProfileMenuOpen(!profileMenuOpen)}
            >
              <div className="avatar">
                {user?.name?.charAt(0)?.toUpperCase() || 'U'}
              </div>

              <div className="profile-info">
                <strong>{user?.name || 'My Account'}</strong>
                <small>Account options</small>
              </div>

              <MoreHorizontal size={20} />
            </button>

            {profileMenuOpen && (
              <div
                style={{
                  background: '#ffffff',
                  border: '1px solid #e5e1ef',
                  borderRadius: '10px',
                  padding: '10px',
                  marginTop: '6px',
                  boxShadow: '0 4px 14px rgba(0,0,0,0.08)'
                }}
              >
                <p style={{ fontSize: '12px', padding: '5px 8px' }}>
                  {user?.email}
                </p>

                <button
                  type="button"
                  onClick={handleLogout}
                  style={{
                    width: '100%',
                    padding: '10px',
                    border: 'none',
                    borderRadius: '7px',
                    background: '#f5f1ff',
                    color: '#6b50c8',
                    cursor: 'pointer',
                    textAlign: 'left'
                  }}
                >
                  Logout / Switch account
                </button>
              </div>
            )}
          </div>
        </div>
      </aside>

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

          <div className="topbar-actions" style={{ position: 'relative' }}>
  <button
    className="avatar top-avatar"
    type="button"
    onClick={() => setProfileMenuOpen(!profileMenuOpen)}
    aria-label="Open account options"
  >
    {user?.name?.charAt(0)?.toUpperCase() || 'U'}
  </button>

  {profileMenuOpen && (
    <div
      style={{
        position: 'absolute',
        top: '50px',
        right: '0',
        width: '220px',
        padding: '14px',
        background: '#ffffff',
        border: '1px solid #e5e1ef',
        borderRadius: '12px',
        boxShadow: '0 5px 20px rgba(0,0,0,0.12)',
        zIndex: 1000
      }}
    >
      <strong>{user?.name || 'My Account'}</strong>
      <p style={{ fontSize: '12px', margin: '6px 0 12px' }}>
        {user?.email}
      </p>

      <button
        type="button"
        onClick={handleLogout}
        style={{
          width: '100%',
          padding: '10px',
          border: 'none',
          borderRadius: '8px',
          background: '#f2edff',
          color: '#6b50c8',
          cursor: 'pointer'
        }}
      >
        Logout / Switch account
      </button>
    </div>
  )}
</div>
        </header>

        <div className="dashboard">
          {active === 'AI Assistant' ? (
            <Chat key={user?.id} />
          ) : active === 'My Documents' ? (
            <Documents key={user?.id} />
          ) : active === 'Settings' ? (
            <SettingsPage />
          ) : (
            <>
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
                    Everything you save, remember and discover — all in one place.
                  </p>
                </div>

                <button
                  className="primary-button"
                  onClick={() => setActive('My Documents')}
                >
                  <Plus size={19} /> Upload Document
                </button>
              </section>

              <section className="stats-grid">
                <div className="stat-card">
                  <div className="stat-top">
                    <div className="stat-icon purple-bg">
                      <Files size={21} />
                    </div>
                    <span className="stat-label">YOUR LIBRARY</span>
                  </div>

                  <h2>{loadingDashboard ? '...' : documents.length}</h2>
                  <p>Total documents</p>
                  <div className="stat-footer">Your saved documents</div>
                </div>

                <div className="stat-card">
                  <div className="stat-top">
                    <div className="stat-icon blue-bg">
                      <MessageSquare size={21} />
                    </div>
                    <span className="stat-label">AI ACTIVITY</span>
                  </div>

                  <h2>{loadingDashboard ? '...' : conversationCount}</h2>
                  <p>Saved conversations</p>
                  <div className="stat-footer">Your AI chat history</div>
                </div>
              </section>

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
                    Ask questions and explore information across your saved documents.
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
                  documents.slice(0, 4).map((doc) => (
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
                        <p style={{ fontSize: '12px', marginTop: '4px' }}>
                          {doc.upload_date || 'Uploaded document'}
                        </p>
                      </div>
                    </div>
                  ))
                )}
              </section>

              <section className="upload-section">
                <div className="upload-content">
                  <div className="upload-symbol">
                    <Clock size={24} />
                  </div>

                  <div>
                    <h3>Continue building your knowledge library</h3>
                    <p>
                      Manage your PDFs and ask questions about their contents.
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

