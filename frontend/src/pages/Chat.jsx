import { useEffect, useState } from 'react'
import axios from 'axios'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import {
  Sparkles, Send, User, FileText,
  Plus, MessageSquare, LoaderCircle,
  Trash2, History, PanelLeftClose, PanelLeft
} from 'lucide-react'
import './Chat.css'

const API = 'http://127.0.0.1:8001'

function Chat() {
  const [question, setQuestion] = useState('')
  const [messages, setMessages] = useState([])
  const [conversations, setConversations] = useState([])
  const [conversationId, setConversationId] = useState(null)
  const [loading, setLoading] = useState(false)
  const [historyOpen, setHistoryOpen] = useState(true)

  // Load saved conversations
  const loadConversations = async () => {
    try {
      const response = await axios.get(`${API}/conversations`)
      setConversations(response.data.conversations || [])
    } catch (error) {
      console.error('Unable to load chat history:', error)
    }
  }

  useEffect(() => {
    loadConversations()
  }, [])

  // Start a new chat
  const startNewChat = () => {
    setConversationId(null)
    setMessages([])
    setQuestion('')
  }

  // Open an existing conversation
  const openConversation = async (id) => {
    if (loading) return

    try {
      const response = await axios.get(
        `${API}/conversations/${id}`
      )

      setConversationId(id)
      setMessages(response.data.messages || [])
      setQuestion('')
    } catch (error) {
      console.error('Unable to open conversation:', error)
      alert('Unable to open this conversation.')
    }
  }

  // Delete conversation
  const deleteConversation = async (id) => {
    if (loading) return

    const confirmed = window.confirm(
      'Are you sure you want to delete this conversation permanently?'
    )

    if (!confirmed) return

    try {
      await axios.delete(`${API}/conversations/${id}`)

      setConversations(prev =>
        prev.filter(item => item.id !== id)
      )

      if (conversationId === id) {
        startNewChat()
      }
    } catch (error) {
      console.error('Unable to delete conversation:', error)
      alert('Unable to delete this conversation.')
    }
  }

  // Send question to Gemini AI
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
        `${API}/ask`,
        {
          question: userQuestion,
          conversation_id: conversationId
        }
      )

      const answer =
        response.data.answer ||
        response.data.response ||
        response.data.message ||
        'No answer was returned.'

      setConversationId(response.data.conversation_id)

      setMessages(prev => [
        ...prev,
        { role: 'assistant', content: answer }
      ])

      await loadConversations()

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

      await loadConversations()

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
          <p>Your conversations are saved automatically.</p>
        </div>

        <button
          className="new-chat-button"
          onClick={startNewChat}
          disabled={loading}
        >
          <Plus size={17} /> New Chat
        </button>
      </div>

      <div className="chat-layout">

        {historyOpen && (
          <aside className="chat-history">

            <div className="history-heading">
              <h3>
                <History size={16} /> Chat History
              </h3>

              <button
                className="history-refresh"
                onClick={loadConversations}
                title="Refresh history"
              >
                ↻
              </button>
            </div>

            <div className="history-list">

              {conversations.length === 0 ? (

                <p className="history-empty">
                  Your saved conversations will appear here.
                </p>

              ) : (

                conversations.map(item => (
                  <div
                    key={item.id}
                    className={`history-item ${
                      conversationId === item.id ? 'active' : ''
                    }`}
                  >
                    <button
                      className="history-open"
                      onClick={() => openConversation(item.id)}
                      disabled={loading}
                      title={item.title}
                    >
                      <MessageSquare size={15} />
                      <span>{item.title}</span>
                    </button>

                    <button
                      className="history-delete"
                      onClick={() => deleteConversation(item.id)}
                      disabled={loading}
                      title="Delete conversation"
                    >
                      <Trash2 size={15} />
                    </button>
                  </div>
                ))

              )}

            </div>
          </aside>
        )}

        <section className="chat-main">

          <button
            className="history-toggle"
            onClick={() => setHistoryOpen(prev => !prev)}
            title={historyOpen ? 'Hide history' : 'Show history'}
          >
            {historyOpen
              ? <PanelLeftClose size={17} />
              : <PanelLeft size={17} />
            }
          </button>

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
                    key={message.id || index}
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
                          : 'Cognitra AI'
                        }
                      </strong>

                      <div
                        className={`message-markdown ${
                          message.error ? 'error-text' : ''
                        }`}
                      >
                        <ReactMarkdown remarkPlugins={[remarkGfm]}>
                          {message.content || ''}
                        </ReactMarkdown>
                      </div>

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

                <span>
                  <FileText size={14} /> Document-based AI
                </span>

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
              Your conversations are saved automatically.
            </p>

          </div>

        </section>
      </div>
    </div>
  )
}

export default Chat
