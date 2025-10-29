from sqlalchemy import create_engine, Column, Integer, String, Float, Text, DateTime, Boolean, ForeignKey, Index
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from sqlalchemy.sql import func
from sqlalchemy.pool import QueuePool, StaticPool
import os
import uuid

DATABASE_URL = os.getenv('DATABASE_URL', 'sqlite:///./civiceye.db')

# Enhanced engine configuration with connection pooling
def create_database_engine():
    """Create database engine with optimized connection pooling."""
    if DATABASE_URL.startswith('sqlite'):
        # SQLite configuration for development
        return create_engine(
            DATABASE_URL,
            connect_args={
                "check_same_thread": False,
                "timeout": 20,  # 20 second timeout for SQLite
            },
            poolclass=StaticPool,
            echo=os.getenv('DB_ECHO', 'false').lower() == 'true'
        )
    else:
        # PostgreSQL/MySQL configuration for production
        return create_engine(
            DATABASE_URL,
            poolclass=QueuePool,
            pool_size=int(os.getenv('DB_POOL_SIZE', '10')),  # Number of connections to maintain
            max_overflow=int(os.getenv('DB_MAX_OVERFLOW', '20')),  # Additional connections allowed
            pool_timeout=int(os.getenv('DB_POOL_TIMEOUT', '30')),  # Timeout to get connection
            pool_recycle=int(os.getenv('DB_POOL_RECYCLE', '3600')),  # Recycle connections every hour
            pool_pre_ping=True,  # Validate connections before use
            echo=os.getenv('DB_ECHO', 'false').lower() == 'true'
        )

engine = create_database_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class User(Base):
    __tablename__ = 'users'
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()), index=True)
    email = Column(String(255), unique=True, index=True, nullable=True)
    phone = Column(String(20), nullable=True)
    name = Column(String(255), nullable=True)
    role = Column(String(50), default='citizen', nullable=False)
    password_hash = Column(String(255), nullable=True)  # For authenticated users
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    complaints = relationship("Report", back_populates="user")
    status_changes = relationship("ComplaintStatusHistory", back_populates="changed_by_user")
    notifications = relationship("Notification", back_populates="user", cascade="all, delete-orphan")
    notification_preferences = relationship("NotificationPreference", back_populates="user", cascade="all, delete-orphan", uselist=False)


class ComplaintCategory(Base):
    __tablename__ = 'complaint_categories'
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()), index=True)
    name = Column(String(100), unique=True, nullable=False)
    description = Column(Text, nullable=True)
    icon = Column(String(50), nullable=True)
    color = Column(String(7), nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    sort_order = Column(Integer, default=0)
    
    # Relationships
    complaints = relationship("Report", back_populates="category_obj")


class Report(Base):
    __tablename__ = 'complaints'
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()), index=True)
    user_id = Column(String, ForeignKey('users.id'), nullable=True, index=True)
    category = Column(String(100), ForeignKey('complaint_categories.name'), nullable=False, index=True)
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    status = Column(String(50), default='submitted', nullable=False, index=True)
    priority = Column(String(20), default='medium', nullable=False)
    
    # Location data
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    address = Column(Text, nullable=True)
    landmark = Column(String(255), nullable=True)
    
    # Legacy field for backward compatibility
    image_url = Column(String, nullable=True)
    
    # Metadata
    created_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    resolved_at = Column(DateTime(timezone=True), nullable=True)
    
    # Relationships
    user = relationship("User", back_populates="complaints")
    category_obj = relationship("ComplaintCategory", back_populates="complaints")
    files = relationship("ComplaintFile", back_populates="complaint", cascade="all, delete-orphan")
    status_history = relationship("ComplaintStatusHistory", back_populates="complaint", cascade="all, delete-orphan")
    notifications = relationship("Notification", back_populates="complaint", cascade="all, delete-orphan")
    
    # Indexes for performance
    __table_args__ = (
        Index('idx_location', 'latitude', 'longitude'),
        Index('idx_status_created', 'status', 'created_at'),
        Index('idx_category_status', 'category', 'status'),
    )


class ComplaintFile(Base):
    __tablename__ = 'complaint_files'
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()), index=True)
    complaint_id = Column(String, ForeignKey('complaints.id', ondelete='CASCADE'), nullable=False, index=True)
    filename = Column(String(255), nullable=False)
    original_filename = Column(String(255), nullable=True)
    file_type = Column(String(50), nullable=True)
    file_size = Column(Integer, nullable=True)
    storage_url = Column(Text, nullable=False)
    thumbnail_url = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    complaint = relationship("Report", back_populates="files")


class ComplaintStatusHistory(Base):
    __tablename__ = 'complaint_status_history'
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()), index=True)
    complaint_id = Column(String, ForeignKey('complaints.id', ondelete='CASCADE'), nullable=False, index=True)
    old_status = Column(String(50), nullable=True)
    new_status = Column(String(50), nullable=False)
    changed_by = Column(String, ForeignKey('users.id'), nullable=True)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    
    # Relationships
    complaint = relationship("Report", back_populates="status_history")
    changed_by_user = relationship("User", back_populates="status_changes")


class NotificationPreference(Base):
    __tablename__ = 'notification_preferences'
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()), index=True)
    user_id = Column(String, ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    email_enabled = Column(Boolean, default=True, nullable=False)
    push_enabled = Column(Boolean, default=True, nullable=False)
    sms_enabled = Column(Boolean, default=False, nullable=False)
    status_updates = Column(Boolean, default=True, nullable=False)
    urgent_alerts = Column(Boolean, default=True, nullable=False)
    weekly_digest = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    user = relationship("User", back_populates="notification_preferences")


class Notification(Base):
    __tablename__ = 'notifications'
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()), index=True)
    user_id = Column(String, ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    complaint_id = Column(String, ForeignKey('complaints.id', ondelete='CASCADE'), nullable=True, index=True)
    type = Column(String(50), nullable=False, index=True)  # 'status_update', 'urgent_alert', 'weekly_digest'
    title = Column(String(255), nullable=False)
    message = Column(Text, nullable=False)
    is_read = Column(Boolean, default=False, nullable=False, index=True)
    is_sent_email = Column(Boolean, default=False, nullable=False)
    is_sent_push = Column(Boolean, default=False, nullable=False)
    is_sent_sms = Column(Boolean, default=False, nullable=False)
    priority = Column(String(20), default='normal', nullable=False)  # 'low', 'normal', 'high', 'urgent'
    extra_data = Column(Text, nullable=True)  # JSON string for additional data
    created_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    sent_at = Column(DateTime(timezone=True), nullable=True)
    read_at = Column(DateTime(timezone=True), nullable=True)
    
    # Relationships
    user = relationship("User", back_populates="notifications")
    complaint = relationship("Report", back_populates="notifications")
    
    # Indexes for performance
    __table_args__ = (
        Index('idx_user_unread', 'user_id', 'is_read'),
        Index('idx_type_priority', 'type', 'priority'),
        Index('idx_created_sent', 'created_at', 'sent_at'),
    )


def init_db():
    Base.metadata.create_all(bind=engine)
