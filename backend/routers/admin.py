"""
Admin router for complaint management and administrative operations.
"""

from typing import List, Optional, Dict, Any
from fastapi import APIRouter, HTTPException, status, Depends, Query
from sqlalchemy.orm import Session
from pydantic import BaseModel

import auth
import db
from models import (
    ComplaintStatus, ComplaintPriority, ComplaintResponse, 
    StatusHistoryResponse, ComplaintCategoryCreate, ComplaintCategoryResponse,
    SuccessResponse, ErrorResponse, UserResponse
)
from services.complaint_service import get_complaint_service
from services.category_service import get_category_service
from services.performance_service import get_performance_service
from services.cache_service import cache_service
from middleware.cache_middleware import APICacheInvalidator

router = APIRouter()


# Request/Response models for admin operations
class StatusUpdateRequest(BaseModel):
    """Request model for updating complaint status."""
    status: ComplaintStatus
    notes: Optional[str] = None


class BulkStatusUpdateRequest(BaseModel):
    """Request model for bulk status updates."""
    complaint_ids: List[str]
    status: ComplaintStatus
    notes: Optional[str] = None


class CategoryUpdateRequest(BaseModel):
    """Request model for updating categories."""
    name: Optional[str] = None
    description: Optional[str] = None
    icon: Optional[str] = None
    color: Optional[str] = None
    is_active: Optional[bool] = None
    sort_order: Optional[int] = None


class CategoryReorderRequest(BaseModel):
    """Request model for reordering categories."""
    category_orders: List[Dict[str, Any]]


class AdminStatsResponse(BaseModel):
    """Response model for admin statistics."""
    total_complaints: int
    status_counts: Dict[str, int]
    category_counts: Dict[str, int]
    priority_counts: Dict[str, int]
    recent_complaints_30_days: int
    average_resolution_hours: Optional[float]


def get_db():
    """Database dependency."""
    db_session = db.SessionLocal()
    try:
        yield db_session
    finally:
        db_session.close()


# Complaint Management Endpoints
@router.get("/complaints", response_model=List[ComplaintResponse])
async def list_complaints_admin(
    status: Optional[ComplaintStatus] = Query(None, description="Filter by status"),
    category: Optional[str] = Query(None, description="Filter by category"),
    priority: Optional[ComplaintPriority] = Query(None, description="Filter by priority"),
    user_id: Optional[str] = Query(None, description="Filter by user ID"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum number of results"),
    offset: int = Query(0, ge=0, description="Number of results to skip"),
    current_user: db.User = Depends(auth.require_admin),
    db_session: Session = Depends(get_db)
):
    """
    List all complaints with admin-level filtering options.
    Requires admin role.
    """
    try:
        query = db_session.query(db.Report)
        
        # Apply filters
        if status:
            query = query.filter(db.Report.status == status.value)
        if category:
            query = query.filter(db.Report.category == category)
        if priority:
            query = query.filter(db.Report.priority == priority.value)
        if user_id:
            query = query.filter(db.Report.user_id == user_id)
        
        # Get results with pagination
        complaints = (
            query.order_by(db.Report.created_at.desc())
            .offset(offset)
            .limit(limit)
            .all()
        )
        
        # Convert to response format
        results = []
        for complaint in complaints:
            # Get associated files
            files = [
                {
                    "id": f.id,
                    "complaint_id": f.complaint_id,
                    "filename": f.filename,
                    "original_filename": f.original_filename,
                    "file_type": f.file_type,
                    "file_size": f.file_size,
                    "storage_url": f.storage_url,
                    "thumbnail_url": f.thumbnail_url,
                    "created_at": f.created_at
                }
                for f in complaint.files
            ]
            
            # Get user info if available
            user_info = None
            if complaint.user:
                user_info = {
                    "id": complaint.user.id,
                    "email": complaint.user.email,
                    "name": complaint.user.name,
                    "phone": complaint.user.phone,
                    "role": complaint.user.role,
                    "created_at": complaint.user.created_at,
                    "updated_at": complaint.user.updated_at
                }
            
            complaint_data = ComplaintResponse(
                id=complaint.id,
                user_id=complaint.user_id,
                category=complaint.category,
                title=complaint.title,
                description=complaint.description,
                status=ComplaintStatus(complaint.status),
                priority=ComplaintPriority(complaint.priority),
                latitude=complaint.latitude,
                longitude=complaint.longitude,
                address=complaint.address,
                landmark=complaint.landmark,
                created_at=complaint.created_at,
                updated_at=complaint.updated_at,
                resolved_at=complaint.resolved_at,
                files=files,
                user=user_info
            )
            results.append(complaint_data)
        
        return results
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve complaints: {str(e)}"
        )


@router.get("/complaints/{complaint_id}", response_model=Dict[str, Any])
async def get_complaint_admin(
    complaint_id: str,
    current_user: db.User = Depends(auth.require_admin),
    db_session: Session = Depends(get_db)
):
    """
    Get detailed complaint information with status history.
    Requires admin role.
    """
    try:
        complaint_service = get_complaint_service(db_session)
        result = complaint_service.get_complaint_with_history(complaint_id)
        
        if not result:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Complaint with ID {complaint_id} not found"
            )
        
        complaint = result["complaint"]
        status_history = result["status_history"]
        
        # Format response
        return {
            "complaint": {
                "id": complaint.id,
                "user_id": complaint.user_id,
                "category": complaint.category,
                "title": complaint.title,
                "description": complaint.description,
                "status": complaint.status,
                "priority": complaint.priority,
                "latitude": complaint.latitude,
                "longitude": complaint.longitude,
                "address": complaint.address,
                "landmark": complaint.landmark,
                "created_at": complaint.created_at,
                "updated_at": complaint.updated_at,
                "resolved_at": complaint.resolved_at,
                "files": [
                    {
                        "id": f.id,
                        "filename": f.filename,
                        "original_filename": f.original_filename,
                        "file_type": f.file_type,
                        "storage_url": f.storage_url,
                        "created_at": f.created_at
                    }
                    for f in complaint.files
                ],
                "user": {
                    "id": complaint.user.id,
                    "email": complaint.user.email,
                    "name": complaint.user.name,
                    "role": complaint.user.role
                } if complaint.user else None
            },
            "status_history": [
                {
                    "id": h.id,
                    "old_status": h.old_status,
                    "new_status": h.new_status,
                    "notes": h.notes,
                    "changed_by": h.changed_by,
                    "created_at": h.created_at,
                    "changed_by_user": {
                        "id": h.changed_by_user.id,
                        "name": h.changed_by_user.name,
                        "email": h.changed_by_user.email
                    } if h.changed_by_user else None
                }
                for h in status_history
            ]
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve complaint details: {str(e)}"
        )


@router.put("/complaints/{complaint_id}/status", response_model=SuccessResponse)
async def update_complaint_status(
    complaint_id: str,
    status_update: StatusUpdateRequest,
    current_user: db.User = Depends(auth.require_admin),
    db_session: Session = Depends(get_db)
):
    """
    Update complaint status with validation and history tracking.
    Requires admin role.
    """
    try:
        complaint_service = get_complaint_service(db_session)
        result = complaint_service.update_complaint_status(
            complaint_id=complaint_id,
            new_status=status_update.status,
            changed_by=current_user.id,
            notes=status_update.notes
        )
        
        return SuccessResponse(
            success=True,
            message=f"Complaint status updated to {status_update.status.value}",
            data=result
        )
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update complaint status: {str(e)}"
        )


@router.post("/complaints/bulk-status-update", response_model=Dict[str, Any])
async def bulk_update_complaint_status(
    bulk_update: BulkStatusUpdateRequest,
    current_user: db.User = Depends(auth.require_admin),
    db_session: Session = Depends(get_db)
):
    """
    Update status for multiple complaints in bulk.
    Requires admin role.
    """
    try:
        complaint_service = get_complaint_service(db_session)
        result = complaint_service.bulk_update_status(
            complaint_ids=bulk_update.complaint_ids,
            new_status=bulk_update.status,
            changed_by=current_user.id,
            notes=bulk_update.notes
        )
        
        return {
            "success": True,
            "message": f"Bulk status update completed. {result['successful_updates']} successful, {result['failed_updates']} failed.",
            "data": result
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to perform bulk status update: {str(e)}"
        )


@router.get("/complaints/{complaint_id}/valid-transitions", response_model=List[str])
async def get_valid_status_transitions(
    complaint_id: str,
    current_user: db.User = Depends(auth.require_admin),
    db_session: Session = Depends(get_db)
):
    """
    Get valid status transitions for a complaint.
    Requires admin role.
    """
    try:
        complaint = db_session.query(db.Report).filter(db.Report.id == complaint_id).first()
        if not complaint:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Complaint with ID {complaint_id} not found"
            )
        
        complaint_service = get_complaint_service(db_session)
        current_status = ComplaintStatus(complaint.status)
        valid_transitions = complaint_service.get_valid_status_transitions(current_status)
        
        return valid_transitions
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get valid transitions: {str(e)}"
        )


# Category Management Endpoints
@router.get("/categories", response_model=List[ComplaintCategoryResponse])
async def list_categories_admin(
    include_inactive: bool = Query(False, description="Include inactive categories"),
    current_user: db.User = Depends(auth.require_admin),
    db_session: Session = Depends(get_db)
):
    """
    List all complaint categories with admin options.
    Requires admin role.
    """
    try:
        category_service = get_category_service(db_session)
        categories = category_service.get_all_categories(include_inactive=include_inactive)
        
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


@router.post("/categories", response_model=ComplaintCategoryResponse, status_code=status.HTTP_201_CREATED)
async def create_category(
    category_data: ComplaintCategoryCreate,
    current_user: db.User = Depends(auth.require_admin),
    db_session: Session = Depends(get_db)
):
    """
    Create a new complaint category.
    Requires admin role.
    """
    try:
        category_service = get_category_service(db_session)
        category = category_service.create_category(category_data)
        
        return ComplaintCategoryResponse(
            id=category.id,
            name=category.name,
            description=category.description,
            icon=category.icon,
            color=category.color,
            is_active=category.is_active,
            sort_order=category.sort_order
        )
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create category: {str(e)}"
        )


@router.put("/categories/{category_id}", response_model=ComplaintCategoryResponse)
async def update_category(
    category_id: str,
    update_data: CategoryUpdateRequest,
    current_user: db.User = Depends(auth.require_admin),
    db_session: Session = Depends(get_db)
):
    """
    Update an existing category.
    Requires admin role.
    """
    try:
        category_service = get_category_service(db_session)
        
        # Convert to dict, excluding None values
        update_dict = {k: v for k, v in update_data.dict().items() if v is not None}
        
        category = category_service.update_category(category_id, update_dict)
        if not category:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Category with ID {category_id} not found"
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
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update category: {str(e)}"
        )


@router.delete("/categories/{category_id}", response_model=SuccessResponse)
async def delete_category(
    category_id: str,
    current_user: db.User = Depends(auth.require_admin),
    db_session: Session = Depends(get_db)
):
    """
    Delete (deactivate) a category.
    Requires admin role.
    """
    try:
        category_service = get_category_service(db_session)
        success = category_service.delete_category(category_id)
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Category with ID {category_id} not found"
            )
        
        return SuccessResponse(
            success=True,
            message="Category deactivated successfully"
        )
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete category: {str(e)}"
        )


@router.post("/categories/reorder", response_model=SuccessResponse)
async def reorder_categories(
    reorder_data: CategoryReorderRequest,
    current_user: db.User = Depends(auth.require_admin),
    db_session: Session = Depends(get_db)
):
    """
    Reorder categories by updating sort_order values.
    Requires admin role.
    """
    try:
        category_service = get_category_service(db_session)
        success = category_service.reorder_categories(reorder_data.category_orders)
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to reorder categories"
            )
        
        return SuccessResponse(
            success=True,
            message="Categories reordered successfully"
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to reorder categories: {str(e)}"
        )


@router.get("/categories/statistics", response_model=List[Dict[str, Any]])
async def get_category_statistics(
    current_user: db.User = Depends(auth.require_admin),
    db_session: Session = Depends(get_db)
):
    """
    Get statistics for each category.
    Requires admin role.
    """
    try:
        category_service = get_category_service(db_session)
        stats = category_service.get_category_statistics()
        return stats
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve category statistics: {str(e)}"
        )


# Statistics and Dashboard Endpoints
@router.get("/statistics", response_model=AdminStatsResponse)
async def get_admin_statistics(
    current_user: db.User = Depends(auth.require_admin),
    db_session: Session = Depends(get_db)
):
    """
    Get comprehensive statistics for admin dashboard.
    Requires admin role.
    """
    try:
        complaint_service = get_complaint_service(db_session)
        stats = complaint_service.get_complaint_statistics()
        
        return AdminStatsResponse(
            total_complaints=stats["total_complaints"],
            status_counts=stats["status_counts"],
            category_counts=stats["category_counts"],
            priority_counts=stats["priority_counts"],
            recent_complaints_30_days=stats["recent_complaints_30_days"],
            average_resolution_hours=stats["average_resolution_hours"]
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve statistics: {str(e)}"
        )


# Utility Endpoints
@router.post("/categories/seed-defaults", response_model=SuccessResponse)
async def seed_default_categories(
    current_user: db.User = Depends(auth.require_admin),
    db_session: Session = Depends(get_db)
):
    """
    Create default categories if none exist.
    Requires admin role.
    """
    try:
        category_service = get_category_service(db_session)
        created_categories = category_service.seed_default_categories()
        
        if not created_categories:
            return SuccessResponse(
                success=True,
                message="Default categories already exist"
            )
        
        return SuccessResponse(
            success=True,
            message=f"Created {len(created_categories)} default categories",
            data={"created_count": len(created_categories)}
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to seed default categories: {str(e)}"
        )


# Performance Monitoring Endpoints
@router.get("/performance/database", response_model=Dict[str, Any])
async def get_database_performance(
    current_user: db.User = Depends(auth.require_admin),
    db_session: Session = Depends(get_db)
):
    """
    Get database performance statistics.
    Requires admin role.
    """
    try:
        performance_service = get_performance_service(db_session)
        stats = performance_service.get_database_stats()
        return stats
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve database performance stats: {str(e)}"
        )


@router.get("/performance/cache", response_model=Dict[str, Any])
async def get_cache_performance(
    current_user: db.User = Depends(auth.require_admin)
):
    """
    Get cache performance statistics.
    Requires admin role.
    """
    try:
        stats = cache_service.get_stats()
        return stats
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve cache performance stats: {str(e)}"
        )


@router.get("/performance/connection-pool", response_model=Dict[str, Any])
async def get_connection_pool_stats(
    current_user: db.User = Depends(auth.require_admin),
    db_session: Session = Depends(get_db)
):
    """
    Get database connection pool statistics.
    Requires admin role.
    """
    try:
        performance_service = get_performance_service(db_session)
        stats = performance_service.get_connection_pool_stats()
        return stats
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve connection pool stats: {str(e)}"
        )


@router.get("/performance/query-analysis", response_model=List[Dict[str, Any]])
async def get_query_analysis(
    current_user: db.User = Depends(auth.require_admin),
    db_session: Session = Depends(get_db)
):
    """
    Get query performance analysis and optimization suggestions.
    Requires admin role.
    """
    try:
        performance_service = get_performance_service(db_session)
        analysis = performance_service.analyze_slow_queries()
        return analysis
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to analyze queries: {str(e)}"
        )


@router.post("/performance/optimize-indexes", response_model=Dict[str, Any])
async def optimize_database_indexes(
    current_user: db.User = Depends(auth.require_admin),
    db_session: Session = Depends(get_db)
):
    """
    Create additional database indexes for performance optimization.
    Requires admin role.
    """
    try:
        performance_service = get_performance_service(db_session)
        results = performance_service.optimize_database_indexes()
        return results
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to optimize indexes: {str(e)}"
        )


@router.post("/performance/clear-cache", response_model=SuccessResponse)
async def clear_cache(
    cache_type: str = Query("all", description="Type of cache to clear: all, categories, stats, api"),
    current_user: db.User = Depends(auth.require_admin)
):
    """
    Clear various types of cached data.
    Requires admin role.
    """
    try:
        if cache_type == "all":
            APICacheInvalidator.invalidate_all()
            cache_service.delete_pattern("*")
            message = "All caches cleared"
        elif cache_type == "categories":
            APICacheInvalidator.invalidate_categories()
            cache_service.delete_pattern("categories:*")
            message = "Category caches cleared"
        elif cache_type == "stats":
            APICacheInvalidator.invalidate_stats()
            cache_service.delete_pattern("stats:*")
            message = "Statistics caches cleared"
        elif cache_type == "api":
            APICacheInvalidator.invalidate_all()
            message = "API response caches cleared"
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid cache type. Must be one of: all, categories, stats, api"
            )
        
        return SuccessResponse(
            success=True,
            message=message
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to clear cache: {str(e)}"
        )


@router.post("/performance/cleanup-data", response_model=Dict[str, Any])
async def cleanup_old_data(
    days_to_keep: int = Query(365, ge=30, le=3650, description="Number of days of data to keep"),
    current_user: db.User = Depends(auth.require_admin),
    db_session: Session = Depends(get_db)
):
    """
    Clean up old data to maintain performance.
    Requires admin role.
    """
    try:
        performance_service = get_performance_service(db_session)
        results = performance_service.cleanup_old_data(days_to_keep)
        return results
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to cleanup old data: {str(e)}"
        )