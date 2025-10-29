"""
Performance optimization service for database queries and system monitoring.
"""

from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from sqlalchemy.orm import Session, joinedload, selectinload
from sqlalchemy import func, text, Index
from sqlalchemy.engine import Engine
import db
from services.cache_service import cached, cache_service


class PerformanceService:
    """Service for performance optimization and monitoring."""
    
    def __init__(self, db_session: Session):
        self.db_session = db_session
    
    @cached(ttl=timedelta(minutes=5), key_prefix="perf_stats")
    def get_database_stats(self) -> Dict[str, Any]:
        """
        Get database performance statistics.
        
        Returns:
            Dict containing database performance metrics
        """
        stats = {}
        
        try:
            # Table row counts
            stats["table_counts"] = {
                "complaints": self.db_session.query(db.Report).count(),
                "users": self.db_session.query(db.User).count(),
                "categories": self.db_session.query(db.ComplaintCategory).count(),
                "files": self.db_session.query(db.ComplaintFile).count(),
                "status_history": self.db_session.query(db.ComplaintStatusHistory).count()
            }
            
            # Recent activity (last 24 hours)
            yesterday = datetime.utcnow() - timedelta(days=1)
            stats["recent_activity"] = {
                "complaints_24h": self.db_session.query(db.Report)
                    .filter(db.Report.created_at >= yesterday).count(),
                "status_changes_24h": self.db_session.query(db.ComplaintStatusHistory)
                    .filter(db.ComplaintStatusHistory.created_at >= yesterday).count()
            }
            
            # Database size information (SQLite specific)
            if hasattr(db.engine.url, 'database') and db.engine.url.database:
                try:
                    import os
                    if os.path.exists(db.engine.url.database):
                        db_size = os.path.getsize(db.engine.url.database)
                        stats["database_size_bytes"] = db_size
                        stats["database_size_mb"] = round(db_size / (1024 * 1024), 2)
                except Exception:
                    pass
            
            # Query performance metrics
            stats["query_performance"] = self._get_query_performance_stats()
            
        except Exception as e:
            stats["error"] = str(e)
        
        return stats
    
    def _get_query_performance_stats(self) -> Dict[str, Any]:
        """Get query performance statistics."""
        try:
            # Test common query performance
            start_time = datetime.utcnow()
            
            # Test complaint listing query (most common)
            self.db_session.query(db.Report).limit(10).all()
            complaint_query_time = (datetime.utcnow() - start_time).total_seconds()
            
            # Test category query
            start_time = datetime.utcnow()
            self.db_session.query(db.ComplaintCategory).all()
            category_query_time = (datetime.utcnow() - start_time).total_seconds()
            
            return {
                "complaint_list_query_ms": round(complaint_query_time * 1000, 2),
                "category_query_ms": round(category_query_time * 1000, 2)
            }
        except Exception as e:
            return {"error": str(e)}
    
    def get_optimized_complaints_query(
        self,
        filters: Optional[Dict[str, Any]] = None,
        include_files: bool = True,
        include_user: bool = True,
        include_status_history: bool = False
    ):
        """
        Get optimized complaints query with eager loading.
        
        Args:
            filters: Query filters to apply
            include_files: Whether to eager load files
            include_user: Whether to eager load user data
            include_status_history: Whether to eager load status history
            
        Returns:
            Optimized SQLAlchemy query
        """
        # Base query with optimized loading
        query = self.db_session.query(db.Report)
        
        # Eager loading options to prevent N+1 queries
        if include_files:
            query = query.options(selectinload(db.Report.files))
        
        if include_user:
            query = query.options(joinedload(db.Report.user))
        
        if include_status_history:
            query = query.options(selectinload(db.Report.status_history))
        
        # Apply filters if provided
        if filters:
            if filters.get("category"):
                query = query.filter(db.Report.category == filters["category"])
            
            if filters.get("status"):
                query = query.filter(db.Report.status == filters["status"])
            
            if filters.get("user_id"):
                query = query.filter(db.Report.user_id == filters["user_id"])
            
            if filters.get("date_from"):
                query = query.filter(db.Report.created_at >= filters["date_from"])
            
            if filters.get("date_to"):
                query = query.filter(db.Report.created_at <= filters["date_to"])
            
            # Location-based filtering
            if all(k in filters for k in ["min_lat", "max_lat", "min_lon", "max_lon"]):
                query = query.filter(
                    db.Report.latitude.between(filters["min_lat"], filters["max_lat"]),
                    db.Report.longitude.between(filters["min_lon"], filters["max_lon"])
                )
        
        return query
    
    def get_complaint_aggregations(self) -> Dict[str, Any]:
        """
        Get complaint aggregations with optimized queries.
        
        Returns:
            Dict containing aggregated complaint data
        """
        # Use a single query with multiple aggregations
        result = self.db_session.query(
            func.count(db.Report.id).label('total_count'),
            func.count(func.distinct(db.Report.category)).label('unique_categories'),
            func.count(func.distinct(db.Report.user_id)).label('unique_users'),
            func.avg(
                func.extract('epoch', db.Report.resolved_at - db.Report.created_at) / 3600
            ).label('avg_resolution_hours')
        ).filter(
            db.Report.resolved_at.isnot(None)
        ).first()
        
        # Status distribution in a single query
        status_distribution = dict(
            self.db_session.query(
                db.Report.status,
                func.count(db.Report.id)
            ).group_by(db.Report.status).all()
        )
        
        # Category distribution in a single query
        category_distribution = dict(
            self.db_session.query(
                db.Report.category,
                func.count(db.Report.id)
            ).group_by(db.Report.category).all()
        )
        
        return {
            "total_complaints": result.total_count or 0,
            "unique_categories": result.unique_categories or 0,
            "unique_users": result.unique_users or 0,
            "avg_resolution_hours": float(result.avg_resolution_hours or 0),
            "status_distribution": status_distribution,
            "category_distribution": category_distribution
        }
    
    def optimize_database_indexes(self) -> Dict[str, Any]:
        """
        Create additional database indexes for performance optimization.
        
        Returns:
            Dict containing optimization results
        """
        results = {"created_indexes": [], "errors": []}
        
        try:
            # Additional indexes for common query patterns
            additional_indexes = [
                # Composite index for location-based queries
                Index('idx_complaints_location_status', 
                      db.Report.latitude, db.Report.longitude, db.Report.status),
                
                # Index for user complaints
                Index('idx_complaints_user_created', 
                      db.Report.user_id, db.Report.created_at.desc()),
                
                # Index for category and date filtering
                Index('idx_complaints_category_date', 
                      db.Report.category, db.Report.created_at.desc()),
                
                # Index for status history queries
                Index('idx_status_history_complaint_date',
                      db.ComplaintStatusHistory.complaint_id, 
                      db.ComplaintStatusHistory.created_at.desc()),
                
                # Index for file lookups
                Index('idx_files_complaint_type',
                      db.ComplaintFile.complaint_id, db.ComplaintFile.file_type)
            ]
            
            for index in additional_indexes:
                try:
                    # Check if index already exists
                    existing_indexes = [idx.name for idx in db.Report.__table__.indexes]
                    if index.name not in existing_indexes:
                        index.create(db.engine)
                        results["created_indexes"].append(index.name)
                except Exception as e:
                    results["errors"].append(f"Failed to create {index.name}: {str(e)}")
            
        except Exception as e:
            results["errors"].append(f"General error: {str(e)}")
        
        return results
    
    def analyze_slow_queries(self) -> List[Dict[str, Any]]:
        """
        Analyze potentially slow queries and provide optimization suggestions.
        
        Returns:
            List of query analysis results
        """
        suggestions = []
        
        # Check for missing indexes on frequently filtered columns
        try:
            # Analyze complaint queries
            total_complaints = self.db_session.query(db.Report).count()
            
            if total_complaints > 1000:
                suggestions.append({
                    "type": "index_suggestion",
                    "table": "complaints",
                    "suggestion": "Consider partitioning by date for large datasets",
                    "reason": f"Table has {total_complaints} rows"
                })
            
            # Check for N+1 query patterns
            suggestions.append({
                "type": "query_optimization",
                "suggestion": "Use eager loading (joinedload/selectinload) for related data",
                "reason": "Prevents N+1 queries when loading complaints with files/users"
            })
            
            # Check cache hit rates
            cache_stats = cache_service.get_stats()
            if cache_stats.get("status") == "available":
                hits = cache_stats.get("keyspace_hits", 0)
                misses = cache_stats.get("keyspace_misses", 0)
                if hits + misses > 0:
                    hit_rate = hits / (hits + misses)
                    if hit_rate < 0.8:
                        suggestions.append({
                            "type": "cache_optimization",
                            "suggestion": "Cache hit rate is low - consider adjusting TTL or cache keys",
                            "reason": f"Current hit rate: {hit_rate:.2%}"
                        })
            
        except Exception as e:
            suggestions.append({
                "type": "error",
                "suggestion": "Could not analyze queries",
                "reason": str(e)
            })
        
        return suggestions
    
    def get_connection_pool_stats(self) -> Dict[str, Any]:
        """
        Get database connection pool statistics.
        
        Returns:
            Dict containing connection pool metrics
        """
        try:
            pool = db.engine.pool
            return {
                "pool_size": pool.size(),
                "checked_in": pool.checkedin(),
                "checked_out": pool.checkedout(),
                "overflow": pool.overflow(),
                "invalid": pool.invalid()
            }
        except Exception as e:
            return {"error": str(e)}
    
    def cleanup_old_data(self, days_to_keep: int = 365) -> Dict[str, Any]:
        """
        Clean up old data to maintain performance.
        
        Args:
            days_to_keep: Number of days of data to keep
            
        Returns:
            Dict containing cleanup results
        """
        cutoff_date = datetime.utcnow() - timedelta(days=days_to_keep)
        results = {"deleted_records": {}, "errors": []}
        
        try:
            # Clean up old status history records for resolved complaints
            old_status_records = self.db_session.query(db.ComplaintStatusHistory).join(
                db.Report
            ).filter(
                db.Report.status == 'resolved',
                db.Report.resolved_at < cutoff_date,
                db.ComplaintStatusHistory.created_at < cutoff_date
            ).count()
            
            if old_status_records > 0:
                # In a real implementation, you might archive rather than delete
                results["deleted_records"]["status_history"] = old_status_records
                # Uncomment to actually delete:
                # self.db_session.query(db.ComplaintStatusHistory).join(
                #     db.Report
                # ).filter(
                #     db.Report.status == 'resolved',
                #     db.Report.resolved_at < cutoff_date,
                #     db.ComplaintStatusHistory.created_at < cutoff_date
                # ).delete(synchronize_session=False)
            
            # Clean up cache entries
            if cache_service.is_available():
                # This would require implementing cache key expiration tracking
                results["cache_cleanup"] = "Cache cleanup not implemented"
            
        except Exception as e:
            results["errors"].append(str(e))
        
        return results


# Factory function
def get_performance_service(db_session: Session) -> PerformanceService:
    """Factory function to create PerformanceService instance."""
    return PerformanceService(db_session)