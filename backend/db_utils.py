"""
Database utility functions for common operations.
"""

from sqlalchemy.orm import Session
from sqlalchemy import text
from db import SessionLocal, engine, Base
from typing import Optional
import logging

logger = logging.getLogger(__name__)


def get_db() -> Session:
    """
    Dependency function to get database session.
    Use this in FastAPI endpoints.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def create_tables():
    """Create all database tables."""
    try:
        Base.metadata.create_all(bind=engine)
        logger.info("Database tables created successfully")
    except Exception as e:
        logger.error(f"Error creating database tables: {e}")
        raise


def drop_tables():
    """Drop all database tables. Use with caution!"""
    try:
        Base.metadata.drop_all(bind=engine)
        logger.info("Database tables dropped successfully")
    except Exception as e:
        logger.error(f"Error dropping database tables: {e}")
        raise


def reset_database():
    """Reset database by dropping and recreating all tables."""
    try:
        drop_tables()
        create_tables()
        logger.info("Database reset successfully")
    except Exception as e:
        logger.error(f"Error resetting database: {e}")
        raise


def check_database_connection() -> bool:
    """Check if database connection is working."""
    try:
        db = SessionLocal()
        # Try to execute a simple query
        db.execute(text("SELECT 1"))
        db.close()
        return True
    except Exception as e:
        logger.error(f"Database connection failed: {e}")
        return False


def get_table_info(table_name: str) -> Optional[dict]:
    """Get information about a specific table."""
    try:
        from sqlalchemy import inspect
        inspector = inspect(engine)
        
        if table_name not in inspector.get_table_names():
            return None
        
        columns = inspector.get_columns(table_name)
        indexes = inspector.get_indexes(table_name)
        foreign_keys = inspector.get_foreign_keys(table_name)
        
        return {
            "table_name": table_name,
            "columns": columns,
            "indexes": indexes,
            "foreign_keys": foreign_keys
        }
    except Exception as e:
        logger.error(f"Error getting table info for {table_name}: {e}")
        return None


def get_database_stats() -> dict:
    """Get basic database statistics."""
    try:
        db = SessionLocal()
        stats = {}
        
        # Get table names
        from sqlalchemy import inspect
        inspector = inspect(engine)
        tables = inspector.get_table_names()
        
        # Count records in each table
        for table in tables:
            if table != 'alembic_version':  # Skip alembic version table
                try:
                    result = db.execute(text(f"SELECT COUNT(*) FROM {table}"))
                    count = result.scalar()
                    stats[table] = count
                except Exception as e:
                    logger.warning(f"Could not count records in {table}: {e}")
                    stats[table] = "Error"
        
        db.close()
        return stats
    except Exception as e:
        logger.error(f"Error getting database stats: {e}")
        return {}


def backup_database(backup_path: str):
    """
    Create a backup of the SQLite database.
    Only works with SQLite databases.
    """
    import shutil
    import os
    
    try:
        if not engine.url.database or not engine.url.database.endswith('.db'):
            raise ValueError("Backup only supported for SQLite databases")
        
        db_path = engine.url.database
        if os.path.exists(db_path):
            shutil.copy2(db_path, backup_path)
            logger.info(f"Database backed up to {backup_path}")
        else:
            raise FileNotFoundError(f"Database file not found: {db_path}")
    except Exception as e:
        logger.error(f"Error backing up database: {e}")
        raise


if __name__ == "__main__":
    # Test database utilities
    print("Testing database utilities...")
    
    print(f"Database connection: {'✓' if check_database_connection() else '✗'}")
    
    print("\nDatabase statistics:")
    stats = get_database_stats()
    for table, count in stats.items():
        print(f"  {table}: {count} records")
    
    print("\nTable information for 'complaints':")
    info = get_table_info('complaints')
    if info:
        print(f"  Columns: {len(info['columns'])}")
        print(f"  Indexes: {len(info['indexes'])}")
        print(f"  Foreign Keys: {len(info['foreign_keys'])}")
    else:
        print("  Table not found")