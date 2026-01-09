from flask import Blueprint, render_template, session, redirect, url_for
from functools import wraps

page_bp = Blueprint('pages', __name__)

def login_required_page(f):
    """Decorator to require login for page routes"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('pages.auth_page'))
        return f(*args, **kwargs)
    return decorated_function

@page_bp.route('/')
def landing():
    """Landing page"""
    return render_template('landing.html')

@page_bp.route('/ppe_monitor')
def ppe_monitor():
    """PPE monitoring page - accessible WITHOUT login from landing page"""
    # This page works without authentication
    username = session.get('username', 'Guest')
    user_id = session.get('user_id', None)
    
    return render_template('ppe_monitor.html',
                         username=username,
                         user_id=user_id)

@page_bp.route('/auth')
def auth_page():
    """Authentication page"""
    # Redirect if already logged in based on role
    if 'user_id' in session:
        role = session.get('role', 'user')
        return redirect(url_for('pages.control_room'))
    
    return render_template('auth.html')

#@page_bp.route('/control-room')
#@login_required_page
#def control_room():
    #"""Control room dashboard - requires login"""
    #if 'user_id' not in session:
    #    return redirect(url_for('pages.auth_page'))
    
    #return render_template('control_room.html', 
                         #username=session.get('username'),
                         #role=session.get('role'),
                         #user_id=session.get('user_id'))

#@page_bp.route('/supervisor')
#@login_required_page
#def supervisor_page():
    #"""Supervisor dashboard - requires supervisor or admin login"""
    #if session.get('role') not in ['supervisor', 'admin']:
        #return redirect(url_for('pages.control_room'))
    
    #return render_template('supervisor.html',
                         #username=session.get('username'),
                         #role=session.get('role'),
                         #user_id=session.get('user_id'))

#@page_bp.route('/admin')
#@login_required_page
#def admin_page():
    #"""Admin dashboard - requires admin login"""
    #if session.get('role') != 'admin':
        #return redirect(url_for('pages.control_room'))
    
    #return render_template('admin.html',
                         #username=session.get('username'),
                         #role=session.get('role'),
                         #user_id=session.get('user_id'))