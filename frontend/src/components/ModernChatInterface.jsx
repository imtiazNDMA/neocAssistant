import { useState, useRef, useEffect } from 'react'
import { 
  PaperAirplaneIcon, 
  SparklesIcon,
  LightBulbIcon,
  WrenchScrewdriverIcon,
  CheckCircleIcon,
  ExclamationCircleIcon
} from '@heroicons/react/24/outline'

export default function ModernChatInterface() {
  const [messages, setMessages] = useState([])
  const [input, setInput] = useState('')
  const [isLoading, setIsLoading] = useState(false)
  const [sessionId, setSessionId] = useState(null)
  const messagesEndRef = useRef(null)

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }

  useEffect(() => {
    scrollToBottom()
  }, [messages])

  const handleSubmit = async (e) => {
    e.preventDefault()
    if (!input.trim() || isLoading) return

    const userMessage = {
      role: 'user',
      content: input,
      timestamp: new Date().toISOString()
    }

    setMessages(prev => [...prev, userMessage])
    setInput('')
    setIsLoading(true)

    try {
      const response = await fetch('http://127.0.0.1:8001/test-agent', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          message: input,
          session_id: sessionId,
          location: 'Islamabad',
          disaster_type: '',
          severity: ''
        })
      })

      const data = await response.json()

      if (data.success) {
        // Store session ID for conversation continuity
        if (data.session_id && !sessionId) {
          setSessionId(data.session_id)
        }

        const assistantMessage = {
          role: 'assistant',
          content: data.response,
          timestamp: new Date().toISOString(),
          reasoning_steps: data.reasoning_steps || [],
          tools_used: data.tools_used || [],
          confidence: data.confidence || 0.7
        }

        setMessages(prev => [...prev, assistantMessage])
      } else {
        const errorMessage = {
          role: 'assistant',
          content: `Error: ${data.error}`,
          timestamp: new Date().toISOString(),
          isError: true
        }
        setMessages(prev => [...prev, errorMessage])
      }
    } catch (error) {
      console.error('Error:', error)
      const errorMessage = {
        role: 'assistant',
        content: 'Failed to connect to the server. Please ensure the backend is running.',
        timestamp: new Date().toISOString(),
        isError: true
      }
      setMessages(prev => [...prev, errorMessage])
    } finally {
      setIsLoading(false)
    }
  }

  const renderReasoningSteps = (steps) => {
    if (!steps || steps.length === 0) return null

    return (
      <div className="mt-3 space-y-2">
        <div className="flex items-center text-xs font-medium text-gray-500 mb-2">
          <LightBulbIcon className="w-4 h-4 mr-1" />
          Reasoning Process
        </div>
        {steps.map((step, idx) => (
          <div key={idx} className="bg-gray-50 rounded-lg p-3 text-sm border border-gray-200">
            <div className="flex items-start space-x-2">
              <span className="flex-shrink-0 w-6 h-6 bg-blue-100 text-blue-600 rounded-full flex items-center justify-center text-xs font-medium">
                {step.step_number}
              </span>
              <div className="flex-1 space-y-1">
                <p className="text-gray-700">{step.thought}</p>
                {step.action && step.action !== 'respond' && (
                  <div className="flex items-center text-xs text-blue-600 bg-blue-50 px-2 py-1 rounded">
                    <WrenchScrewdriverIcon className="w-3 h-3 mr-1" />
                    Tool: <span className="font-medium ml-1">{step.action}</span>
                  </div>
                )}
                {step.observation && step.action !== 'respond' && (
                  <p className="text-xs text-gray-500 mt-1">
                    Result: {step.observation.substring(0, 100)}...
                  </p>
                )}
              </div>
            </div>
          </div>
        ))}
      </div>
    )
  }

  const renderToolsBadge = (tools) => {
    if (!tools || tools.length === 0) return null

    return (
      <div className="flex flex-wrap gap-1 mt-2">
        {tools.map((tool, idx) => (
          <span
            key={idx}
            className="inline-flex items-center px-2 py-1 rounded-full text-xs font-medium bg-emerald-100 text-emerald-700"
          >
            <CheckCircleIcon className="w-3 h-3 mr-1" />
            {tool}
          </span>
        ))}
      </div>
    )
  }

  return (
    <div className="flex flex-col h-[calc(100vh-200px)] bg-white rounded-xl shadow-sm border border-gray-200">
      {/* Chat Header */}
      <div className="flex items-center justify-between px-6 py-4 border-b border-gray-200 bg-gradient-to-r from-blue-50 to-indigo-50">
        <div className="flex items-center space-x-3">
          <div className="w-10 h-10 bg-gradient-to-br from-blue-500 to-indigo-600 rounded-full flex items-center justify-center">
            <SparklesIcon className="w-6 h-6 text-white" />
          </div>
          <div>
            <h2 className="text-lg font-semibold text-gray-900">Disaster Management Assistant</h2>
            <p className="text-sm text-gray-500">AI-powered emergency response guidance</p>
          </div>
        </div>
        {sessionId && (
          <div className="text-xs text-gray-400">
            Session: {sessionId.substring(0, 8)}...
          </div>
        )}
      </div>

      {/* Messages Container */}
      <div className="flex-1 overflow-y-auto px-6 py-4 space-y-6">
        {messages.length === 0 && (
          <div className="flex flex-col items-center justify-center h-full text-center">
            <div className="w-16 h-16 bg-gradient-to-br from-blue-100 to-indigo-100 rounded-full flex items-center justify-center mb-4">
              <SparklesIcon className="w-8 h-8 text-blue-600" />
            </div>
            <h3 className="text-xl font-semibold text-gray-900 mb-2">
              How can I assist you today?
            </h3>
            <p className="text-gray-500 max-w-md">
              Ask me about disaster management, emergency procedures, risk assessments, or real-time weather and seismic data.
            </p>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3 mt-8 max-w-2xl">
              {[
                'What should we do if there\'s a flood warning in Karachi?',
                'Check current weather conditions for Islamabad',
                'Recent earthquake activity in Pakistan',
                'Emergency evacuation procedures for cyclones'
              ].map((suggestion, idx) => (
                <button
                  key={idx}
                  onClick={() => setInput(suggestion)}
                  className="px-4 py-3 text-left text-sm bg-gray-50 hover:bg-gray-100 rounded-lg border border-gray-200 transition-colors"
                >
                  {suggestion}
                </button>
              ))}
            </div>
          </div>
        )}

        {messages.map((message, idx) => (
          <div
            key={idx}
            className={`flex ${message.role === 'user' ? 'justify-end' : 'justify-start'}`}
          >
            <div className={`max-w-3xl ${message.role === 'user' ? 'ml-12' : 'mr-12'}`}>
              {/* Message Bubble */}
              <div
                className={`rounded-2xl px-5 py-3 ${
                  message.role === 'user'
                    ? 'bg-gradient-to-r from-blue-600 to-indigo-600 text-white'
                    : message.isError
                    ? 'bg-red-50 text-red-900 border border-red-200'
                    : 'bg-gray-50 text-gray-900 border border-gray-200'
                }`}
              >
                <p className="text-sm leading-relaxed whitespace-pre-wrap">{message.content}</p>
              </div>

              {/* Assistant Metadata */}
              {message.role === 'assistant' && !message.isError && (
                <div className="mt-2 space-y-2">
                  {/* Confidence Score */}
                  {message.confidence && (
                    <div className="flex items-center text-xs text-gray-500">
                      <div className="flex items-center space-x-1">
                        <div className="w-24 h-1.5 bg-gray-200 rounded-full overflow-hidden">
                          <div
                            className={`h-full rounded-full ${
                              message.confidence >= 0.8
                                ? 'bg-green-500'
                                : message.confidence >= 0.6
                                ? 'bg-yellow-500'
                                : 'bg-orange-500'
                            }`}
                            style={{ width: `${message.confidence * 100}%` }}
                          />
                        </div>
                        <span>Confidence: {Math.round(message.confidence * 100)}%</span>
                      </div>
                    </div>
                  )}

                  {/* Tools Used */}
                  {renderToolsBadge(message.tools_used)}

                  {/* Reasoning Steps */}
                  {renderReasoningSteps(message.reasoning_steps)}
                </div>
              )}

              {/* Timestamp */}
              <div className={`text-xs text-gray-400 mt-1 ${message.role === 'user' ? 'text-right' : 'text-left'}`}>
                {new Date(message.timestamp).toLocaleTimeString()}
              </div>
            </div>
          </div>
        ))}

        {/* Loading Indicator */}
        {isLoading && (
          <div className="flex justify-start">
            <div className="max-w-3xl mr-12">
              <div className="bg-gray-50 rounded-2xl px-5 py-3 border border-gray-200">
                <div className="flex items-center space-x-2">
                  <div className="flex space-x-1">
                    <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '0ms' }}></div>
                    <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '150ms' }}></div>
                    <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '300ms' }}></div>
                  </div>
                  <span className="text-sm text-gray-500">Thinking...</span>
                </div>
              </div>
            </div>
          </div>
        )}

        <div ref={messagesEndRef} />
      </div>

      {/* Input Area */}
      <div className="border-t border-gray-200 px-6 py-4 bg-gray-50">
        <form onSubmit={handleSubmit} className="flex items-end space-x-3">
          <div className="flex-1">
            <textarea
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === 'Enter' && !e.shiftKey) {
                  e.preventDefault()
                  handleSubmit(e)
                }
              }}
              placeholder="Ask about disaster management, weather, earthquakes..."
              className="w-full px-4 py-3 rounded-xl border border-gray-300 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent resize-none bg-white"
              rows="1"
              style={{ minHeight: '48px', maxHeight: '120px' }}
            />
          </div>
          <button
            type="submit"
            disabled={!input.trim() || isLoading}
            className="flex-shrink-0 w-12 h-12 bg-gradient-to-r from-blue-600 to-indigo-600 text-white rounded-xl hover:from-blue-700 hover:to-indigo-700 disabled:opacity-50 disabled:cursor-not-allowed transition-all flex items-center justify-center shadow-lg hover:shadow-xl"
          >
            <PaperAirplaneIcon className="w-5 h-5" />
          </button>
        </form>
        <p className="text-xs text-gray-400 mt-2 text-center">
          Press Enter to send • Shift+Enter for new line
        </p>
      </div>
    </div>
  )
}
