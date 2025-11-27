import { useState, useEffect, useRef, useCallback } from 'react'
import { 
  PaperAirplaneIcon, 
  TrashIcon,
  Cog6ToothIcon,
  DocumentTextIcon,
  UserCircleIcon,
  CpuChipIcon
} from '@heroicons/react/24/outline'

function ChatInterface() {
  const [message, setMessage] = useState('')
  const [messages, setMessages] = useState([])
  const [isLoading, setIsLoading] = useState(false)
  const [sessionId, setSessionId] = useState(null)
  const [context, setContext] = useState({
    location: '',
    disaster_type: '',
    severity: ''
  })
  const [isConnected, setIsConnected] = useState(false)
  const [streamingMessage, setStreamingMessage] = useState('')
  const [showSettings, setShowSettings] = useState(false)
  const [conversationMemory, setConversationMemory] = useState([])
  const [useMemory, setUseMemory] = useState(true)
  const [modelInfo, setModelInfo] = useState({ name: 'Unknown', available: false })
  const ws = useRef(null)
  const messagesEndRef = useRef(null)
  const reconnectTimeoutRef = useRef(null)
  const lastSentMessageRef = useRef('')

  // Initialize WebSocket connection
  useEffect(() => {
    connectWebSocket()
    
    return () => {
      if (ws.current) {
        ws.current.close()
      }
      if (reconnectTimeoutRef.current) {
        clearTimeout(reconnectTimeoutRef.current)
      }
    }
  }, [connectWebSocket])

  // Auto-scroll to bottom
  useEffect(() => {
    scrollToBottom()
  }, [messages, streamingMessage])

  const connectWebSocket = useCallback(() => {
    try {
      const wsUrl = `ws://127.0.0.1:8001/ws/chat`
      ws.current = new WebSocket(wsUrl)

      ws.current.onopen = () => {
        setIsConnected(true)
        console.log('WebSocket connected')
        checkModelStatus()
      }

      ws.current.onmessage = (event) => {
        const data = JSON.parse(event.data)
        
        if (data.type === 'status') {
          setStreamingMessage(data.message)
        } else if (data.type === 'response') {
          const assistantMessage = {
            role: 'assistant',
            content: data.message,
            timestamp: new Date(),
            sources: data.sources || [],
            context: data.context || {},
            model: data.model || modelInfo.name
          }
          setMessages(prev => [...prev, assistantMessage])
          setStreamingMessage('')
          setIsLoading(false)
          
            // Update conversation memory
            if (useMemory) {
              setConversationMemory(prev => [...prev,
                { role: 'user', content: lastSentMessageRef.current, timestamp: new Date() },
                { role: 'assistant', content: data.message, timestamp: new Date() }
              ])
            }
        } else if (data.type === 'error') {
          const errorMessage = {
            role: 'assistant',
            content: data.message,
            timestamp: new Date(),
            error: true
          }
          setMessages(prev => [...prev, errorMessage])
          setStreamingMessage('')
          setIsLoading(false)
        }
      }

      ws.current.onclose = () => {
        setIsConnected(false)
        console.log('WebSocket disconnected')
        // Attempt to reconnect after 3 seconds
        reconnectTimeoutRef.current = setTimeout(connectWebSocket, 3000)
      }

      ws.current.onerror = (error) => {
        console.error('WebSocket error:', error)
        setIsConnected(false)
      }
    } catch (error) {
      console.error('Failed to connect WebSocket:', error)
      setIsConnected(false)
    }
  }, [modelInfo.name, useMemory])

  const checkModelStatus = async () => {
    try {
      const response = await fetch('http://127.0.0.1:8001/api/v1/health')
      const data = await response.json()
      if (data.models && data.models.length > 0) {
        setModelInfo({ 
          name: data.models[0].name, 
          available: data.models[0].available 
        })
      }
    } catch (error) {
      console.error('Failed to check model status:', error)
    }
  }

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }

  const clearMemory = () => {
    setConversationMemory([])
    setMessages([])
    setSessionId(null)
    console.log('Conversation memory cleared')
  }

  const exportConversation = () => {
    const conversation = {
      context: context,
      messages: messages,
      timestamp: new Date().toISOString(),
      sessionId: sessionId
    }
    
    const blob = new Blob([JSON.stringify(conversation, null, 2)], { type: 'application/json' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `neocgpt-conversation-${Date.now()}.json`
    document.body.appendChild(a)
    a.click()
    document.body.removeChild(a)
    URL.revokeObjectURL(url)
  }

  const sendMessage = async (e) => {
    e.preventDefault()
    if (!message.trim() || !isConnected) return

    const userMessage = {
      role: 'user',
      content: message,
      timestamp: new Date(),
      context: context
    }

    setMessages(prev => [...prev, userMessage])
    setIsLoading(true)
    const currentMessage = message
    lastSentMessageRef.current = currentMessage
    setMessage('')

    try {
      // Send message via WebSocket
      const payload = {
        message: currentMessage,
        location: context.location,
        disaster_type: context.disaster_type,
        severity: context.severity,
        session_id: sessionId,
        use_memory: useMemory,
        conversation_history: useMemory ? conversationMemory.slice(-10) : [] // Last 10 messages for context
      }
      
      ws.current.send(JSON.stringify(payload))
      
    } catch (error) {
      console.error('Error sending message:', error)
      // Fallback to HTTP if WebSocket fails
      try {
        const response = await fetch('http://127.0.0.1:8001/api/v1/chat/', {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
          },
          body: JSON.stringify({
            message: currentMessage,
            session_id: sessionId,
            context: context,
            use_memory: useMemory,
            conversation_history: useMemory ? conversationMemory.slice(-10) : []
          })
        })

        const data = await response.json()
        
        const assistantMessage = {
          role: 'assistant',
          content: data.response,
          timestamp: new Date(),
          sources: data.sources || [],
          session_id: data.session_id,
          model: data.model
        }

        setMessages(prev => [...prev, assistantMessage])
        setSessionId(data.session_id)
        
        if (useMemory) {
          setConversationMemory(prev => [...prev, 
            { role: 'user', content: currentMessage, timestamp: new Date() },
            { role: 'assistant', content: data.response, timestamp: new Date() }
          ])
        }
        
      } catch (httpError) {
        console.error('HTTP fallback failed:', httpError)
        const errorMessage = {
          role: 'assistant',
          content: 'Sorry, I encountered an error. Please check your connection and try again.',
          timestamp: new Date(),
          error: true
        }
        setMessages(prev => [...prev, errorMessage])
      } finally {
        setIsLoading(false)
      }
    }
  }

  const formatTime = (date) => {
    return date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
  }

  const getContextBadge = () => {
    if (!context.location && !context.disaster_type && !context.severity) {
      return { text: 'No Context', color: 'bg-gray-100 text-gray-600' }
    }
    
    const parts = []
    if (context.location) parts.push(context.location)
    if (context.disaster_type) parts.push(context.disaster_type)
    if (context.severity) parts.push(context.severity)
    
    return { 
      text: parts.join(' • '), 
      color: 'bg-blue-100 text-blue-600' 
    }
  }

  const contextBadge = getContextBadge()

  return (
    <div className="flex h-screen bg-gray-50">
      {/* Sidebar */}
      <div className="w-80 bg-white border-r border-gray-200 flex flex-col">
        {/* Header */}
        <div className="p-4 border-b border-gray-200">
          <div className="flex items-center justify-between mb-4">
            <h1 className="text-xl font-bold text-gray-900">neocGPT</h1>
            <button
              onClick={() => setShowSettings(!showSettings)}
              className="p-2 text-gray-500 hover:text-gray-700 rounded-lg hover:bg-gray-100"
            >
              <Cog6ToothIcon className="w-5 h-5" />
            </button>
          </div>
          
          {/* Connection Status */}
          <div className="flex items-center space-x-2 mb-3">
            <div className={`w-2 h-2 rounded-full ${
              isConnected ? 'bg-green-500' : 'bg-red-500'
            }`} />
            <span className="text-sm text-gray-600">
              {isConnected ? 'Connected' : 'Disconnected'}
            </span>
          </div>
          
          {/* Model Info */}
          <div className="flex items-center space-x-2 text-sm">
            <CpuChipIcon className="w-4 h-4 text-gray-500" />
            <span className="text-gray-600">{modelInfo.name}</span>
            <div className={`w-2 h-2 rounded-full ${
              modelInfo.available ? 'bg-green-500' : 'bg-yellow-500'
            }`} />
          </div>
        </div>

        {/* Context Panel */}
        <div className="p-4 border-b border-gray-200">
          <h3 className="text-sm font-medium text-gray-900 mb-3">Context</h3>
          <div className={`px-3 py-2 rounded-lg text-sm mb-3 ${contextBadge.color}`}>
            {contextBadge.text}
          </div>
          
          <div className="space-y-3">
            <div>
              <label className="block text-xs font-medium text-gray-700 mb-1">Location</label>
              <input
                type="text"
                value={context.location}
                onChange={(e) => setContext(prev => ({...prev, location: e.target.value}))}
                placeholder="e.g., San Francisco, CA"
                className="w-full px-3 py-2 border border-gray-300 rounded-md text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-700 mb-1">Disaster Type</label>
              <select
                value={context.disaster_type}
                onChange={(e) => setContext(prev => ({...prev, disaster_type: e.target.value}))}
                className="w-full px-3 py-2 border border-gray-300 rounded-md text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
              >
                <option value="">Select disaster type</option>
                <option value="earthquake">Earthquake</option>
                <option value="flood">Flood</option>
                <option value="hurricane">Hurricane</option>
                <option value="wildfire">Wildfire</option>
                <option value="tornado">Tornado</option>
                <option value="pandemic">Pandemic</option>
                <option value="terrorism">Terrorism</option>
                <option value="other">Other</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-700 mb-1">Severity</label>
              <select
                value={context.severity}
                onChange={(e) => setContext(prev => ({...prev, severity: e.target.value}))}
                className="w-full px-3 py-2 border border-gray-300 rounded-md text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
              >
                <option value="">Select severity</option>
                <option value="low">Low</option>
                <option value="moderate">Moderate</option>
                <option value="high">High</option>
                <option value="severe">Severe</option>
                <option value="critical">Critical</option>
              </select>
            </div>
          </div>
        </div>

        {/* Memory Controls */}
        <div className="p-4 border-b border-gray-200">
          <h3 className="text-sm font-medium text-gray-900 mb-3">Memory Settings</h3>
          <div className="space-y-3">
            <label className="flex items-center space-x-2">
              <input
                type="checkbox"
                checked={useMemory}
                onChange={(e) => setUseMemory(e.target.checked)}
                className="rounded border-gray-300 text-blue-600 focus:ring-blue-500"
              />
              <span className="text-sm text-gray-700">Use conversation memory</span>
            </label>
            
            <div className="text-xs text-gray-500">
              {conversationMemory.length} messages in memory
            </div>
            
            <button
              onClick={clearMemory}
              className="w-full px-3 py-2 bg-red-100 text-red-700 rounded-md text-sm hover:bg-red-200 transition-colors flex items-center justify-center space-x-2"
            >
              <TrashIcon className="w-4 h-4" />
              <span>Clear Memory</span>
            </button>
            
            <button
              onClick={exportConversation}
              className="w-full px-3 py-2 bg-gray-100 text-gray-700 rounded-md text-sm hover:bg-gray-200 transition-colors flex items-center justify-center space-x-2"
            >
              <DocumentTextIcon className="w-4 h-4" />
              <span>Export Chat</span>
            </button>
          </div>
        </div>

        {/* Settings Panel */}
        {showSettings && (
          <div className="p-4 border-b border-gray-200">
            <h3 className="text-sm font-medium text-gray-900 mb-3">Settings</h3>
            <div className="space-y-3 text-sm text-gray-600">
              <p>• Context helps provide relevant disaster management information</p>
              <p>• Memory maintains conversation history for better responses</p>
              <p>• Export saves your conversation for future reference</p>
              <p>• Clear memory starts fresh conversation</p>
            </div>
          </div>
        )}
      </div>

      {/* Main Chat Area */}
      <div className="flex-1 flex flex-col">
        {/* Messages */}
        <div className="flex-1 overflow-y-auto p-6 space-y-4">
          {messages.length === 0 && !streamingMessage ? (
            <div className="text-center text-gray-500 py-12">
              <UserCircleIcon className="w-16 h-16 mx-auto text-gray-400 mb-4" />
              <h2 className="text-xl font-medium text-gray-900 mb-2">Welcome to neocGPT</h2>
              <p className="text-gray-600 mb-4">Your AI-powered disaster management assistant</p>
              <div className="max-w-md mx-auto text-sm text-gray-500 space-y-2">
                <p>• Set your context for personalized responses</p>
                <p>• Ask about preparedness, response, or recovery</p>
                <p>• Get real-time disaster management guidance</p>
              </div>
            </div>
          ) : (
            messages.map((msg, index) => (
              <div
                key={index}
                className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}
              >
                <div
                  className={`max-w-2xl px-4 py-3 rounded-lg ${
                    msg.role === 'user'
                      ? 'bg-blue-600 text-white'
                      : msg.error
                      ? 'bg-red-100 text-red-800'
                      : 'bg-white border border-gray-200 text-gray-800'
                  }`}
                >
                  {/* Message Header */}
                  <div className="flex items-center justify-between mb-2">
                    <div className="flex items-center space-x-2">
                      {msg.role === 'user' ? (
                        <UserCircleIcon className="w-4 h-4" />
                      ) : (
                        <CpuChipIcon className="w-4 h-4" />
                      )}
                      <span className="text-xs font-medium opacity-75">
                        {msg.role === 'user' ? 'You' : 'neocGPT'}
                      </span>
                      {msg.model && (
                        <span className="text-xs opacity-60">
                          ({msg.model})
                        </span>
                      )}
                    </div>
                    <span className="text-xs opacity-60">
                      {formatTime(msg.timestamp)}
                    </span>
                  </div>
                  
                  {/* Message Content */}
                  <p className="whitespace-pre-wrap text-sm leading-relaxed">
                    {msg.content}
                  </p>
                  
                  {/* Sources */}
                  {msg.sources && msg.sources.length > 0 && (
                    <div className="mt-3 pt-3 border-t border-gray-200">
                      <div className="flex items-center text-xs text-gray-600 mb-2">
                        <DocumentTextIcon className="w-3 h-3 mr-1" />
                        {msg.sources.length} sources
                      </div>
                      <div className="space-y-1">
                        {msg.sources.slice(0, 3).map((source, idx) => (
                          <div key={idx} className="text-xs text-gray-500 truncate">
                            • {source.filename || source}
                          </div>
                        ))}
                        {msg.sources.length > 3 && (
                          <div className="text-xs text-gray-400">
                            ... and {msg.sources.length - 3} more
                          </div>
                        )}
                      </div>
                    </div>
                  )}
                </div>
              </div>
            ))
          )}
          
          {/* Streaming Message */}
          {streamingMessage && (
            <div className="flex justify-start">
              <div className="bg-white border border-gray-200 text-gray-800 px-4 py-3 rounded-lg max-w-2xl">
                <div className="flex items-center space-x-2 mb-2">
                  <CpuChipIcon className="w-4 h-4" />
                  <span className="text-xs font-medium text-gray-600">neocGPT</span>
                  <div className="flex space-x-1">
                    <div className="w-2 h-2 bg-gray-400 rounded-full animate-pulse"></div>
                    <div className="w-2 h-2 bg-gray-400 rounded-full animate-pulse delay-75"></div>
                    <div className="w-2 h-2 bg-gray-400 rounded-full animate-pulse delay-150"></div>
                  </div>
                </div>
                <p className="text-sm text-gray-600">{streamingMessage}</p>
              </div>
            </div>
          )}
          
          <div ref={messagesEndRef} />
        </div>

        {/* Input Area */}
        <div className="border-t border-gray-200 p-4">
          <form onSubmit={sendMessage} className="flex space-x-4">
            <div className="flex-1">
              <input
                type="text"
                value={message}
                onChange={(e) => setMessage(e.target.value)}
                placeholder="Ask about disaster management..."
                className="w-full px-4 py-3 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 text-sm"
                disabled={isLoading || !isConnected}
              />
              <div className="mt-2 text-xs text-gray-500">
                {isConnected ? 
                  (useMemory ? `Memory: ON (${conversationMemory.length} messages)` : 'Memory: OFF') :
                  'Connecting to server...'
                }
              </div>
            </div>
            <button
              type="submit"
              disabled={isLoading || !message.trim() || !isConnected}
              className="px-6 py-3 bg-blue-600 text-white rounded-lg hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-blue-500 disabled:opacity-50 disabled:cursor-not-allowed flex items-center space-x-2"
            >
              <PaperAirplaneIcon className="w-5 h-5" />
              <span>Send</span>
            </button>
          </form>
        </div>
      </div>
    </div>
  )
}

export default ChatInterface