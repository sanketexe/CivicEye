# How to Run CivicEye Project

This guide provides step-by-step instructions to set up and run the CivicEye civic complaint platform on your local machine.

## Prerequisites

Before starting, ensure you have the following installed:

### Required Software
1. **Python 3.8+** - [Download from python.org](https://www.python.org/downloads/)
2. **Node.js 16+** - [Download from nodejs.org](https://nodejs.org/)
3. **Git** - [Download from git-scm.com](https://git-scm.com/)

### Optional (for advanced features)
- **Redis** - For caching (optional, will work without it)
- **PostgreSQL** - For production database (SQLite is used by default)

## Quick Start (Automated Setup)

### Option 1: Using PowerShell Scripts (Windows)

1. **Clone the repository:**
```bash
git clone <repository-url>
cd CivicEye
```

2. **Run Backend (Terminal 1):**
```powershell
cd backend
.\setup.ps1
```

3. **Run Frontend (Terminal 2):**
```powershell
cd frontend
.\setup.ps1
```

4. **Access the application:**
- Frontend: http://localhost:5173
- Backend API: http://localhost:8000
- API Documentation: http://localhost:8000/api/v1/docs

## Manual Setup (Step by Step)

### Step 1: Clone the Repository

```bash
git clone <repository-url>
cd CivicEye
```

### Step 2: Backend Setup

1. **Navigate to backend directory:**
```bash
cd backend
```

2. **Create virtual environment:**
```bash
# Windows
python -m venv .venv

# macOS/Linux
python3 -m venv .venv
```

3. **Activate virtual environment:**
```bash
# Windows PowerShell
.\.venv\Scripts\Activate.ps1

# Windows Command Prompt
.venv\Scripts\activate.bat

# macOS/Linux
source .venv/bin/activate
```

4. **Install Python dependencies:**
```bash
pip install --upgrade pip
pip install -r requirements.txt
```

5. **Set up environment variables:**
```bash
# Copy the example environment file
cp .env.example .env

# Edit .env file with your preferred settings (optional for basic setup)
```

6. **Initialize the database:**
```bash
# The database will be created automatically when you first run the server
# SQLite database file will be created as civiceye.db
```

7. **Run the backend server:**
```bash
python -m uvicorn main:app --reload --port 8000
```

The backend will be available at: http://localhost:8000

### Step 3: Frontend Setup

1. **Open a new terminal and navigate to frontend directory:**
```bash
cd frontend
```

2. **Install Node.js dependencies:**
```bash
npm install
```

3. **Start the development server:**
```bash
npm run dev
```

The frontend will be available at: http://localhost:5173

## Verification Steps

### 1. Check Backend is Running
- Visit: http://localhost:8000/health
- Should return: `{"status": "healthy"}`

### 2. Check API Documentation
- Visit: http://localhost:8000/api/v1/docs
- Should show interactive Swagger UI

### 3. Check Frontend is Running
- Visit: http://localhost:5173
- Should show the CivicEye homepage

### 4. Test Full Integration
- Create a new complaint through the frontend
- Check that it appears in the backend API

## Default Ports

- **Backend (FastAPI)**: http://localhost:8000
- **Frontend (React/Vite)**: http://localhost:5173
- **API Documentation**: http://localhost:8000/api/v1/docs

## Environment Configuration

### Basic Configuration (.env file)

The application works with default settings, but you can customize:

```env
# Database (SQLite by default)
DATABASE_URL=sqlite:///./civiceye.db

# JWT Secret (change for production)
JWT_SECRET_KEY=your-secret-key-here

# File Upload Settings
MAX_FILE_SIZE=10485760
UPLOAD_DIR=./uploads

# Optional: Redis for caching
REDIS_URL=redis://localhost:6379/0
```

### Advanced Configuration

For production or advanced features, configure:
- **Database**: PostgreSQL connection
- **Email**: SMTP settings for notifications
- **SMS**: Twilio for SMS notifications
- **AWS**: S3 for file storage
- **Redis**: For caching and performance

## Troubleshooting

### Common Issues

1. **Python not found**
   - Install Python 3.8+ from python.org
   - Ensure Python is in your PATH

2. **Node.js not found**
   - Install Node.js 16+ from nodejs.org
   - Restart your terminal after installation

3. **Permission errors on Windows**
   - Run PowerShell as Administrator
   - Set execution policy: `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser`

4. **Port already in use**
   - Change backend port: `uvicorn main:app --reload --port 8001`
   - Change frontend port: `npm run dev -- --port 5174`

5. **Database errors**
   - Delete `civiceye.db` file and restart backend
   - Check file permissions in the backend directory

6. **Module not found errors**
   - Ensure virtual environment is activated
   - Reinstall requirements: `pip install -r requirements.txt`

### Backend Issues

**Virtual environment activation fails:**
```bash
# Try different activation method
# Windows
.venv\Scripts\activate.bat

# Or install virtualenv
pip install virtualenv
virtualenv .venv
```

**Dependencies installation fails:**
```bash
# Update pip first
python -m pip install --upgrade pip

# Install dependencies one by one if needed
pip install fastapi uvicorn sqlalchemy
```

### Frontend Issues

**npm install fails:**
```bash
# Clear npm cache
npm cache clean --force

# Delete node_modules and try again
rm -rf node_modules package-lock.json
npm install
```

**Development server won't start:**
```bash
# Try different port
npm run dev -- --port 3000

# Check if port 5173 is in use
netstat -an | findstr :5173
```

## Development Workflow

### Making Changes

1. **Backend changes:**
   - Edit Python files in `backend/`
   - Server auto-reloads with `--reload` flag
   - Check logs in terminal

2. **Frontend changes:**
   - Edit React files in `frontend/src/`
   - Vite auto-reloads changes
   - Check browser console for errors

### Running Tests

**Backend tests:**
```bash
cd backend
pytest tests/
```

**Frontend tests:**
```bash
cd frontend
npm test
```

## Production Deployment

For production deployment:

1. **Backend:**
   - Use PostgreSQL database
   - Set up Redis for caching
   - Configure environment variables
   - Use production WSGI server

2. **Frontend:**
   - Build production bundle: `npm run build`
   - Serve with nginx or similar
   - Configure API endpoints

## API Usage

### Key Endpoints

- **Health Check**: `GET /health`
- **API Docs**: `GET /api/v1/docs`
- **User Registration**: `POST /api/v1/auth/register`
- **User Login**: `POST /api/v1/auth/login`
- **Create Complaint**: `POST /api/v1/reports`
- **List Complaints**: `GET /api/v1/reports`
- **Upload Files**: `POST /api/v1/files/upload`

### Authentication

1. Register a user or login
2. Get JWT token from login response
3. Include in headers: `Authorization: Bearer <token>`

## Support

If you encounter issues:

1. Check the troubleshooting section above
2. Verify all prerequisites are installed
3. Check terminal/console for error messages
4. Ensure both backend and frontend are running
5. Try restarting both servers

## Next Steps

Once the application is running:

1. **Explore the API**: Visit http://localhost:8000/api/v1/docs
2. **Create test data**: Register users and create complaints
3. **Test features**: File uploads, location services, notifications
4. **Customize**: Modify the code to fit your needs

The CivicEye platform is now ready for development and testing!