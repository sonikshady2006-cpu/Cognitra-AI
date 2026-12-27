
import { useState } from 'react'
import { Sparkles, Mail, Lock, Eye, EyeOff } from 'lucide-react'
import './Login.css'

function Login({ onLogin, onBack }) {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [showPassword, setShowPassword] = useState(false)

  const handleSubmit = (e) => {
    e.preventDefault()

    if (!email.trim() || !password.trim()) {
      alert('Please enter your email and password.')
      return
    }

    if (onLogin) {
      onLogin({ email, password })
    }
  }

  return (
    <div className="login-page">
      <div className="login-card">
        <div className="login-logo">
          <Sparkles size={30} />
        </div>

        <h1>Welcome back</h1>
        <p>Sign in to your Cognitra AI workspace.</p>

        <form onSubmit={handleSubmit}>
          <label>Email address</label>
          <div className="login-input">
            <Mail size={18} />
            <input
              type="email"
              placeholder="Enter your email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
            />
          </div>

          <label>Password</label>
          <div className="login-input">
            <Lock size={18} />
            <input
              type={showPassword ? 'text' : 'password'}
              placeholder="Enter your password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
            />
            <button
              type="button"
              className="password-toggle"
              onClick={() => setShowPassword(!showPassword)}
            >
              {showPassword ? <EyeOff size={18} /> : <Eye size={18} />}
            </button>
          </div>

          <button type="submit" className="login-submit">
            Sign In
          </button>
        </form>

        <button type="button" className="login-back" onClick={onBack}>
          Back to workspace
        </button>
      </div>
    </div>
  )
}

export default Login
