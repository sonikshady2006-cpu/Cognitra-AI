import { useState } from 'react'
import axios from 'axios'
import {
  Sparkles, Send, User, Bot, FileText,
  Plus, MessageSquare, LoaderCircle
} from 'lucide-react'
import './Chat.css'

function Chat() {
  const [question, setQuestion] = useState('')
  const [messages, setMessages] = useState([])
  const [loading, setLoading] = useState(false)

  const sendMessage = async (text = question) => {
    if (!text.trim() || loading) return

    const userQuestion = text.trim()

    setMessages(prev => [
      ...prev,
      { role: 'user', content: userQuestion }
    ])

    setQuestion('')
    setLoading(true)

    try {
      const response = await axios.post(
        'http://127.0.0.1:8000/ask',
        { question: userQuestion }
      )

      const answer =
        response.data.answer ||
        response.data.response ||
        response.data.message ||
        JSON.stringify(response.data)

      setMessages(prev => [
        ...prev,
        { role: 'assistant', content: answer }
      ])
    } catch (error) {
      const errorMessage =
        error.response?.data?.detail ||
        error.message ||
        'Something went wrong.'

      setMessages(prev => [
        ...prev,
        {
          role: 'assistant',
          content: `Unable to get an answer: ${errorMessage}. Please check that the backend is running and your AI service is configured correctly.`,
          error: true
        }
      ])
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="chat-page">

      <div className="chat-heading">
        <div>
          <span className="chat-eyebrow">
            <Sparkles size={15} /> COGNITRA INTELLIGENCE
          </span>
          <h1>AI Assistant</h1>
          <p>Your documents hold knowledge. Let's explore it.</p>
        </div>

        <button
          className="new-chat-button"
          onClick={() => setMessages([])}
        >
          <Plus size={17} /> New Chat
        </button>
      </div>

      <div className="chat-window">

        {messages.length === 0 ? (
          <div className="chat-welcome">
            <div className="chat-logo">
              <Sparkles size={32} />
            </div>

            <h2>What would you like to know?</h2>
            <p>
              Ask questions about your uploaded documents.
              Cognitra AI will help you find answers.
            </p>

            <div className="suggestion-grid">
              {[
                'Summarize my uploaded documents',
                'Explain the important concepts',
                'Find key points in my notes',
                'What can you tell me from my documents?'
              ].map(item => (
                <button
                  key={item}
                  onClick={() => sendMessage(item)}
                >
                  <MessageSquare size={17} />
                  {item}
                </button>
              ))}
            </div>
          </div>
        ) : (
          <div className="messages-list">
            {messages.map((message, index) => (
              <div
                key={index}
                className={`message ${message.role}`}
              >
                <div className="message-avatar">
                  {message.role === 'user'
                    ? <User size={18} />
                    : <Sparkles size={18} />
                  }
                </div>

                <div className="message-content">
                  <strong>
                    {message.role === 'user'
                      ? 'You'
                      : 'Cognitra AI'}
                  </strong>

                  <p className={message.error ? 'error-text' : ''}>
                    {message.content}
                  </p>
                </div>
              </div>
            ))}

            {loading && (
              <div className="message assistant">
                <div className="message-avatar">
                  <Sparkles size={18} />
                </div>
                <div className="message-content">
                  <strong>Cognitra AI</strong>
                  <p className="typing">
                    <LoaderCircle size={16} />
                    Thinking and searching your knowledge...
                  </p>
                </div>
              </div>
            )}
          </div>
        )}

      </div>

      <div className="chat-input-area">
        <div className="chat-input-box">
          <textarea
            value={question}
            onChange={e => setQuestion(e.target.value)}
            onKeyDown={e => {
              if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault()
                sendMessage()
              }
            }}
            placeholder="Ask anything about your documents..."
            rows="2"
          />

          <div className="input-bottom">
            <span><FileText size={14} /> Document-based AI</span>

            <button
              onClick={() => sendMessage()}
              disabled={!question.trim() || loading}
              className="send-button"
            >
              <Send size={17} />
              Send
            </button>
          </div>
        </div>

        <p className="chat-disclaimer">
          Cognitra AI generates answers using your connected knowledge base.
        </p>
      </div>

    </div>
  )
}

export default Chat