#!/usr/bin/env python3
"""
Database migration script for production deployment.
This script handles database migrations and initial setup for different environments.
"""

import os
import sys
import logging
from pathlib import Path
from alembic.config import Config
from alembic import command
from sqlalchemy import create_engine, text
from sqlalchemy.exc import OperationalError
import time

# Add the backend directory to the Python path
backend_dir = Path(__file__).parent
sys.path.insert(0, str(backend_dir))

from db import Base, engine, SessionLocal
from models import *  # Import all models to ensure they're registered

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def wait_for_database(max_retries=30, retry_interval=2):
    """Wait for database to be available."""
    logger.info("Waiting for database to be available...")
    
    for attempt in range(max_retries):
        try:
            # Try to connect to the database
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            logger.info("Database is available!")
            return True
        except OperationalError as e:
            logger.warning(f"Database not ready (attempt {attempt + 1}/{max_retries}): {e}")
            if attempt < max_retries - 1:
                time.sleep(retry_interval)
            else:
                logger.error("Database is not available after maximum retries")
                return False
    
    return False


def create_alembic_config():
    """Create Alembic configuration."""
    alembic_cfg = Config()
    
    # Set the script location
    script_location = backend_dir / "alembic"
    alembic_cfg.set_main_option("script_location", str(script_location))
    
    # Set the database URL
    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        raise ValueError("DATABASE_URL environment variable is required")
    
    alembic_cfg.set_main_option("sqlalchemy.url", database_url)
    
    return alembic_cfg


def run_migrations():
    """Run database migrations."""
    logger.info("Running database migrations...")
    
    try:
        alembic_cfg = create_alembic_config()
        
        # Run migrations
        command.upgrade(alembic_cfg, "head")
        logger.info("Database migrations completed successfully")
        return True
        
    except Exception as e:
        logger.error(f"Migration failed: {e}")
        return False


def seed_initial_data():
    """Seed initial data for the application."""
    logger.info("Seeding initial data...")
    
    try:
        db = SessionLocal()
        
        # Import and run seeding functions
        from services.category_service import get_category_service
        
        category_service = get_category_service(db)
        category_service.seed_default_categories()
        
        logger.info("Initial data seeded successfully")
        return True
        
    except Exception as e:
        logger.error(f"Data seeding failed: {e}")
        return False
    finally:
        db.close()


def create_initial_migration():
    """Create initial migration if none exists."""
    logger.info("Creating initial migration...")
    
    try:
        alembic_cfg = create_alembic_config()
        
        # Check if migrations directory exists
        migrations_dir = backend_dir / "alembic" / "versions"
        if not migrations_dir.exists() or not list(migrations_dir.glob("*.py")):
            logger.info("No existing migrations found, creating initial migration...")
            command.revision(alembic_cfg, autogenerate=True, message="Initial migration")
        else:
            logger.info("Existing migrations found, skipping initial migration creation")
        
        return True
        
    except Exception as e:
        logger.error(f"Failed to create initial migration: {e}")
        return False


def check_migration_status():
    """Check current migration status."""
    logger.info("Checking migration status...")
    
    try:
        alembic_cfg = create_alembic_config()
        
        # Get current revision
        from alembic.runtime.migration import MigrationContext
        from alembic.script import ScriptDirectory
        
        with engine.connect() as conn:
            context = MigrationContext.configure(conn)
            current_rev = context.get_current_revision()
            
        script = ScriptDirectory.from_config(alembic_cfg)
        head_rev = script.get_current_head()
        
        logger.info(f"Current revision: {current_rev}")
        logger.info(f"Head revision: {head_rev}")
        
        if current_rev == head_rev:
            logger.info("Database is up to date")
        else:
            logger.info("Database needs migration")
        
        return True
        
    except Exception as e:
        logger.error(f"Failed to check migration status: {e}")
        return False


def main():
    """Main migration function."""
    logger.info("Starting database migration process...")
    
    # Parse command line arguments
    command_arg = sys.argv[1] if len(sys.argv) > 1 else "migrate"
    
    # Wait for database to be available
    if not wait_for_database():
        sys.exit(1)
    
    success = True
    
    if command_arg == "migrate":
        # Run migrations
        success = run_migrations()
        
        # Seed initial data if migrations were successful
        if success:
            success = seed_initial_data()
            
    elif command_arg == "init":
        # Create initial migration
        success = create_initial_migration()
        
    elif command_arg == "status":
        # Check migration status
        success = check_migration_status()
        
    elif command_arg == "seed":
        # Seed data only
        success = seed_initial_data()
        
    else:
        logger.error(f"Unknown command: {command_arg}")
        logger.info("Available commands: migrate, init, status, seed")
        sys.exit(1)
    
    if success:
        logger.info("Migration process completed successfully")
        sys.exit(0)
    else:
        logger.error("Migration process failed")
        sys.exit(1)


if __name__ == "__main__":
    main()