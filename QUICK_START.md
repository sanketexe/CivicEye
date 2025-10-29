# 🚀 CivicEye - Quick Start Commands

## Essential Commands to Run the Project

### ⚡ Quick Start (2 Commands Only)

Open **2 separate PowerShell terminals** and run these commands:

#### **Terminal 1 - Backend** 🔧
```powershell
cd E:\pro\CivicEye\backend
.\.venv\Scripts\Activate.ps1
python -m uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

#### **Terminal 2 - Frontend** 🎨
```powershell
cd E:\pro\CivicEye\frontend
npm run dev
```

That's it! ✅

---

## 🌐 Access URLs

After running both commands above:

- **Frontend (Main App)**: http://localhost:5173
- **Backend API Docs**: http://localhost:8000/api/v1/docs
- **Health Check**: http://localhost:8000/health

---

## 📋 Step-by-Step Instructions

### **Step 1: Open PowerShell**
- Press `Win + X`
- Select "Windows PowerShell" or "Terminal"

### **Step 2: Start Backend**
Copy and paste these commands **one by one**:
```powershell
cd E:\pro\CivicEye\backend
.\.venv\Scripts\Activate.ps1
python -m uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

You should see:
```
✅ CivicEye API startup completed successfully
INFO: Uvicorn running on http://0.0.0.0:8000
```

### **Step 3: Start Frontend**
Open a **NEW PowerShell window** and run:
```powershell
cd E:\pro\CivicEye\frontend
npm run dev
```

You should see:
```
VITE v5.4.20  ready in 283 ms
➜  Local:   http://localhost:5173/
```

### **Step 4: Open Browser**
Go to: http://localhost:5173

---

## 🛑 How to Stop

Press `Ctrl + C` in each PowerShell window to stop the services.

---

## 🔄 Alternative: One-Line Startup (Advanced)

### **Option 1: Start Both with PowerShell Script**
Create a file `start.ps1` with:
```powershell
# Start backend in new window
Start-Process pwsh -ArgumentList "-NoExit", "-Command", "cd E:\pro\CivicEye\backend; .\.venv\Scripts\Activate.ps1; python -m uvicorn main:app --reload --host 0.0.0.0 --port 8000"

# Wait 2 seconds
Start-Sleep -Seconds 2

# Start frontend in new window
Start-Process pwsh -ArgumentList "-NoExit", "-Command", "cd E:\pro\CivicEye\frontend; npm run dev"

# Open browser
Start-Sleep -Seconds 3
Start-Process "http://localhost:5173"
```

Then run:
```powershell
.\start.ps1
```

---

## 🔧 Troubleshooting Commands

### **Check if Backend is Running**
```powershell
Invoke-WebRequest -Uri "http://localhost:8000/health" -UseBasicParsing
```
Should return: `"status": "healthy"` or `"status": "unhealthy"` (both mean it's running)

### **Check if Frontend is Running**
```powershell
Invoke-WebRequest -Uri "http://localhost:5173" -UseBasicParsing
```
Should return: `StatusCode: 200`

### **Check Ports in Use**
```powershell
# Check backend port
Get-NetTCPConnection -LocalPort 8000 -ErrorAction SilentlyContinue

# Check frontend port
Get-NetTCPConnection -LocalPort 5173 -ErrorAction SilentlyContinue
```

### **Kill Process on Port (if stuck)**
```powershell
# Kill backend on port 8000
Get-Process -Id (Get-NetTCPConnection -LocalPort 8000).OwningProcess | Stop-Process -Force

# Kill frontend on port 5173
Get-Process -Id (Get-NetTCPConnection -LocalPort 5173).OwningProcess | Stop-Process -Force
```

---

## 🐛 Common Issues & Quick Fixes

### **Issue: "Activate.ps1 cannot be loaded"**
**Solution:**
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser -Force
```

### **Issue: "python: command not found"**
**Solution:** Use full path:
```powershell
py -m uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### **Issue: "Port already in use"**
**Solution:** Change port:
```powershell
# Backend - use port 8001
python -m uvicorn main:app --reload --host 0.0.0.0 --port 8001

# Frontend - use port 5174
npm run dev -- --port 5174
```

### **Issue: Frontend shows blank page**
**Solution:**
- Hard refresh: `Ctrl + Shift + R`
- Clear cache: `Ctrl + Shift + Delete`
- Check browser console (F12) for errors

---

## 📦 First Time Setup (If Not Done Yet)

### **Backend Setup** (Only needed once)
```powershell
cd E:\pro\CivicEye\backend

# Create virtual environment (if .venv doesn't exist)
python -m venv .venv

# Activate it
.\.venv\Scripts\Activate.ps1

# Install dependencies
pip install -r requirements.txt

# Copy environment file
Copy-Item .env.example .env
```

### **Frontend Setup** (Only needed once)
```powershell
cd E:\pro\CivicEye\frontend

# Install dependencies (if node_modules doesn't exist)
npm install
```

---

## 🎯 Daily Development Workflow

### **Morning Startup**
```powershell
# Terminal 1
cd E:\pro\CivicEye\backend
.\.venv\Scripts\Activate.ps1
python -m uvicorn main:app --reload --host 0.0.0.0 --port 8000

# Terminal 2 (new window)
cd E:\pro\CivicEye\frontend
npm run dev
```

### **During Development**
- Both servers auto-reload on file changes
- No need to restart manually
- Just save your files and refresh browser

### **End of Day**
- Press `Ctrl + C` in both terminals
- Close PowerShell windows

---

## 🚀 Production Deployment Commands

### **Build Frontend for Production**
```powershell
cd E:\pro\CivicEye\frontend
npm run build
```
Output goes to `frontend/dist/`

### **Run Backend in Production Mode**
```powershell
cd E:\pro\CivicEye\backend
.\.venv\Scripts\Activate.ps1
python -m uvicorn main:app --host 0.0.0.0 --port 8000 --workers 4
```

### **With Docker (if Docker installed)**
```powershell
cd E:\pro\CivicEye
docker-compose up -d
```

---

## 📊 Useful Development Commands

### **Backend Commands**
```powershell
# Run tests
cd E:\pro\CivicEye\backend
.\.venv\Scripts\Activate.ps1
pytest

# Check API endpoints
curl http://localhost:8000/api/v1/docs

# View logs
Get-Content backend\logs\app.log -Tail 50 -Wait
```

### **Frontend Commands**
```powershell
# Run tests
cd E:\pro\CivicEye\frontend
npm test

# Build for production
npm run build

# Preview production build
npm run preview
```

### **Database Commands**
```powershell
# View SQLite database
cd E:\pro\CivicEye\backend

# Reset database (delete and recreate)
Remove-Item civiceye.db
python -m uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

---

## 🔑 Key Keyboard Shortcuts

- **Stop server**: `Ctrl + C`
- **Hard refresh browser**: `Ctrl + Shift + R`
- **Open DevTools**: `F12`
- **Clear console**: `Ctrl + L` (in PowerShell)
- **Close terminal**: `Ctrl + D` or type `exit`

---

## 📝 Complete Command Reference

### **Minimum Commands (Most Common)**
```powershell
# 1. Backend
cd E:\pro\CivicEye\backend
.\.venv\Scripts\Activate.ps1
python -m uvicorn main:app --reload --host 0.0.0.0 --port 8000

# 2. Frontend
cd E:\pro\CivicEye\frontend
npm run dev
```

### **With Setup (If First Time)**
```powershell
# Backend First Time
cd E:\pro\CivicEye\backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
python -m uvicorn main:app --reload --host 0.0.0.0 --port 8000

# Frontend First Time
cd E:\pro\CivicEye\frontend
npm install
npm run dev
```

---

## ✅ Success Indicators

### **Backend Running Successfully:**
```
✅ CivicEye API startup completed successfully
📖 API Documentation available at: /api/v1/docs
INFO: Uvicorn running on http://0.0.0.0:8000
```

### **Frontend Running Successfully:**
```
VITE v5.4.20  ready in 283 ms
➜  Local:   http://localhost:5173/
```

### **Browser Should Show:**
- CivicEye header with Sign In/Sign Up buttons
- Interactive map
- Report submission form
- List of complaints

---

## 💡 Pro Tips

1. **Keep both terminals visible** - Use split screen or dual monitors
2. **Use VS Code integrated terminal** - Built-in terminal in VS Code
3. **Bookmark URLs** - Save http://localhost:5173 and http://localhost:8000/api/v1/docs
4. **Auto-reload works** - No need to restart after code changes
5. **Check console** - Press F12 to see browser console for errors

---

## 🆘 Need Help?

If something doesn't work:
1. Check both terminals for error messages
2. Try restarting both servers (Ctrl+C and re-run)
3. Clear browser cache (Ctrl+Shift+Delete)
4. Check the troubleshooting section above

---

## 📚 Related Documentation

- **RUNNING_INSTRUCTIONS.md** - Detailed running guide
- **HOW_TO_RUN.md** - Complete setup instructions
- **KIRO_AI_CHANGES_SUMMARY.md** - Full feature list
- **PROJECT_STRUCTURE.md** - Code organization
- **DEPLOYMENT.md** - Production deployment

---

**Happy coding! 🎉**

*Last updated: October 21, 2025*
