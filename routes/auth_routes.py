from flask import Blueprint, request, jsonify, session, redirect, url_for
from database.user_schema import User
from services.log_service import log_service
from functools import wraps

auth_bp = Blueprint('auth', __name__)

def login_required(f):
    """Decorator to require login"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return jsonify({'error': 'Authentication required'}), 401
        return f(*args, **kwargs)
    return decorated_function

def role_required(role):
    """Decorator to require specific role"""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if 'user_id' not in session:
                return jsonify({'error': 'Authentication required'}), 401
            
            user = User.get_by_id(session['user_id'])
            if not user or user['role'] != role:
                return jsonify({'error': 'Insufficient permissions'}), 403
            
            return f(*args, **kwargs)
        return decorated_function
    return decorator

@auth_bp.route('/register', methods=['POST'])
def register():
    """Register new user"""
    try:
        data = request.get_json()
        
        username = data.get('username')
        email = data.get('email')
        password = data.get('password')
        role = data.get('role', 'user')
        
        # Validate input
        if not all([username, email, password]):
            return jsonify({'error': 'Missing required fields'}), 400
        
        # Create user
        user = User.create(username, email, password, role)
        
        if user:
            log_service.log_info(f"New user registered: {email}")
            return jsonify({
                'message': 'User registered successfully',
                'user_id': str(user['_id'])
            }), 201
        else:
            return jsonify({'error': 'User already exists'}), 400
            
    except Exception as e:
        log_service.log_error("Registration error", e)
        return jsonify({'error': 'Registration failed'}), 500

@auth_bp.route('/login', methods=['POST'])
def login():
    """Login user"""
    try:
        data = request.get_json()
        
        email = data.get('email')
        password = data.get('password')
        
        if not all([email, password]):
            return jsonify({'error': 'Missing credentials'}), 400
        
        # Authenticate
        user = User.authenticate(email, password)
        
        if user:
            # Create session
            session['user_id'] = str(user['_id'])
            session['username'] = user['username']
            session['role'] = user['role']
            
            log_service.log_user_action(session['user_id'], 'login')
            
            return redirect('/ppe_monitor')
        else:
            return jsonify({'error': 'Invalid credentials'}), 401
            
    except Exception as e:
        log_service.log_error("Login error", e)
        return jsonify({'error': 'Login failed'}), 500

@auth_bp.route('/logout', methods=['POST'])
@login_required
def logout():
    """Logout user"""
    user_id = session.get('user_id')
    session.clear()
    
    log_service.log_user_action(user_id, 'logout')
    
    return jsonify({'message': 'Logout successful'}), 200

@auth_bp.route('/check', methods=['GET'])
def check_auth():
    """Check if user is authenticated"""
    if 'user_id' in session:
        return jsonify({
            'authenticated': True,
            'user': {
                'id': session['user_id'],
                'username': session['username'],
                'role': session['role']
            }
        }), 200
    else:
        return jsonify({'authenticated': False}), 200

@auth_bp.route('/change-password', methods=['POST'])
@login_required
def change_password():
    """Change user password"""
    try:
        data = request.get_json()
        old_password = data.get('old_password')
        new_password = data.get('new_password')
        
        if not all([old_password, new_password]):
            return jsonify({'error': 'Missing password fields'}), 400
        
        user = User.get_by_id(session['user_id'])
        
        # Verify old password
        if not User.authenticate(user['email'], old_password):
            return jsonify({'error': 'Incorrect current password'}), 401
        
        # Update password
        import bcrypt
        hashed = bcrypt.hashpw(new_password.encode('utf-8'), bcrypt.gensalt())
        
        if User.update_user(user['_id'], {'password': hashed}):
            log_service.log_user_action(session['user_id'], 'password_changed')
            return jsonify({'message': 'Password changed successfully'}), 200
        else:
            return jsonify({'error': 'Password update failed'}), 500
            
    except Exception as e:
        log_service.log_error("Password change error", e)
        return jsonify({'error': 'Password change failed'}), 500