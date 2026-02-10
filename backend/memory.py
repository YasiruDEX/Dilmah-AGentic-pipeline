
import csv
import os
from typing import Optional, Dict

DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
MEMORY_FILE = os.path.join(DATA_DIR, "memory.csv")

class MemoryAgent:
    def __init__(self):
        self.memory: Dict[str, str] = {}
        self.load_memory()
    
    def _normalize(self, text: str) -> str:
        """Normalize description for consistent matching."""
        return text.strip().lower()

    def load_memory(self):
        """Load memory from CSV file."""
        if not os.path.exists(MEMORY_FILE):
            return
            
        try:
            with open(MEMORY_FILE, 'r', newline='', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    if row.get('description') and row.get('item_code'):
                        key = self._normalize(row['description'])
                        self.memory[key] = row['item_code'].strip()
        except Exception as e:
            print(f"Error loading memory: {e}")

    def find_match(self, description: str) -> Optional[str]:
        """Find exact match in memory."""
        key = self._normalize(description)
        return self.memory.get(key)

    def add_match(self, item_code: str, description: str) -> bool:
        """Add new confirmed match to memory and save to file."""
        key = self._normalize(description)
        
        # Update in-memory
        self.memory[key] = item_code.strip()
        
        # Append to file
        try:
            file_exists = os.path.exists(MEMORY_FILE)
            with open(MEMORY_FILE, 'a', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                if not file_exists:
                    writer.writerow(['item_code', 'description'])
                
                # We save original description case (or normalized? User input usually better preserved)
                # But CSV format in user request had description in CAPS. 
                # We'll save the raw description passed in.
                writer.writerow([item_code, description])
            return True
        except Exception as e:
            print(f"Error saving to memory: {e}")
            return False

# Singleton instance
_memory_agent = None

def get_memory_agent() -> MemoryAgent:
    global _memory_agent
    if _memory_agent is None:
        _memory_agent = MemoryAgent()
    return _memory_agent
