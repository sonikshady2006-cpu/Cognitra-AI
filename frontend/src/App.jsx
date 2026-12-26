
import { useRef, useState } from 'react'

import Chat from './pages/Chat'
import Documents from './pages/Documents'
import SmartSearch from './pages/SmartSearch'
import SettingsPage from './pages/Settings'
import Login from './pages/Login'

import {
  LayoutDashboard,
  MessageSquare,
  Files,
  Search,
  Settings as SettingsIcon,
  Bell,
  Plus,
  Upload,
  FileText,
  FileCheck,
  Clock,
  Sparkles,
  ArrowUpRight,
  MoreHorizontal,
  Command,
  Menu,
  X,
  Database
} from 'lucide-react'

import './App.css'

const documents = [
  { name: 'Machine Learning Notes.pdf', type: 'PDF', size: '2.4 MB', date: 'Today', color: 'purple' },
  { name: 'Software Engineering.pdf', type: 'PDF', size: '1.8 MB', date: 'Yesterday', color: 'blue' },
  { name: 'Database Management.pdf', type: 'PDF', size: '3.1 MB', date: 'Dec 15', color: 'pink' },
  { name: 'Computer Networks.pdf', type: 'PDF', size: '2.7 MB', date: 'Dec 12', color: 'orange' },
]

const navigation = [
  { name: 'Dashboard', icon: LayoutDashboard },
  { name: 'AI Assistant', icon: MessageSquare },
  { name: 'My Documents', icon: Files },
  { name: 'Smart Search', icon: Search },
]

function App() {
  const [active, setActive] = useState('Dashboard')
  const [mobileMenu, setMobileMenu] = useState(false)
  const [selectedFile, setSelectedFile] = useState('')
  const [showLogin, setShowLogin] = useState(false)

  const fileRef = useRef(null)

  const chooseFile = (file) => {
    if (file) setSelectedFile(file.name)
  }

  const openLogin = () => {
    setShowLogin(true)
  }

  const closeLogin = () => {
    setShowLogin(false)
  }

  if (showLogin) {
    return (
      <Login
        onBack={closeLogin}
        onLogin={() => {
          alert('Login interface is ready. Backend authentication is not connected yet.')
        }}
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

          <button
            className="profile"
            type="button"
            onClick={openLogin}
          >
            <div className="avatar">S</div>

            <div className="profile-info">
              <strong>My Account</strong>
              <small>Personal workspace</small>
            </div>

            <MoreHorizontal size={20} />
          </button>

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

          <div className="topbar-actions">

            <div className="search-shortcut">
              <Search size={17} />
              <span>Search anything...</span>
              <kbd>
                <Command size={12} /> K
              </kbd>
            </div>

            <button className="notification" type="button">
              <Bell size={20} />
              <i />
            </button>

            <button
              className="avatar top-avatar"
              type="button"
              onClick={openLogin}
              aria-label="Open login"
            >
              S
            </button>

          </div>

        </header>

        <div className="dashboard">

          {active === 'AI Assistant' ? (

            <Chat />

          ) : active === 'My Documents' ? (

            <Documents />

          ) : active === 'Smart Search' ? (

            <SmartSearch />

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
                  onClick={() => fileRef.current.click()}
                >
                  <Plus size={19} /> Upload Document
                </button>

                <input
                  ref={fileRef}
                  type="file"
                  accept=".pdf,application/pdf"
                  hidden
                  onChange={(e) => chooseFile(e.target.files[0])}
                />

              </section>

              {selectedFile && (
                <div className="upload-notice">
                  <FileCheck size={18} />

                  Selected: {selectedFile}. Backend upload connection is the next step.

                  <button onClick={() => setSelectedFile('')}>
                    Dismiss
                  </button>
                </div>
              )}

              <section className="stats-grid">

                <div className="stat-card">
                  <div className="stat-top">
                    <div className="stat-icon purple-bg">
                      <Files size={21} />
                    </div>
                    <span className="stat-label">YOUR LIBRARY</span>
                  </div>
                  <h2>--</h2>
                  <p>Total documents</p>
                  <div className="stat-footer">Your saved knowledge</div>
                </div>

                <div className="stat-card">
                  <div className="stat-top">
                    <div className="stat-icon blue-bg">
                      <MessageSquare size={21} />
                    </div>
                    <span className="stat-label">AI ACTIVITY</span>
                  </div>
                  <h2>--</h2>
                  <p>Questions asked</p>
                  <div className="stat-footer">Ask your documents anything</div>
                </div>

                <div className="stat-card">
                  <div className="stat-top">
                    <div className="stat-icon pink-bg">
                      <Database size={21} />
                    </div>
                    <span className="stat-label">KNOWLEDGE BASE</span>
                  </div>
                  <h2>--</h2>
                  <p>Storage used</p>
                  <div className="stat-footer">Your personal knowledge</div>
                </div>

                <div className="stat-card">
                  <div className="stat-top">
                    <div className="stat-icon orange-bg">
                      <Clock size={21} />
                    </div>
                    <span className="stat-label">RECENT ACTIVITY</span>
                  </div>
                  <h2>--</h2>
                  <p>Recent interactions</p>
                  <div className="stat-footer">Your latest activity</div>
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
                    Ask questions, explore ideas and find information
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

              <section className="documents-section">

                <div className="section-heading">

                  <div>
                    <h2>Recent documents</h2>
                    <p>Your knowledge, right where you need it.</p>
                  </div>

                  <button
                    className="view-all"
                    onClick={() => setActive('My Documents')}
                  >
                    View library <ArrowUpRight size={16} />
                  </button>

                </div>

                <div className="document-list">

                  {documents.map((doc) => (
                    <div className="document-row" key={doc.name}>

                      <div className={`document-icon ${doc.color}`}>
                        <FileText size={23} />
                      </div>

                      <div className="document-details">
                        <strong>{doc.name}</strong>
                        <span>{doc.type} · {doc.size}</span>
                      </div>

                      <span className="document-date">
                        {doc.date}
                      </span>

                      <button className="more-button">
                        <MoreHorizontal size={20} />
                      </button>

                    </div>
                  ))}

                </div>

                <p className="demo-note">
                  Sample preview documents — your actual library will appear after backend integration.
                </p>

              </section>

              <section className="upload-section">

                <div className="upload-content">

                  <div className="upload-symbol">
                    <Upload size={24} />
                  </div>

                  <div>
                    <h3>Grow your knowledge library</h3>
                    <p>
                      Upload your PDF documents and let Cognitra AI understand them.
                    </p>
                  </div>

                </div>

                <button
                  className="secondary-button"
                  onClick={() => fileRef.current.click()}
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
