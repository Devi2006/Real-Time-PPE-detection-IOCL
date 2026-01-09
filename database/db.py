from pymongo import MongoClient, ASCENDING, DESCENDING
from pymongo.errors import ConnectionFailure
from config import Config
import time

class Database:
    """MongoDB database connection and operations"""
    
    _instance = None
    _client = None
    _db = None
    
    def __new__(cls):
        """Singleton pattern to ensure one database connection"""
        if cls._instance is None:
            cls._instance = super(Database, cls).__new__(cls)
            cls._instance._connect()
        return cls._instance
    
    def _connect(self):
        """Establish MongoDB connection"""
        try:
            self._client = MongoClient(
                Config.MONGO_URI,
                serverSelectionTimeoutMS=5000,
                connectTimeoutMS=10000
            )
            
            # Test connection
            self._client.admin.command('ping')
            
            self._db = self._client[Config.DB_NAME]
            self._create_indexes()
            
            print(f"✓ Connected to MongoDB: {Config.DB_NAME}")
        except ConnectionFailure as e:
            print(f"✗ MongoDB connection failed: {str(e)}")
            raise
    
    def _create_indexes(self):
        """Create necessary indexes for performance"""
        try:
            # Users collection indexes
            self._db.users.create_index([("email", ASCENDING)], unique=True)
            self._db.users.create_index([("username", ASCENDING)], unique=True)
            
            # Detections collection indexes
            self._db.detections.create_index([("timestamp", DESCENDING)])
            self._db.detections.create_index([("user_id", ASCENDING)])
            self._db.detections.create_index([("is_compliant", ASCENDING)])
            
            print("✓ Database indexes created")
        except Exception as e:
            print(f"⚠ Index creation warning: {str(e)}")
    
    @property
    def users(self):
        """Access users collection"""
        return self._db.users
    
    @property
    def detections(self):
        """Access detections collection"""
        return self._db.detections
    
    @property
    def alerts(self):
        """Access alerts collection"""
        return self._db.alerts
    
    def close(self):
        """Close database connection"""
        if self._client:
            self._client.close()
            print("✓ MongoDB connection closed")

# Create global database instance
db = Database()