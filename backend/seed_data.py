"""
Seed data script to populate the database with default complaint categories
and other initial data as specified in the requirements.
"""

from sqlalchemy.orm import Session
from db import SessionLocal, ComplaintCategory
import uuid


def create_default_categories():
    """Create default complaint categories as specified in requirements."""
    db = SessionLocal()
    try:
        # Check if categories already exist
        existing_categories = db.query(ComplaintCategory).count()
        if existing_categories > 0:
            print("Categories already exist, skipping seed data creation.")
            return

        # Default categories from requirements (5.1)
        default_categories = [
            {
                "name": "Roads",
                "description": "Issues related to road conditions, potholes, and road infrastructure",
                "icon": "road",
                "color": "#FF6B35",
                "sort_order": 1
            },
            {
                "name": "Garbage",
                "description": "Waste management, garbage collection, and cleanliness issues",
                "icon": "trash",
                "color": "#4ECDC4",
                "sort_order": 2
            },
            {
                "name": "Traffic Signals",
                "description": "Traffic light malfunctions, signal timing issues",
                "icon": "traffic-light",
                "color": "#45B7D1",
                "sort_order": 3
            },
            {
                "name": "Street Lights",
                "description": "Street lighting issues, broken or non-functional lights",
                "icon": "lightbulb",
                "color": "#F7DC6F",
                "sort_order": 4
            },
            {
                "name": "Water Issues",
                "description": "Water supply problems, leakages, drainage issues",
                "icon": "water",
                "color": "#3498DB",
                "sort_order": 5
            },
            {
                "name": "Other",
                "description": "Other civic issues not covered by specific categories",
                "icon": "more",
                "color": "#95A5A6",
                "sort_order": 6
            }
        ]

        # Create category records
        for category_data in default_categories:
            category = ComplaintCategory(
                id=str(uuid.uuid4()),
                **category_data
            )
            db.add(category)

        db.commit()
        print(f"Successfully created {len(default_categories)} default complaint categories.")

    except Exception as e:
        db.rollback()
        print(f"Error creating default categories: {e}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    create_default_categories()