"""
Knowledge Base Module - Dynamic document parsing and section extraction for RAG.

This module handles:
1. Parsing multiple DOCX guide files from the "guides" directory
2. Caching parsed content with file modification detection
3. Mapping categories to specific guide files
4. Section retrieval by category name for RAG-based tool processing
"""

import os
import hashlib
from typing import Dict, Optional, List
from pathlib import Path
import docx
import numpy as np
from langchain_google_genai import GoogleGenerativeAIEmbeddings

class KnowledgeBase:
    # Mapping tool category names to specific guide filenames
    CATEGORY_TO_FILENAME = {
        "oem_spare_parts": "OEM_spare_parts.docx",
        "branded_products": "Branded_products.docx", # Note matches existing filename typo
        "bearings": "Bearings.docx",
        "belts": "Belts.docx",
        "power_transmission": "Power Transmission.docx",
        "seals": "Engineering Seals.docx",
        "tool_spares": "Tool Spares.docx",
        "building_fixtures": "Building Fixtures.docx",
        "electrical": "Emergency Switches : Isolators : Switch Disconnectors.docx",
        "lights": "Lights.docx",
        "power_distribution": "Power Distribution & Protection.docx",
        "control_automation": "Control & Automation .docx", 
        "materials": "ENG MATERIAL.docx",
        # "electronic_components": No specific file found, will fall back or use mapping if located
        "miscellaneous": "MISCELLANEOUS MATERIAL .docx",
    }

    # Additional keywords for fallback search only (if needed)
    SECTION_KEYWORDS = {
         "electronic_components": ["ELECTRONIC COMPONENT", "RESISTOR", "CAPACITOR", "INDUCTOR", "DIODE", "TRANSISTOR", "IC"],
    }

    # Reference files for general instructions
    REFER_FILES = {
        "instructions": "Refer/Instructions.docx",
        "material_codes": "Refer/Annex I  Material Short Codes.docx",
        "process": "Refer/Item Code Creation Process.docx",
    }
    
    def __init__(self, guides_dir: str):
        """
        Initialize knowledge base with path to guides directory.
        
        Args:
            guides_dir: Path to the directory containing DOCX guide files
        """
        self.guides_dir = Path(guides_dir)
        self._sections: Dict[str, str] = {}
        self._file_hashes: Dict[str, str] = {}
        self._last_modified: Dict[str, float] = {}
        self._category_embeddings: Dict[str, np.ndarray] = {}
        self._embedding_model = None
        
        # Load all known guides
        self._load_all_guides()
        # Pre-compute embeddings for categories
        self._generate_category_embeddings()

    def _get_embedding_model(self):
        """Lazy load embedding model."""
        if not self._embedding_model:
            api_key = os.getenv("GOOGLE_API_KEY")
            if not api_key:
                # Fallback to loading from .env if not set (e.g. running script directly)
                from dotenv import load_dotenv
                load_dotenv()
                api_key = os.getenv("GOOGLE_API_KEY")
                
            if not api_key:
                print("Warning: GOOGLE_API_KEY not found. RAG features will be disabled.")
                return None
                
            self._embedding_model = GoogleGenerativeAIEmbeddings(
                model="models/gemini-embedding-001",
                google_api_key=api_key
            )
        return self._embedding_model

    def _generate_category_embeddings(self) -> None:
        """Generate/Cache embeddings for each category based on guide content."""
        model = self._get_embedding_model()
        if not model:
            return

        print("Generating category embeddings...")
        summaries = self.get_category_summary()
        
        for category, summary in summaries.items():
            try:
                # Use the summary (first 300 chars) + category name as the representative text
                # We could use more content, but keeping it concise helps with broad classification
                text_to_embed = f"Category: {category}\n{summary}"
                vector = model.embed_query(text_to_embed)
                self._category_embeddings[category] = np.array(vector)
            except Exception as e:
                print(f"Failed to embed category {category}: {e}")
        print(f"Generated embeddings for {len(self._category_embeddings)} categories.")

    # ... (existing methods _get_file_hash to _load_all_guides) ...

    def find_best_category(self, query: str) -> Optional[str]:
        """
        Find the most relevant category for a query using cosine similarity.
        """
        model = self._get_embedding_model()
        if not model or not self._category_embeddings:
            return None
            
        try:
            query_embedding = np.array(model.embed_query(query))
            
            best_category = None
            best_score = -1.0
            
            for category, category_embedding in self._category_embeddings.items():
                # Cosine similarity: (A . B) / (||A|| * ||B||)
                # Embeddings from Gemini are usually normalized, but we'll calculate widely
                dot_product = np.dot(query_embedding, category_embedding)
                norm_a = np.linalg.norm(query_embedding)
                norm_b = np.linalg.norm(category_embedding)
                
                similarity = dot_product / (norm_a * norm_b) if norm_a > 0 and norm_b > 0 else 0
                
                if similarity > best_score:
                    best_score = similarity
                    best_category = category
            
            print(f"RAG Best Match: {best_category} (Score: {best_score:.4f})")
            
            if best_category:
                summaries = self.get_category_summary()
                source_content = summaries.get(best_category, "No summary available.")
                print(f"RAG Match Source Content:\n{source_content[:500]}...\n")
                
            return best_category
            
        except Exception as e:
            print(f"Error in RAG search: {e}")
            return None

    # ... (rest of methods) ...
    
    def _get_file_hash(self, path: Path) -> str:
        """Calculate MD5 hash of the file for change detection."""
        with open(path, "rb") as f:
            return hashlib.md5(f.read()).hexdigest()

    def _get_guide_path(self, filename: str) -> Optional[Path]:
        """Get full path for a guide filename, handling potential path issues."""
        path = self.guides_dir / filename
        if path.exists():
            return path
        return None

    def _check_file_reload_needed(self, category: str, filename: str) -> bool:
        """Check if a specific guide file needs reloading."""
        path = self._get_guide_path(filename)
        if not path:
            return False
            
        current_modified = os.path.getmtime(path)
        last_mod = self._last_modified.get(category)
        
        if last_mod is None or current_modified > last_mod:
            current_hash = self._get_file_hash(path)
            if current_hash != self._file_hashes.get(category):
                return True
        return False

    def _read_docx(self, path: Path) -> str:
        """Read text content from a DOCX file, including tables."""
        try:
            doc = docx.Document(path)
            full_text = []
            
            # Read paragraphs
            for para in doc.paragraphs:
                if para.text.strip():
                    full_text.append(para.text)
            
            # Read tables (appended after paragraphs for now)
            # Note: Preserving exact order requires iterating XML elements, but this suffices for retrieval context.
            if doc.tables:
                full_text.append("\n--- TABLES DATA ---\n")
                for table in doc.tables:
                    for row in table.rows:
                        # Join cells with ' | ' to represent columns
                        row_text = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                        if row_text:
                            full_text.append(" | ".join(row_text))
                    full_text.append("") # Blank line between tables
                    
            return '\n'.join(full_text)
        except Exception as e:
            print(f"Error reading {path}: {e}")
            return ""

    def _load_guide_for_category(self, category: str) -> None:
        """Load specific guide file for a category."""
        filename = self.CATEGORY_TO_FILENAME.get(category)
        if not filename:
            return

        path = self._get_guide_path(filename)
        if path:
            content = self._read_docx(path)
            self._sections[category] = content
            self._file_hashes[category] = self._get_file_hash(path)
            self._last_modified[category] = os.path.getmtime(path)
        else:
            print(f"Guide file not found for {category}: {filename}")

    def _load_all_guides(self) -> None:
        """Load all mapped guide files."""
        for category in self.CATEGORY_TO_FILENAME:
            self._load_guide_for_category(category)

    def get_source_file(self, category: str) -> str:
        """Get the filename associated with a category."""
        return self.CATEGORY_TO_FILENAME.get(category, "Unknown")
        
    def get_section(self, section_name: str) -> str:
        """
        Retrieve content for a specific category (section).
        Checks for file updates before returning.
        """
        filename = self.CATEGORY_TO_FILENAME.get(section_name)
        if filename:
             if self._check_file_reload_needed(section_name, filename):
                 self._load_guide_for_category(section_name)
        
        return self._sections.get(section_name, "")
    
    def get_format_rules_for_category(self, category: str) -> str:
        """
        Get format rules (content) for a specific category.
        """
        return self.get_section(category)

    def get_category_summary(self) -> Dict[str, str]:
        """
        Get a brief summary of each category for classification purposes.
        Returns first 300 chars of each guide file.
        """
        # Ensure all are fresh
        for category, filename in self.CATEGORY_TO_FILENAME.items():
            if self._check_file_reload_needed(category, filename):
                self._load_guide_for_category(category)
                
        summaries = {}
        for category, content in self._sections.items():
            if content:
                summary = content[:300].replace('\n', ' ').strip()
                summaries[category] = summary
        return summaries

    def get_all_sections(self) -> Dict[str, str]:
        """Get all loaded guide contents."""
        # Refresh all if needed
        for category, filename in self.CATEGORY_TO_FILENAME.items():
             if self._check_file_reload_needed(category, filename):
                 self._load_guide_for_category(category)
        return self._sections.copy()
    
    def search(self, query: str, max_results: int = 5) -> str:
        """Search across all guide files."""
        query_upper = query.upper()
        results = []
        
        # Ensure freshness
        self.get_all_sections()
        
        for category, content in self._sections.items():
            if query_upper in content.upper():
                lines = content.split('\n')
                for i, line in enumerate(lines):
                    if query_upper in line.upper():
                        start = max(0, i - 5)
                        end = min(len(lines), i + 6)
                        context = '\n'.join(lines[start:end])
                        results.append(f"[{category}]\n{context}")
                        if len(results) >= max_results:
                            break
            if len(results) >= max_results:
                break
                
        return '\n\n---\n\n'.join(results) if results else ""

    def get_refer_content(self) -> str:
        """
        Get the combined content of the main instruction files.
        """
        content_parts = []
        
        # Load instructions
        path = self._get_guide_path(self.REFER_FILES["instructions"])
        if path:
            content_parts.append(f"=== MAIN INSTRUCTIONS ===\n{self._read_docx(path)}")
            
        # Load material codes
        path = self._get_guide_path(self.REFER_FILES["material_codes"])
        if path:
            content_parts.append(f"=== MATERIAL SHORT CODES ===\n{self._read_docx(path)}")
            
        return "\n\n".join(content_parts)


# Singleton instance
_knowledge_base: Optional[KnowledgeBase] = None


def get_knowledge_base(guides_dir: Optional[str] = None) -> KnowledgeBase:
    """
    Get or create the knowledge base singleton.
    """
    global _knowledge_base
    
    if guides_dir is None:
        # Default path relative to project root
        guides_dir = Path(__file__).parent.parent / "guides"
    
    if _knowledge_base is None:
        _knowledge_base = KnowledgeBase(guides_dir)
    
    return _knowledge_base
