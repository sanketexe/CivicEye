# CivicEye - Civic Complaint Platform

CivicEye is a comprehensive civic engagement platform that empowers citizens to report infrastructure issues and public service problems. Built with React frontend and FastAPI backend.

## 🚀 Features

- **📋 Complaint Management**: Submit, track, and manage civic complaints with multi-file uploads
- **📍 Location Services**: GPS-based location capture, geocoding, and reverse geocoding
- **🔐 User Authentication**: JWT-based authentication with role-based access control
- **📁 File Management**: Multi-file upload support with validation and secure storage
- **👨‍💼 Admin Dashboard**: Administrative tools for complaint oversight and analytics
- **🔍 Advanced Search**: Comprehensive filtering, sorting, and search capabilities
- **📊 Real-time Updates**: Status tracking and notification system
- **📱 Mobile Responsive**: Optimized for both desktop and mobile devices

## 🛠️ Tech Stack

### Backend
- **FastAPI** - Modern, fast web framework for building APIs
- **SQLAlchemy** - SQL toolkit and ORM
- **Alembic** - Database migration tool
- **JWT** - JSON Web Tokens for authentication
- **Redis** - Caching and session storage
- **SQLite/PostgreSQL** - Database options

### Frontend
- **React 18** - Modern React with hooks
- **Vite** - Fast build tool and dev server
- **React Router** - Client-side routing
- **Leaflet** - Interactive maps
- **Axios** - HTTP client
- **React Hot Toast** - Notifications

## 📋 Prerequisites

- **Python 3.8+** - [Download](https://www.python.org/downloads/)
- **Node.js 16+** - [Download](https://nodejs.org/)
- **Git** - [Download](https://git-scm.com/)

## 🚀 Quick Start

### 1. Clone the Repository
```bash
git clone https://github.com/sanketexe/CivicEye.git
cd CivicEye
```

### 2. Backend Setup
```bash
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1  # Windows
# source .venv/bin/activate    # macOS/Linux
pip install -r requirements.txt
python -m uvicorn main:app --reload
```

### 3. Frontend Setup (New Terminal)
```bash
cd frontend
npm install
npm run dev
```

### 4. Access the Application
- **Frontend**: http://localhost:5173
- **Backend API**: http://localhost:8000
- **API Documentation**: http://localhost:8000/api/v1/docs

## 📖 API Documentation

The API is fully documented using OpenAPI/Swagger:
- **Interactive Docs**: http://localhost:8000/api/v1/docs
- **ReDoc**: http://localhost:8000/api/v1/redoc
- **OpenAPI JSON**: http://localhost:8000/api/v1/openapi.json

## 🔧 Configuration

### Environment Variables

Copy `backend/.env.example` to `backend/.env` and configure:

```env
# Database
DATABASE_URL=sqlite:///./civiceye.db

# JWT
JWT_SECRET_KEY=your-secret-key-here

# File Upload
MAX_FILE_SIZE=10485760
UPLOAD_DIR=./uploads

# Optional: Redis for caching
REDIS_URL=redis://localhost:6379/0
```

## 📁 Project Structure

```
CivicEye/
├── backend/                 # FastAPI backend
│   ├── alembic/            # Database migrations
│   ├── middleware/         # Custom middleware
│   ├── routers/            # API routes
│   ├── services/           # Business logic
│   ├── tests/              # Test suite
│   ├── utils/              # Utilities
│   ├── main.py             # FastAPI app
│   ├── db.py               # Database models
│   └── requirements.txt    # Python dependencies
├── frontend/               # React frontend
│   ├── src/                # Source code
│   ├── public/             # Static assets
│   ├── package.json        # Node dependencies
│   └── vite.config.js      # Build configuration
└── README.md               # This file
```

## 🧪 Testing

### Backend Tests
```bash
cd backend
pytest tests/
```

### Frontend Tests
```bash
cd frontend
npm test
```

## 🚀 Deployment

### Using Docker
```bash
# Backend
cd backend
docker build -t civiceye-backend .
docker run -p 8000:8000 civiceye-backend

# Frontend
cd frontend
docker build -t civiceye-frontend .
docker run -p 80:80 civiceye-frontend
```

### Manual Deployment
1. Build frontend: `npm run build`
2. Configure production database
3. Set environment variables
4. Deploy using your preferred hosting service

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch: `git checkout -b feature-name`
3. Make your changes
4. Add tests for new features
5. Commit your changes: `git commit -m 'Add feature'`
6. Push to the branch: `git push origin feature-name`
7. Submit a pull request

## 📝 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🆘 Support

If you encounter any issues:

1. Check the [troubleshooting guide](HOW_TO_RUN.md)
2. Look at existing [GitHub Issues](https://github.com/sanketexe/CivicEye/issues)
3. Create a new issue with detailed information

## 🙏 Acknowledgments

- Built with modern web technologies
- Inspired by civic engagement and community improvement
- Thanks to all contributors and the open-source community

---

**Made with ❤️ for better civic engagement**