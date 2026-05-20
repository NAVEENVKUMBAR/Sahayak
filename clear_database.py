import pymongo

try:
    # Connect to MongoDB
    client = pymongo.MongoClient('mongodb://localhost:27017/')
    db = client['sahayak_db']
    
    print("Connected to MongoDB successfully!")
    
    # List all collections
    collections = db.list_collection_names()
    print(f"Found collections: {collections}")
    
    # Clear all collections
    for collection_name in collections:
        result = db[collection_name].delete_many({})
        print(f"Cleared {result.deleted_count} documents from {collection_name}")
    
    print("All data cleared successfully!")
    
except Exception as e:
    print(f"Error clearing database: {e}")
finally:
    if 'client' in locals():
        client.close()