import { useState } from 'react'
import {
  UserRound, Palette, Bell, Database,
  ShieldCheck, Save
} from 'lucide-react'
import './Settings.css'

function Settings() {
  const [name, setName] = useState('My Account')
  const [email, setEmail] = useState('')
  const [theme, setTheme] = useState('Light')
  const [notifications, setNotifications] = useState(true)
  const [message, setMessage] = useState('')

  const saveSettings = () => {
    localStorage.setItem('cognitra-name', name)
    localStorage.setItem('cognitra-email', email)
    localStorage.setItem('cognitra-theme', theme)
    localStorage.setItem('cognitra-notifications', notifications)
    setMessage('Settings saved successfully!')
  }

  return (
    <div className="settings-page">
      <div className="settings-heading">
        <h1>Settings</h1>
        <p>Manage your Cognitra AI workspace preferences.</p>
      </div>

      <section className="settings-card">
        <div className="settings-title">
          <UserRound />
          <div>
            <h2>Account Settings</h2>
            <p>Manage your profile information.</p>
          </div>
        </div>

        <label>Account Name</label>
        <input value={name} onChange={e => setName(e.target.value)} />

        <label>Email Address</label>
        <input type="email" value={email}
          onChange={e => setEmail(e.target.value)}
          placeholder="Enter your email" />
      </section>

      <section className="settings-card">
        <div className="settings-title">
          <Palette />
          <div>
            <h2>Appearance</h2>
            <p>Choose your interface theme.</p>
          </div>
        </div>

        <select value={theme} onChange={e => setTheme(e.target.value)}>
          <option>Light</option>
          <option>Lavender</option>
        </select>
      </section>

      <section className="settings-card">
        <div className="settings-title">
          <Bell />
          <div>
            <h2>Notifications</h2>
            <p>Manage notification preferences.</p>
          </div>
        </div>

        <label className="settings-toggle">
          <input type="checkbox" checked={notifications}
            onChange={e => setNotifications(e.target.checked)} />
          Enable notifications
        </label>
      </section>

      <section className="settings-card">
        <div className="settings-title">
          <Database />
          <div>
            <h2>Workspace</h2>
            <p>Your personal AI knowledge space.</p>
          </div>
        </div>
        <p className="workspace-status">Cognitra AI workspace is active.</p>
      </section>

      <section className="settings-card">
        <div className="settings-title">
          <ShieldCheck />
          <div>
            <h2>Privacy & Security</h2>
            <p>Your documents are managed by your local backend.</p>
          </div>
        </div>
      </section>

      <button className="save-settings" onClick={saveSettings}>
        <Save size={18} /> Save Settings
      </button>

      {message && <p className="settings-success">{message}</p>}
    </div>
  )
}

export default Settings