"""
Category management service for handling complaint categories.
"""

from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import timedelta

import db
from models import ComplaintCategoryCreate, ComplaintCategoryResponse
from services.cache_service import cached, CacheKeys, CacheInvalidator, cache_service


class CategoryService:
    """Service for managing complaint categories."""
    
    def __init__(self, db_session: Session):
        self.db_session = db_session
    
    def create_category(self, category_data: ComplaintCategoryCreate) -> db.ComplaintCategory:
        """
        Create a new complaint category.
        
        Args:
            category_data: Category creation data
            
        Returns:
            Created category record
            
        Raises:
            ValueError: If category name already exists
        """
        # Check if category name already exists
        existing = (
            self.db_session.query(db.ComplaintCategory)
            .filter(db.ComplaintCategory.name == category_data.name)
            .first()
        )
        
        if existing:
            raise ValueError(f"Category '{category_data.name}' already exists")
        
        # Create new category
        category = db.ComplaintCategory(
            name=category_data.name,
            description=category_data.description,
            icon=category_data.icon,
            color=category_data.color,
            is_active=category_data.is_active,
            sort_order=category_data.sort_order
        )
        
        self.db_session.add(category)
        self.db_session.commit()
        self.db_session.refresh(category)
        
        # Invalidate category caches
        CacheInvalidator.invalidate_category_data()
        
        return category
    
    @cached(ttl=timedelta(hours=1), key_prefix="categories")
    def get_all_categories(self, include_inactive: bool = False) -> List[Dict[str, Any]]:
        """
        Get all complaint categories with caching.
        
        Args:
            include_inactive: Whether to include inactive categories
            
        Returns:
            List of category dictionaries ordered by sort_order
        """
        query = self.db_session.query(db.ComplaintCategory)
        
        if not include_inactive:
            query = query.filter(db.ComplaintCategory.is_active == True)
        
        categories = query.order_by(db.ComplaintCategory.sort_order, db.ComplaintCategory.name).all()
        
        # Convert to dictionaries for caching
        return [
            {
                "id": cat.id,
                "name": cat.name,
                "description": cat.description,
                "icon": cat.icon,
                "color": cat.color,
                "is_active": cat.is_active,
                "sort_order": cat.sort_order
            }
            for cat in categories
        ]
    
    def get_category_by_id(self, category_id: str) -> Optional[db.ComplaintCategory]:
        """
        Get category by ID.
        
        Args:
            category_id: ID of the category
            
        Returns:
            Category record or None if not found
        """
        return (
            self.db_session.query(db.ComplaintCategory)
            .filter(db.ComplaintCategory.id == category_id)
            .first()
        )
    
    def get_category_by_name(self, name: str) -> Optional[db.ComplaintCategory]:
        """
        Get category by name.
        
        Args:
            name: Name of the category
            
        Returns:
            Category record or None if not found
        """
        return (
            self.db_session.query(db.ComplaintCategory)
            .filter(db.ComplaintCategory.name == name)
            .first()
        )
    
    def search_categories_by_name(self, search_term: str, include_inactive: bool = False) -> List[db.ComplaintCategory]:
        """
        Search categories by name (case-insensitive partial match).
        
        Args:
            search_term: Search term for category name
            include_inactive: Whether to include inactive categories
            
        Returns:
            List of matching category records ordered by sort_order
        """
        query = self.db_session.query(db.ComplaintCategory)
        
        # Apply name filter (case-insensitive partial match)
        search_pattern = f"%{search_term}%"
        query = query.filter(db.ComplaintCategory.name.ilike(search_pattern))
        
        # Apply active filter
        if not include_inactive:
            query = query.filter(db.ComplaintCategory.is_active == True)
        
        return query.order_by(db.ComplaintCategory.sort_order, db.ComplaintCategory.name).all()
    
    def update_category(
        self, 
        category_id: str, 
        update_data: Dict[str, Any]
    ) -> Optional[db.ComplaintCategory]:
        """
        Update an existing category.
        
        Args:
            category_id: ID of the category to update
            update_data: Dictionary of fields to update
            
        Returns:
            Updated category record or None if not found
            
        Raises:
            ValueError: If trying to update name to an existing name
        """
        category = self.get_category_by_id(category_id)
        if not category:
            return None
        
        # Check for name conflicts if name is being updated
        if 'name' in update_data and update_data['name'] != category.name:
            existing = self.get_category_by_name(update_data['name'])
            if existing:
                raise ValueError(f"Category '{update_data['name']}' already exists")
        
        # Update fields
        for field, value in update_data.items():
            if hasattr(category, field):
                setattr(category, field, value)
        
        self.db_session.commit()
        self.db_session.refresh(category)
        
        # Invalidate category caches
        CacheInvalidator.invalidate_category_data()
        
        return category
    
    def delete_category(self, category_id: str) -> bool:
        """
        Delete a category (soft delete by setting is_active to False).
        
        Args:
            category_id: ID of the category to delete
            
        Returns:
            True if category was deleted, False if not found
            
        Raises:
            ValueError: If category has associated complaints
        """
        category = self.get_category_by_id(category_id)
        if not category:
            return False
        
        # Check if category has associated complaints
        complaint_count = (
            self.db_session.query(db.Report)
            .filter(db.Report.category == category.name)
            .count()
        )
        
        if complaint_count > 0:
            raise ValueError(
                f"Cannot delete category '{category.name}' as it has {complaint_count} associated complaints. "
                "Consider deactivating it instead."
            )
        
        # Soft delete by setting is_active to False
        category.is_active = False
        self.db_session.commit()
        
        # Invalidate category caches
        CacheInvalidator.invalidate_category_data()
        
        return True
    
    @cached(ttl=timedelta(minutes=15), key_prefix="category_stats")
    def get_category_statistics(self) -> List[Dict[str, Any]]:
        """
        Get statistics for each category with caching.
        
        Returns:
            List of dictionaries containing category stats
        """
        # Get complaint counts by category
        category_stats = (
            self.db_session.query(
                db.ComplaintCategory.id,
                db.ComplaintCategory.name,
                db.ComplaintCategory.description,
                db.ComplaintCategory.is_active,
                func.count(db.Report.id).label('complaint_count')
            )
            .outerjoin(db.Report, db.ComplaintCategory.name == db.Report.category)
            .group_by(
                db.ComplaintCategory.id,
                db.ComplaintCategory.name,
                db.ComplaintCategory.description,
                db.ComplaintCategory.is_active
            )
            .order_by(db.ComplaintCategory.sort_order, db.ComplaintCategory.name)
            .all()
        )
        
        return [
            {
                "id": stat.id,
                "name": stat.name,
                "description": stat.description,
                "is_active": stat.is_active,
                "complaint_count": stat.complaint_count
            }
            for stat in category_stats
        ]
    
    def reorder_categories(self, category_orders: List[Dict[str, Any]]) -> bool:
        """
        Update sort order for multiple categories.
        
        Args:
            category_orders: List of dicts with 'id' and 'sort_order' keys
            
        Returns:
            True if successful
        """
        try:
            for item in category_orders:
                category = self.get_category_by_id(item['id'])
                if category:
                    category.sort_order = item['sort_order']
            
            self.db_session.commit()
            
            # Invalidate category caches
            CacheInvalidator.invalidate_category_data()
            
            return True
        except Exception:
            self.db_session.rollback()
            return False
    
    def seed_default_categories(self) -> List[db.ComplaintCategory]:
        """
        Create default categories if none exist.
        
        Returns:
            List of created categories
        """
        existing_count = self.db_session.query(db.ComplaintCategory).count()
        if existing_count > 0:
            return []
        
        default_categories = [
            {
                "name": "Roads",
                "description": "Road maintenance, potholes, traffic issues",
                "icon": "road",
                "color": "#FF6B6B",
                "sort_order": 1
            },
            {
                "name": "Garbage",
                "description": "Waste management, littering, collection issues",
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
                "description": "Street lighting issues, broken lights",
                "icon": "lightbulb",
                "color": "#F9CA24",
                "sort_order": 4
            },
            {
                "name": "Water Issues",
                "description": "Water supply, drainage, flooding problems",
                "icon": "water",
                "color": "#6C5CE7",
                "sort_order": 5
            },
            {
                "name": "Other",
                "description": "Other civic issues not covered above",
                "icon": "more",
                "color": "#A0A0A0",
                "sort_order": 6
            }
        ]
        
        created_categories = []
        for cat_data in default_categories:
            category = db.ComplaintCategory(**cat_data)
            self.db_session.add(category)
            created_categories.append(category)
        
        self.db_session.commit()
        
        for category in created_categories:
            self.db_session.refresh(category)
        
        return created_categories


# Service instance factory
def get_category_service(db_session: Session) -> CategoryService:
    """Factory function to create CategoryService instance."""
    return CategoryService(db_session)