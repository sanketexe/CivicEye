# 🚀 CivicEye - Running Instructions

## ✅ Current Status: RUNNING

Both backend and frontend are now running successfully!

---

## 🌐 Access URLs

### **Frontend Application**
```
http://localhost:5173
```
**Main user interface** - Submit complaints, view map, manage reports

### **Backend API Documentation**
```
http://localhost:8000/api/v1/docs
```
**Interactive Swagger UI** - Test all API endpoints

### **Backend Health Check**
```
http://localhost:8000/health
```
System status and monitoring

---

## 💻 Running Services

### **Backend** (Terminal 1)
- **Port**: 8000
- **Status**: ✅ Running
- **Database**: SQLite (civiceye.db)
- **Caching**: Disabled (no Redis, app works fine without it)

**Command used:**
```powershell
cd E:\pro\CivicEye\backend
.\.venv\Scripts\Activate.ps1
python -m uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### **Frontend** (Terminal 2 - New Window)
- **Port**: 5173
- **Status**: ✅ Running
- **Build Tool**: Vite
- **Hot Reload**: Enabled

**Command used:**
```powershell
cd E:\pro\CivicEye\frontend
npm run dev
```

---

## 🔧 Fixes Applied

### **Issue 1: Import Error Fixed**
**Error:**
```
Uncaught SyntaxError: The requested module '/src/components/Toast.jsx' 
does not provide an export named 'default'
```

**Fix:**
Changed in `NotificationCenter.jsx`:
```jsx
// Before (wrong)
import Toast from './Toast';

// After (correct)
import { useToast } from './Toast';
```

**Reason**: `Toast.jsx` exports named exports (`ToastProvider`, `useToast`), not a default export.

---

## 🎯 What Works Now

### ✅ **Fully Functional Features**
1. **Backend API** - All endpoints responding
2. **Frontend UI** - Loads correctly
3. **Database** - SQLite initialized with sample data
4. **File Uploads** - Local storage configured
5. **Authentication** - JWT token system ready
6. **Geolocation** - Browser GPS capture enabled
7. **Map View** - Leaflet maps with markers
8. **Admin Dashboard** - Full admin interface

### ⚠️ **Limited Features (No Docker)**
- **Redis Caching**: Disabled (app works without it, slightly slower)
- **PostgreSQL**: Using SQLite instead (perfect for development)
- **Email Notifications**: Not configured (optional)

---

## 🛠️ How to Stop/Restart

### **To Stop Services**
1. Go to each PowerShell terminal
2. Press `Ctrl + C`

### **To Restart Services**

**Backend:**
```powershell
cd E:\pro\CivicEye\backend
.\.venv\Scripts\Activate.ps1
python -m uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

**Frontend:**
```powershell
cd E:\pro\CivicEye\frontend
npm run dev
```

---

## 🎨 Testing the Application

### **1. View the Frontend**
Open http://localhost:5173 in your browser

### **2. Submit a Test Report**
1. Click on the map to select a location
2. Fill in the complaint form:
   - **Category**: Select from dropdown
   - **Description**: Enter details
   - **Image**: Upload a photo (optional)
   - **Location**: Auto-captured or manual entry
3. Click "Submit Report"

### **3. View Reports**
- **Map View**: See complaints as markers on the map
- **List View**: Scroll through all reports
- **Filter**: By category, status, date range

### **4. Test Authentication**
1. Click "Register" in the header
2. Create an account (use any email format)
3. Login with your credentials
4. Access protected features

### **5. Access Admin Dashboard**
To create an admin user:
1. Go to http://localhost:8000/api/v1/docs
2. Find `POST /api/v1/auth/register`
3. Click "Try it out"
4. Use this JSON (change email/password):
```json
{
  "email": "admin@civiceye.com",
  "password": "admin123",
  "name": "Admin User",
  "role": "admin"
}
```
5. Login with these credentials
6. Click "👨‍💼 Admin Dashboard" tab

---

## 🐛 Common Issues & Solutions

### **Issue: Port Already in Use**
**Error**: `Address already in use: port 8000`

**Solution**:
```powershell
# Find and kill process on port 8000
Get-Process -Id (Get-NetTCPConnection -LocalPort 8000).OwningProcess | Stop-Process -Force

# Or change the port
python -m uvicorn main:app --reload --port 8001
```

### **Issue: Frontend Shows Blank Page**
**Solution**:
- Hard refresh: `Ctrl + Shift + R`
- Clear cache: `Ctrl + Shift + Delete`
- Check browser console (F12) for errors

### **Issue: Backend Connection Failed**
**Error**: `Failed to fetch` or network errors

**Solution**:
1. Check backend terminal is running
2. Verify http://localhost:8000/health shows response
3. Check CORS settings in backend

### **Issue: Module Import Errors**
**Solution**:
```powershell
# Reinstall frontend dependencies
cd frontend
Remove-Item node_modules -Recurse -Force
npm install

# Reinstall backend dependencies
cd backend
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

---

## 📊 Database Info

### **Current Database**
- **Type**: SQLite
- **File**: `backend/civiceye.db`
- **Tables**: 10+ tables (users, complaints, categories, files, etc.)
- **Sample Data**: 1 test complaint included

### **View Database**
Use any SQLite browser:
- **DB Browser for SQLite**: https://sqlitebrowser.org/
- **DBeaver**: https://dbeaver.io/
- **VS Code Extension**: SQLite Viewer

### **Reset Database**
```powershell
cd backend
Remove-Item civiceye.db
python -m uvicorn main:app --reload --host 0.0.0.0 --port 8000
# Database will be recreated on startup
```

---

## 🔐 Environment Variables

Current configuration in `backend/.env`:
- **DATABASE_URL**: SQLite (default)
- **SECRET_KEY**: Development key (change for production)
- **REDIS_URL**: Not active (Redis not running)
- **AWS_***: Not configured (using local storage)
- **SMTP_***: Not configured (email disabled)

---

## 📈 Next Steps

### **Immediate**
1. ✅ Test all features in the browser
2. ✅ Create an admin account
3. ✅ Submit test complaints
4. ✅ Explore the admin dashboard

### **Optional Enhancements**
1. **Install Docker** - Enable PostgreSQL + Redis
2. **Configure AWS S3** - Cloud storage for images
3. **Set up Email** - SMTP for notifications
4. **Deploy to Cloud** - Use provided deployment scripts

### **For Production**
1. Change `SECRET_KEY` in `.env`
2. Switch to PostgreSQL database
3. Enable Redis caching
4. Configure proper CORS origins
5. Set up SSL/HTTPS
6. Use environment-specific configs

---

## 📚 Documentation

For more details, see:
- **KIRO_AI_CHANGES_SUMMARY.md** - Complete feature list
- **PROJECT_STRUCTURE.md** - Code organization
- **HOW_TO_RUN.md** - Detailed setup guide
- **DEPLOYMENT.md** - Production deployment
- **README_TESTING.md** - Testing documentation

---

## 🎉 Success!

Your CivicEye platform is now **fully operational**!

**Enjoy building your civic engagement platform!** 🚀

---

*Last updated: October 20, 2025*
*Status: Both services running successfully*
