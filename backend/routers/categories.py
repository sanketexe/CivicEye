"""
Public categories router for complaint categories.
"""

from typing import List
from fastapi import APIRouter, HTTPException, status, Depends
from sqlalchemy.orm import Session

import db
from models import ComplaintCategoryResponse
from services.category_service import get_category_service

router = APIRouter()


def get_db():
    """Database dependency."""
    db_session = db.SessionLocal()
    try:
        yield db_session
    finally:
        db_session.close()


@router.get("/", response_model=List[ComplaintCategoryResponse])
async def list_categories(
    db_session: Session = Depends(get_db)
):
    """
    Get all active complaint categories for public use.
    Returns categories ordered by sort_order.
    """
    try:
        category_service = get_category_service(db_session)
        categories = category_service.get_all_categories(include_inactive=False)
        
        return [
            ComplaintCategoryResponse(
                id=cat.id,
                name=cat.name,
                description=cat.description,
                icon=cat.icon,
                color=cat.color,
                is_active=cat.is_active,
                sort_order=cat.sort_order
            )
            for cat in categories
        ]
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve categories: {str(e)}"
        )


@router.get("/{category_id}", response_model=ComplaintCategoryResponse)
async def get_category(
    category_id: str,
    db_session: Session = Depends(get_db)
):
    """
    Get a specific category by ID.
    """
    try:
        category_service = get_category_service(db_session)
        category = category_service.get_category_by_id(category_id)
        
        if not category:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Category with ID {category_id} not found"
            )
        
        if not category.is_active:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Category with ID {category_id} is not available"
            )
        
        return ComplaintCategoryResponse(
            id=category.id,
            name=category.name,
            description=category.description,
            icon=category.icon,
            color=category.color,
            is_active=category.is_active,
            sort_order=category.sort_order
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve category: {str(e)}"
        )


@router.get("/search/by-name", response_model=List[ComplaintCategoryResponse])
async def search_categories_by_name(
    name: str,
    include_inactive: bool = False,
    db_session: Session = Depends(get_db)
):
    """
    Search categories by name (case-insensitive partial match).
    
    - **name**: Search term for category name
    - **include_inactive**: Whether to include inactive categories (default: False)
    """
    try:
        category_service = get_category_service(db_session)
        categories = category_service.search_categories_by_name(name, include_inactive)
        
        return [
            ComplaintCategoryResponse(
                id=cat.id,
                name=cat.name,
                description=cat.description,
                icon=cat.icon,
                color=cat.color,
                is_active=cat.is_active,
                sort_order=cat.sort_order
            )
            for cat in categories
        ]
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to search categories: {str(e)}"
        )


@router.get("/stats/usage", response_model=dict)
async def get_category_usage_stats(
    db_session: Session = Depends(get_db)
):
    """
    Get usage statistics for all categories.
    Returns complaint count per category.
    """
    try:
        # Query complaint counts by category
        from sqlalchemy import func
        stats_query = db_session.query(
            db.Report.category,
            func.count(db.Report.id).label('complaint_count'),
            func.count(func.distinct(db.Report.user_id)).label('unique_users'),
            func.max(db.Report.created_at).label('latest_complaint')
        ).group_by(db.Report.category).all()
        
        # Get category details
        category_service = get_category_service(db_session)
        all_categories = category_service.get_all_categories(include_inactive=True)
        category_map = {cat.name: cat for cat in all_categories}
        
        # Build response
        category_stats = []
        for stat in stats_query:
            category_info = category_map.get(stat.category)
            category_stats.append({
                "category": stat.category,
                "complaint_count": stat.complaint_count,
                "unique_users": stat.unique_users,
                "latest_complaint": stat.latest_complaint.isoformat() if stat.latest_complaint else None,
                "category_info": {
                    "id": category_info.id if category_info else None,
                    "name": category_info.name if category_info else stat.category,
                    "description": category_info.description if category_info else None,
                    "icon": category_info.icon if category_info else None,
                    "color": category_info.color if category_info else None,
                    "is_active": category_info.is_active if category_info else True
                } if category_info else None
            })
        
        # Add categories with zero complaints
        used_categories = {stat.category for stat in stats_query}
        for category in all_categories:
            if category.name not in used_categories:
                category_stats.append({
                    "category": category.name,
                    "complaint_count": 0,
                    "unique_users": 0,
                    "latest_complaint": None,
                    "category_info": {
                        "id": category.id,
                        "name": category.name,
                        "description": category.description,
                        "icon": category.icon,
                        "color": category.color,
                        "is_active": category.is_active
                    }
                })
        
        # Sort by complaint count (descending)
        category_stats.sort(key=lambda x: x['complaint_count'], reverse=True)
        
        return {
            "category_stats": category_stats,
            "total_categories": len(category_stats),
            "active_categories": len([c for c in all_categories if c.is_active]),
            "total_complaints": sum(stat['complaint_count'] for stat in category_stats)
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve category statistics: {str(e)}"
        )