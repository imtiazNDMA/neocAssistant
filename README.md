# neocGPT Disaster Management System

A context-aware AI-powered disaster management system with RAG (Retrieval-Augmented Generation) capabilities for emergency operations centers.

## Quick Start

### Option 1: Use the Main Launcher (Recommended)
Double-click `start_neocGPT.bat` for an interactive menu:
- Option 1: Setup Ollama (Required first time)
- Option 2: Start Backend Server only
- Option 3: Start Frontend Server only  
- Option 4: Start Both Servers (recommended)

### Option 2: Individual Starters
- `setup_ollama.bat` - Sets up Ollama and downloads models
- `start_backend.bat` - Starts FastAPI backend server
- `start_frontend.bat` - Starts React frontend server
- `stop_servers.bat` - Stops all running servers

### Option 3: Manual Start
```bash
# Backend (Terminal 1)
cd backend
uv run uvicorn app.main:app --host 127.0.0.1 --port 8001 --reload

# Frontend (Terminal 2)  
cd frontend
npm run dev
```

## Access Points

Once started, access the system at:
- **Frontend**: http://localhost:3000
- **Backend API**: http://127.0.0.1:8001
- **API Documentation**: http://127.0.0.1:8001/docs
- **Health Check**: http://127.0.0.1:8001/health

## Prerequisites

### Backend Requirements
- **UV** (Python package manager) - Install from https://docs.astral.sh/uv/
- **Python 3.8+** (managed by UV)
- **Ollama** - Install from https://ollama.com/download

### Frontend Requirements  
- **Node.js** (v16 or higher) - Install from https://nodejs.org/
- **npm** (comes with Node.js)

## Features

### 🤖 AI-Powered Chat
- Context-aware disaster management assistance
- Real-time WebSocket streaming responses
- Location, disaster type, and severity context inputs
- Conversation memory and session management

### 📚 Knowledge Base
- Multi-format document support (PDF, DOCX, TXT, MD)
- Intelligent document search and retrieval
- FAISS-based vector storage for fast similarity search
- Automatic document chunking and indexing

### 📊 System Monitoring
- Real-time health status dashboard
- Service availability monitoring
- Performance metrics and activity tracking
- Comprehensive error handling and logging

### 🎨 Modern Interface
- Responsive design with Tailwind CSS
- Emergency-themed color scheme
- Intuitive navigation and user experience
- Real-time status indicators

## Project Structure

```
neocGPT/
├── backend/                 # FastAPI backend
│   ├── app/
│   │   ├── main.py         # Main application entry point
│   │   └── api/            # API endpoints
│   ├── services/           # Core services (RAG, Ollama, Vector Store)
│   ├── agents/             # AI agents
│   └── core/               # Configuration
├── frontend/               # React frontend
│   ├── src/
│   │   ├── pages/          # React components
│   │   └── App.jsx         # Main application
│   └── public/
├── start_neocGPT.bat       # Main launcher
├── start_backend.bat       # Backend starter
├── start_frontend.bat      # Frontend starter
└── stop_servers.bat        # Server stopper
```

## Usage

### First Time Setup
1. **Setup Ollama**: Run `start_neocGPT.bat` and choose option 1
2. **Wait for Model Download**: This may take several minutes
3. **Verify Installation**: Check that Ollama is running

### Daily Use

1. **Start the System**: Run `start_neocGPT.bat` and choose option 3
2. **Open Browser**: Navigate to http://localhost:3000
3. **Upload Documents**: Use the Documents page to add disaster management resources
4. **Start Chatting**: Go to the Chat page and ask disaster-related questions
5. **Monitor Health**: Check the System Health page for status updates

## Configuration

### Backend Configuration
Edit `backend/core/config.py` to modify:
- Ollama server settings
- Vector store parameters
- API endpoints and CORS settings

### Frontend Configuration  
Edit `frontend/src/App.jsx` to modify:
- Backend API URL
- WebSocket connection settings
- UI themes and colors

## Troubleshooting

### Common Issues

**Ollama Connection Error:**
- Run `setup_ollama.bat` to install and configure Ollama
- Make sure Ollama is running: `ollama serve`
- Check if a model is downloaded: `ollama list`
- Download a model: `ollama pull llama3.2:3b`

**Backend won't start:**
- Ensure UV is installed and in PATH
- Check if Ollama is running with the required model
- Verify Python dependencies are installed

**Frontend won't start:**
- Ensure Node.js and npm are installed
- Delete `node_modules` and run `npm install`
- Check if port 3000 is available

**Connection issues:**
- Make sure both servers are running
- Check firewall settings
- Verify correct URLs in configuration

### Getting Help

1. Check the server logs for error messages
2. Verify all prerequisites are installed
3. Ensure ports 8001 and 3000 are available
4. Test individual components using the manual start method

## Development

### Adding New Features
- Backend: Add new endpoints in `backend/app/api/`
- Frontend: Create new components in `frontend/src/pages/`
- Services: Extend core services in `backend/services/`

### Testing
- Backend tests: Use the provided Jupyter notebooks
- Frontend tests: Check browser console for errors
- Integration tests: Use the health endpoints

## License

This project is part of the neocGPT disaster management system initiative.