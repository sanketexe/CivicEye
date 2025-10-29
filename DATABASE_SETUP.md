# 🗄️ Database Setup Guide for CivicEye

## Current Status ✅

Your project is **already using SQLite database** with the following:
- Database file: `backend/civiceye.db`
- ORM: SQLAlchemy (supports SQLite, PostgreSQL, MySQL)
- Tables: users, complaints, categories, notifications, status_history, etc.

---

## 📊 Database Options

### **Option 1: SQLite (Current - Development)**
✅ Already working!
- **Pros**: No installation, zero configuration, portable
- **Cons**: Not suitable for production, no concurrent writes
- **Best for**: Development, testing, demo

### **Option 2: PostgreSQL (Recommended for Production)**
🏆 Best choice for production deployment
- **Pros**: Robust, scalable, excellent for geo-data, AWS RDS support
- **Cons**: Requires installation and setup
- **Best for**: Production, AWS deployment

### **Option 3: MySQL/MariaDB**
- **Pros**: Popular, good performance
- **Cons**: Less suitable for geographic data
- **Best for**: General production use

---

## 🚀 Option A: Continue with SQLite (No Changes Needed)

Your app is already working with SQLite! To continue:

```powershell
# Backend is already running with SQLite
# Location: E:\pro\CivicEye\backend\civiceye.db
```

**Current tables:**
- `users` - User accounts and authentication
- `complaints` - Complaint/report submissions
- `complaint_categories` - Categories (Roads, Garbage, etc.)
- `complaint_media` - Images/videos attached to complaints
- `complaint_status_history` - Track status changes
- `notifications` - User notifications
- `notification_preferences` - Notification settings

---

## 🐘 Option B: Switch to PostgreSQL (Recommended for Production)

### Step 1: Install PostgreSQL

**Windows:**
```powershell
# Download from https://www.postgresql.org/download/windows/
# Or use Chocolatey:
choco install postgresql

# Or use official installer:
# https://www.enterprisedb.com/downloads/postgres-postgresql-downloads
```

**During installation:**
- Username: `postgres`
- Password: Choose a strong password (remember it!)
- Port: `5432` (default)

### Step 2: Create Database

```powershell
# Open PowerShell as Administrator
# Login to PostgreSQL
psql -U postgres

# In PostgreSQL prompt:
CREATE DATABASE civiceye;
CREATE USER civiceye_user WITH PASSWORD 'your_secure_password';
GRANT ALL PRIVILEGES ON DATABASE civiceye TO civiceye_user;
\q
```

### Step 3: Install Python PostgreSQL Driver

```powershell
cd E:\pro\CivicEye\backend
.\.venv\Scripts\Activate.ps1
pip install psycopg2-binary
```

### Step 4: Update .env File

```bash
# Edit E:\pro\CivicEye\backend\.env
# Change from:
DATABASE_URL=sqlite:///./civiceye.db

# To:
DATABASE_URL=postgresql://civiceye_user:your_secure_password@localhost:5432/civiceye
```

### Step 5: Initialize PostgreSQL Database

```powershell
cd E:\pro\CivicEye\backend
.\.venv\Scripts\Activate.ps1
python

# In Python shell:
from db import Base, engine
Base.metadata.create_all(bind=engine)
exit()
```

### Step 6: Restart Backend

```powershell
cd E:\pro\CivicEye\backend
.\.venv\Scripts\Activate.ps1
uvicorn main:app --reload
```

---

## 🌐 Option C: PostgreSQL on AWS RDS (Production Deployment)

### Step 1: Create RDS Instance (AWS Console)

1. Go to AWS RDS Console
2. Click "Create database"
3. Choose:
   - **Engine**: PostgreSQL (Latest version)
   - **Template**: Free tier or Production
   - **DB instance identifier**: `civiceye-db`
   - **Master username**: `postgres`
   - **Master password**: Your secure password
   - **DB instance class**: `db.t3.micro` (free tier) or larger
   - **Storage**: 20 GB (starts free tier)
   - **Publicly accessible**: Yes (for development) or No (for production with VPC)
   - **VPC security group**: Create new or use existing
   - **Database name**: `civiceye`

4. Wait 5-10 minutes for creation

### Step 2: Configure Security Group

1. Go to EC2 → Security Groups
2. Find the RDS security group
3. Add inbound rule:
   - **Type**: PostgreSQL
   - **Port**: 5432
   - **Source**: Your IP (for testing) or VPC CIDR (for production)

### Step 3: Get Database Endpoint

```
# Example endpoint:
civiceye-db.abcdefg.us-east-1.rds.amazonaws.com:5432
```

### Step 4: Update .env for Production

```bash
# Production .env
DATABASE_URL=postgresql://postgres:your_password@civiceye-db.abcdefg.us-east-1.rds.amazonaws.com:5432/civiceye

# Connection pool settings for production
DB_POOL_SIZE=10
DB_MAX_OVERFLOW=20
DB_POOL_TIMEOUT=30
DB_POOL_RECYCLE=3600
```

### Step 5: Initialize Database

```powershell
# From your local machine or EC2 instance
cd E:\pro\CivicEye\backend
.\.venv\Scripts\Activate.ps1
python

# In Python:
from db import Base, engine
Base.metadata.create_all(bind=engine)
exit()
```

---

## 📦 Database Tables Overview

Your project has these tables (already defined in `db.py`):

### **users**
- `id` (UUID) - Primary key
- `email` - User email (unique)
- `phone` - Phone number
- `name` - Full name
- `role` - citizen/admin/moderator
- `password_hash` - Encrypted password
- `is_active` - Account status
- `created_at`, `updated_at`

### **complaints**
- `id` (UUID) - Primary key
- `user_id` - Foreign key to users
- `category` - Roads, Garbage, etc.
- `title` - Brief description
- `description` - Detailed description
- `status` - submitted/under_review/in_progress/resolved/closed
- `priority` - low/medium/high/urgent
- `latitude`, `longitude` - GPS coordinates
- `address`, `landmark` - Location details
- `created_at`, `updated_at`, `resolved_at`

### **complaint_media**
- `id` (UUID) - Primary key
- `complaint_id` - Foreign key to complaints
- `media_type` - image/video/document
- `file_url` - S3 URL or local path
- `thumbnail_url` - Thumbnail for images
- `file_size`, `mime_type`

### **complaint_categories**
- `id` (UUID) - Primary key
- `name` - Category name (unique)
- `description` - Category description
- `icon`, `color` - UI elements
- `is_active` - Enable/disable
- `sort_order` - Display order

### **complaint_status_history**
- Track all status changes
- Who changed, when, and why

### **notifications**
- User notifications
- Read/unread status
- Notification types

### **notification_preferences**
- Email/SMS/Push preferences per user

---

## 🔄 Data Migration (SQLite → PostgreSQL)

If you want to migrate existing SQLite data to PostgreSQL:

```powershell
cd E:\pro\CivicEye\backend
.\.venv\Scripts\Activate.ps1
pip install pgloader

# Export SQLite to PostgreSQL
pgloader sqlite://civiceye.db postgresql://civiceye_user:password@localhost:5432/civiceye
```

Or use Python script:

```python
# migrate_db.py
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
import db

# Old database (SQLite)
old_engine = create_engine('sqlite:///./civiceye.db')
OldSession = sessionmaker(bind=old_engine)

# New database (PostgreSQL)
new_engine = create_engine('postgresql://civiceye_user:password@localhost:5432/civiceye')
NewSession = sessionmaker(bind=new_engine)

# Create tables in new database
db.Base.metadata.create_all(bind=new_engine)

# Copy data
old_session = OldSession()
new_session = NewSession()

# Copy users
users = old_session.query(db.User).all()
for user in users:
    new_session.merge(user)
new_session.commit()

# Copy complaints
complaints = old_session.query(db.Report).all()
for complaint in complaints:
    new_session.merge(complaint)
new_session.commit()

print("Migration complete!")
```

---

## 🛠️ Database Management Tools

### **For SQLite:**
- **DB Browser for SQLite**: https://sqlitebrowser.org/
- **DBeaver**: https://dbeaver.io/

### **For PostgreSQL:**
- **pgAdmin**: https://www.pgadmin.org/
- **DBeaver**: https://dbeaver.io/
- **TablePlus**: https://tableplus.com/

---

## 🧪 Testing Database Connection

```python
# test_db_connection.py
import os
from sqlalchemy import create_engine, text

DATABASE_URL = os.getenv('DATABASE_URL', 'sqlite:///./civiceye.db')
engine = create_engine(DATABASE_URL)

try:
    with engine.connect() as connection:
        result = connection.execute(text("SELECT 1"))
        print("✅ Database connection successful!")
        print(f"📊 Database URL: {DATABASE_URL}")
except Exception as e:
    print(f"❌ Database connection failed: {e}")
```

Run:
```powershell
cd E:\pro\CivicEye\backend
.\.venv\Scripts\Activate.ps1
python test_db_connection.py
```

---

## 📝 Quick Commands Reference

### **Check Current Database**
```powershell
cd E:\pro\CivicEye\backend
.\.venv\Scripts\Activate.ps1
python -c "import os; print('Database:', os.getenv('DATABASE_URL', 'sqlite:///./civiceye.db'))"
```

### **View Tables**
```python
from db import engine, Base
print([table.name for table in Base.metadata.sorted_tables])
```

### **Count Records**
```python
from db import SessionLocal, User, Report
session = SessionLocal()
print(f"Users: {session.query(User).count()}")
print(f"Complaints: {session.query(Report).count()}")
```

---

## 🎯 Recommendation

**For Development (Current):**
- ✅ Keep SQLite - It's already working!
- No installation needed
- Easy to reset and test

**For Production (AWS Deployment):**
- 🏆 Use PostgreSQL on AWS RDS
- Better performance
- Scalable
- Automated backups
- High availability

**Next Steps:**
1. Continue development with SQLite ✅
2. When ready for production → Set up AWS RDS PostgreSQL
3. Deploy backend to AWS EC2/ECS
4. Update DATABASE_URL environment variable
5. Initialize production database

---

## ❓ Need Help?

Current working setup:
```bash
# Backend: E:\pro\CivicEye\backend
# Database: SQLite (civiceye.db)
# Location: E:\pro\CivicEye\backend\civiceye.db
```

Everything is already configured and working! 🎉
