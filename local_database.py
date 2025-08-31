import os
import json
from pathlib import Path

class LocalDatabase:
    """Local database using JSON files."""
    
    def __init__(self):
        self.data_dir = Path("data")
        self.data_dir.mkdir(exist_ok=True)
    
    def get_collection(self, collection_name):
        """Get a collection (JSON file)."""
        filepath = self.data_dir / f"{collection_name}.json"
        if filepath.exists():
            with open(filepath, 'r', encoding='utf-8') as f:
                return json.load(f)
        return []
    
    def save_collection(self, collection_name, data):
        """Save data to a collection (JSON file)."""
        filepath = self.data_dir / f"{collection_name}.json"
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
    
    def insert_one(self, collection_name, document):
        """Insert one document into a collection."""
        data = self.get_collection(collection_name)
        data.append(document)
        self.save_collection(collection_name, data)
        return document
    
    def find(self, collection_name, query=None):
        """Find documents in a collection."""
        data = self.get_collection(collection_name)
        if query is None:
            return data
        
        # Simple query matching
        results = []
        for doc in data:
            match = True
            for key, value in query.items():
                if key not in doc or doc[key] != value:
                    match = False
                    break
            if match:
                results.append(doc)
        return results
    
    def find_one(self, collection_name, query=None):
        """Find one document in a collection."""
        results = self.find(collection_name, query)
        return results[0] if results else None
    
    def update_one(self, collection_name, query, update):
        """Update one document in a collection."""
        data = self.get_collection(collection_name)
        for i, doc in enumerate(data):
            match = True
            for key, value in query.items():
                if key not in doc or doc[key] != value:
                    match = False
                    break
            if match:
                data[i].update(update)
                self.save_collection(collection_name, data)
                return True
        return False
    
    def delete_one(self, collection_name, query):
        """Delete one document from a collection."""
        data = self.get_collection(collection_name)
        for i, doc in enumerate(data):
            match = True
            for key, value in query.items():
                if key not in doc or doc[key] != value:
                    match = False
                    break
            if match:
                del data[i]
                self.save_collection(collection_name, data)
                return True
        return False

# Global database instance
db = LocalDatabase()
