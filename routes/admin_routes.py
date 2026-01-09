from flask import Blueprint, jsonify, request, session
from database.user_schema import User
from database.detection_schema import Detection
from services.log_service import log_service
from routes.auth_routes import login_required, role_required
from datetime import datetime, timedelta

admin_bp = Blueprint('admin', __name__)

@admin_bp.route('/users', methods=['GET'])
@role_required('admin')
def get_all_users():
    """Get all users (admin only)"""
    try:
        users = User.get_all_users()
        
        # Convert ObjectId to string
        for user in users:
            user['_id'] = str(user['_id'])
            if user.get('created_at'):
                user['created_at'] = user['created_at'].isoformat()
            if user.get('last_login'):
                user['last_login'] = user['last_login'].isoformat()
        
        return jsonify({
            'users': users,
            'count': len(users)
        }), 200
        
    except Exception as e:
        log_service.log_error("Get users error", e)
        return jsonify({'error': str(e)}), 500

@admin_bp.route('/users/<user_id>', methods=['PUT'])
@role_required('admin')
def update_user(user_id):
    """Update user information"""
    try:
        data = request.get_json()
        
        # Don't allow password update through this endpoint
        if 'password' in data:
            del data['password']
        
        if User.update_user(user_id, data):
            log_service.log_user_action(session['user_id'], 'user_updated', user_id)
            return jsonify({'message': 'User updated successfully'}), 200
        else:
            return jsonify({'error': 'Update failed'}), 500
            
    except Exception as e:
        log_service.log_error("Update user error", e)
        return jsonify({'error': str(e)}), 500

@admin_bp.route('/users/<user_id>', methods=['DELETE'])
@role_required('admin')
def delete_user(user_id):
    """Delete (deactivate) user"""
    try:
        if User.delete_user(user_id):
            log_service.log_user_action(session['user_id'], 'user_deleted', user_id)
            return jsonify({'message': 'User deleted successfully'}), 200
        else:
            return jsonify({'error': 'Delete failed'}), 500
            
    except Exception as e:
        log_service.log_error("Delete user error", e)
        return jsonify({'error': str(e)}), 500

@admin_bp.route('/dashboard_stats', methods=['GET'])
@role_required('admin')
def dashboard_stats():
    """Get comprehensive dashboard statistics"""
    try:
        # User statistics
        all_users = User.get_all_users()
        user_stats = {
            'total_users': len(all_users),
            'active_users': sum(1 for u in all_users if u.get('is_active', True)),
            'by_role': {}
        }
        
        for user in all_users:
            role = user.get('role', 'user')
            user_stats['by_role'][role] = user_stats['by_role'].get(role, 0) + 1
        
        # Detection statistics
        detection_stats = Detection.get_statistics()
        
        # Recent violations
        recent_violations = Detection.get_violations(
            start_date=datetime.utcnow() - timedelta(days=7),
            end_date=datetime.utcnow()
        )
        
        return jsonify({
            'users': user_stats,
            'detections': detection_stats,
            'recent_violations': len(recent_violations)
        }), 200
        
    except Exception as e:
        log_service.log_error("Dashboard stats error", e)
        return jsonify({'error': str(e)}), 500

@admin_bp.route('/cleanup_old_data', methods=['POST'])
@role_required('admin')
def cleanup_old_data():
    """Delete old detection data"""
    try:
        days = request.get_json().get('days', 30)
        
        deleted_count = Detection.delete_old_detections(days=days)
        
        log_service.log_user_action(
            session['user_id'], 
            'data_cleanup', 
            f'Deleted {deleted_count} records older than {days} days'
        )
        
        return jsonify({
            'message': f'Deleted {deleted_count} old records',
            'deleted_count': deleted_count
        }), 200
        
    except Exception as e:
        log_service.log_error("Cleanup error", e)
        return jsonify({'error': str(e)}), 500

@admin_bp.route('/system_logs', methods=['GET'])
@role_required('admin')
def system_logs():
    """Get system logs"""
    try:
        import os
        from config import Config
        
        log_file = os.path.join(Config.LOG_FOLDER, 'system.log')
        
        if not os.path.exists(log_file):
            return jsonify({'logs': [], 'message': 'No logs found'}), 200
        
        # Read last N lines
        lines = request.args.get('lines', 100, type=int)
        
        with open(log_file, 'r') as f:
            all_lines = f.readlines()
            recent_logs = all_lines[-lines:]
        
        return jsonify({
            'logs': recent_logs,
            'total_lines': len(all_lines)
        }), 200
        
    except Exception as e:
        log_service.log_error("System logs error", e)
        return jsonify({'error': str(e)}), 500