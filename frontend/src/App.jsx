import { useState, useEffect } from 'react'
import { BrowserRouter as Router, Routes, Route, Link } from 'react-router-dom'
import ModernChatInterface from './components/ModernChatInterface'
import DocumentManager from './pages/DocumentManager'
import Dashboard from './pages/Dashboard'
import HealthStatus from './pages/HealthStatus'
import {
  ChatBubbleLeftRightIcon,
  DocumentTextIcon,
  ChartBarIcon,
  ShieldCheckIcon
} from '@heroicons/react/24/outline'

function App() {
  const [healthStatus, setHealthStatus] = useState('unknown')

  useEffect(() => {
    // Check backend health on component mount
    fetch('http://127.0.0.1:8001/health')
      .then(res => res.json())
      .then(data => setHealthStatus(data.status))
      .catch(() => setHealthStatus('error'))
  }, [])

  return (
    <Router>
      <div className="min-h-screen bg-gradient-to-br from-gray-50 via-blue-50 to-indigo-50">
        {/* Navigation Header */}
        <nav className="bg-white/80 backdrop-blur-md shadow-lg border-b border-gray-200/50 sticky top-0 z-50">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
            <div className="flex justify-between h-16">
              <div className="flex items-center">
                <div className="flex-shrink-0 flex items-center space-x-3">
                  <div className="w-10 h-10 bg-gradient-to-br from-blue-600 to-indigo-600 rounded-lg flex items-center justify-center">
                    <span className="text-white font-bold text-lg">N</span>
                  </div>
                  <div>
                    <h1 className="text-xl font-bold bg-gradient-to-r from-blue-600 to-indigo-600 bg-clip-text text-transparent">
                      neocGPT
                    </h1>
                    <span className="text-xs text-gray-500">
                      Emergency Operations Centre
                    </span>
                  </div>
                </div>
              </div>

              <div className="flex items-center space-x-4">
                {/* Health Status Indicator */}
                <div className="flex items-center bg-white px-3 py-1.5 rounded-full shadow-sm border border-gray-200">
                  <div className={`w-2 h-2 rounded-full mr-2 ${healthStatus === 'healthy' ? 'bg-green-500 animate-pulse' :
                    healthStatus === 'degraded' ? 'bg-yellow-500' :
                      healthStatus === 'error' ? 'bg-red-500' :
                        'bg-gray-400'
                    }`} />
                  <span className="text-xs font-medium text-gray-600">
                    {healthStatus === 'healthy' ? 'Online' : healthStatus}
                  </span>
                </div>
              </div>
            </div>
          </div>
        </nav>

        {/* Navigation Menu */}
        <div className="bg-white/60 backdrop-blur-md border-b border-gray-200/50">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
            <div className="flex space-x-8">
              <Link
                to="/"
                className="flex items-center px-3 py-4 text-sm font-medium text-gray-700 hover:text-blue-600 border-b-2 border-transparent hover:border-blue-500 transition-all"
              >
                <ChartBarIcon className="w-5 h-5 mr-2" />
                Dashboard
              </Link>
              <Link
                to="/chat"
                className="flex items-center px-3 py-4 text-sm font-medium text-gray-700 hover:text-blue-600 border-b-2 border-transparent hover:border-blue-500 transition-all"
              >
                <ChatBubbleLeftRightIcon className="w-5 h-5 mr-2" />
                AI Assistant
              </Link>
              <Link
                to="/documents"
                className="flex items-center px-3 py-4 text-sm font-medium text-gray-700 hover:text-blue-600 border-b-2 border-transparent hover:border-blue-500 transition-all"
              >
                <DocumentTextIcon className="w-5 h-5 mr-2" />
                Knowledge Base
              </Link>
              <Link
                to="/health"
                className="flex items-center px-3 py-4 text-sm font-medium text-gray-700 hover:text-blue-600 border-b-2 border-transparent hover:border-blue-500 transition-all"
              >
                <ShieldCheckIcon className="w-5 h-5 mr-2" />
                System Status
              </Link>
            </div>
          </div>
        </div>

        {/* Main Content */}
        <main className="max-w-7xl mx-auto py-6 px-4 sm:px-6 lg:px-8">
          <Routes>
            <Route path="/" element={<Dashboard />} />
            <Route path="/chat" element={<ModernChatInterface />} />
            <Route path="/documents" element={<DocumentManager />} />
            <Route path="/health" element={<HealthStatus />} />
          </Routes>
        </main>
      </div>
    </Router>
  )
}

export default App