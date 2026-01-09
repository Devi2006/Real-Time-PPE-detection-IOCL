"""Detection schema and operations"""

from database.db import db
from datetime import datetime, timedelta
from bson import ObjectId

class Detection:
    """Detection model for logging PPE detections"""
    
    @staticmethod
    def create(user_id, detections, frame_data=None, is_compliant=True, missing_ppe=None):
        """
        Create a new detection log
        
        Args:
            user_id: User ID or session ID
            detections: List of detection dicts
            frame_data: Base64 encoded frame (optional)
            is_compliant: Compliance status
            missing_ppe: List of missing PPE items
            
        Returns:
            ObjectId: Inserted detection ID
        """
        try:
            detection_doc = {
                'user_id': user_id,
                'detections': detections,
                'frame_data': frame_data,
                'is_compliant': is_compliant,
                'missing_ppe': missing_ppe or [],
                'timestamp': datetime.utcnow(),
                'detection_count': len(detections)
            }
            
            result = db.detections.insert_one(detection_doc)
            return result.inserted_id
            
        except Exception as e:
            print(f"Detection creation error: {str(e)}")
            return None
    
    @staticmethod
    def get_latest(user_id=None, limit=10):
        """
        Get latest detections
        
        Args:
            user_id: Filter by user ID (optional)
            limit: Number of records to return
            
        Returns:
            list: Detection documents
        """
        try:
            query = {}
            if user_id:
                query['user_id'] = user_id
            
            detections = db.detections.find(query).sort('timestamp', -1).limit(limit)
            return list(detections)
            
        except Exception as e:
            print(f"Get detections error: {str(e)}")
            return []
    
    @staticmethod
    def get_by_id(detection_id):
        """Get detection by ID"""
        try:
            if isinstance(detection_id, str):
                detection_id = ObjectId(detection_id)
            return db.detections.find_one({'_id': detection_id})
        except Exception as e:
            print(f"Get detection error: {str(e)}")
            return None
    
    @staticmethod
    def get_violations(start_date, end_date, user_id=None):
        """
        Get compliance violations in date range
        
        Args:
            start_date: Start datetime
            end_date: End datetime
            user_id: Filter by user (optional)
            
        Returns:
            list: Violation records
        """
        try:
            query = {
                'is_compliant': False,
                'timestamp': {'$gte': start_date, '$lte': end_date}
            }
            
            if user_id:
                query['user_id'] = user_id
            
            violations = db.detections.find(query).sort('timestamp', -1)
            return list(violations)
            
        except Exception as e:
            print(f"Get violations error: {str(e)}")
            return []
    
    @staticmethod
    def get_statistics(user_id=None):
        """
        Get detection statistics
        
        Args:
            user_id: Filter by user (optional)
            
        Returns:
            dict: Statistics
        """
        try:
            query = {}
            if user_id:
                query['user_id'] = user_id
            
            total_detections = db.detections.count_documents(query)
            
            compliant_query = {**query, 'is_compliant': True}
            compliant_count = db.detections.count_documents(compliant_query)
            
            violation_query = {**query, 'is_compliant': False}
            violation_count = db.detections.count_documents(violation_query)
            
            # Get most common violations
            pipeline = [
                {'$match': violation_query},
                {'$unwind': '$missing_ppe'},
                {'$group': {
                    '_id': '$missing_ppe',
                    'count': {'$sum': 1}
                }},
                {'$sort': {'count': -1}},
                {'$limit': 5}
            ]
            
            common_violations = list(db.detections.aggregate(pipeline))
            
            return {
                'total_detections': total_detections,
                'compliant_count': compliant_count,
                'violation_count': violation_count,
                'compliance_rate': (compliant_count / total_detections * 100) if total_detections > 0 else 0,
                'common_violations': common_violations
            }
            
        except Exception as e:
            print(f"Statistics error: {str(e)}")
            return {
                'total_detections': 0,
                'compliant_count': 0,
                'violation_count': 0,
                'compliance_rate': 0,
                'common_violations': []
            }
    
    @staticmethod
    def delete_old_detections(days=30):
        """
        Delete detections older than specified days
        
        Args:
            days: Age threshold in days
            
        Returns:
            int: Number of deleted records
        """
        try:
            cutoff_date = datetime.utcnow() - timedelta(days=days)
            result = db.detections.delete_many({'timestamp': {'$lt': cutoff_date}})
            return result.deleted_count
            
        except Exception as e:
            print(f"Delete old detections error: {str(e)}")
            return 0