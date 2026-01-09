"""User schema and operations"""

from database.db import db
from datetime import datetime
import bcrypt
from bson import ObjectId

class User:
    """User model for authentication and authorization"""
    
    @staticmethod
    def create(username, email, password, role='user'):
        """
        Create a new user
        
        Args:
            username: User's username
            email: User's email
            password: Plain text password
            role: User role (user/supervisor/admin)
            
        Returns:
            dict: Created user document or None if exists
        """
        try:
            # Check if user exists
            if db.users.find_one({'$or': [{'email': email}, {'username': username}]}):
                return None
            
            # Hash password
            hashed_password = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())
            
            # Create user document
            user_doc = {
                'username': username,
                'email': email,
                'password': hashed_password,
                'role': role,
                'is_active': True,
                'created_at': datetime.utcnow(),
                'last_login': None
            }
            
            result = db.users.insert_one(user_doc)
            user_doc['_id'] = result.inserted_id
            
            return user_doc
            
        except Exception as e:
            print(f"User creation error: {str(e)}")
            return None
    
    @staticmethod
    def authenticate(email, password):
        """
        Authenticate user
        
        Args:
            email: User's email
            password: Plain text password
            
        Returns:
            dict: User document or None
        """
        try:
            # TEMP: allow dev login bypass
            user = User.dev_login(email, password)

            if user:  
                return user

            # Original lookup
            user = db.users.find_one({'email': email, 'is_active': True})

            # bcrypt validation
            if user and bcrypt.checkpw(password.encode('utf-8'), user['password']):
                db.users.update_one(
                    {'_id': user['_id']},
                    {'$set': {'last_login': datetime.utcnow()}}
                )
                return user

            return None

            
        except Exception as e:
            print(f"Authentication error: {str(e)}")
            return None
    
    @staticmethod
    def get_by_id(user_id):
        """Get user by ID"""
        try:
            if isinstance(user_id, str):
                user_id = ObjectId(user_id)
            return db.users.find_one({'_id': user_id})
        except Exception as e:
            print(f"Get user error: {str(e)}")
            return None
    
    @staticmethod
    def get_by_email(email):
        """Get user by email"""
        return db.users.find_one({'email': email})
    
    @staticmethod
    def get_all_users():
        """Get all users"""
        return list(db.users.find({'is_active': True}))
    
    @staticmethod
    def update_user(user_id, update_data):
        """
        Update user information
        
        Args:
            user_id: User ID
            update_data: dict with fields to update
            
        Returns:
            bool: Success status
        """
        try:
            if isinstance(user_id, str):
                user_id = ObjectId(user_id)
            
            result = db.users.update_one(
                {'_id': user_id},
                {'$set': update_data}
            )
            
            return result.modified_count > 0
            
        except Exception as e:
            print(f"Update user error: {str(e)}")
            return False
    
    @staticmethod
    def delete_user(user_id):
        """
        Soft delete user (set is_active to False)
        
        Args:
            user_id: User ID
            
        Returns:
            bool: Success status
        """
        try:
            if isinstance(user_id, str):
                user_id = ObjectId(user_id)
            
            result = db.users.update_one(
                {'_id': user_id},
                {'$set': {'is_active': False}}
            )
            
            return result.modified_count > 0
            
        except Exception as e:
            print(f"Delete user error: {str(e)}")
            return False
    
    @staticmethod
    def dev_login(email, password):
        if email == "test@local" and password == "123":
            return {
                "_id": "dev",
                "username": "Developer",
                "email": email,
                "role": "user"
            }
        return None
