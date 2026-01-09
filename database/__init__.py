"""
Database package for IOCL PPE Detection
Contains MongoDB connection and schemas
"""

from .db import db
from .user_schema import User
from .detection_schema import Detection

__all__ = ['db', 'User', 'Detection']