"""
Category Tool - Consolidated Base and Generic Tool Classes.

Provides:
- BaseCategoryTool: Abstract base class for all category tools.
- GenericCategoryTool: A generic implementation that can be instantiated for any category.

This module consolidates the previous `backend/tools/` directory into a single file.
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, List
from backend.knowledge_base import get_knowledge_base


class BaseCategoryTool(ABC):
    """
    Abstract base class for item code category tools.
    
    Each category tool leverages the knowledge base for format rules retrieval
    via RAG, and provides curated examples to help the LLM understand patterns.
    """
    
    def __init__(self):
        self.kb = get_knowledge_base()
    
    @property
    @abstractmethod
    def name(self) -> str:
        """Tool name for LangGraph."""
        pass
    
    @property
    @abstractmethod
    def description(self) -> str:
        """Tool description explaining what this tool handles."""
        pass
    
    @property
    @abstractmethod
    def section_name(self) -> str:
        """Knowledge base section name to retrieve."""
        pass
    
    def get_format_rules(self) -> str:
        """
        Retrieve format rules from the knowledge base document via RAG.
        
        This is the default implementation that fetches format rules
        dynamically from the Item Code Guide document based on section_name.
        
        Subclasses can override this to provide additional context if needed.
        
        Returns:
            Format rules string from the document, or empty string if not found.
        """
        return self.kb.get_format_rules_for_category(self.section_name)
    
    @abstractmethod
    def get_examples(self) -> list:
        """Return example item codes and descriptions."""
        pass
    
    def get_section_content(self) -> str:
        """Retrieve section content from knowledge base."""
        return self.kb.get_section(self.section_name)
    
    def invoke(self, product_description: str) -> Dict[str, Any]:
        """
        Process a product description and return format guidance.
        
        Args:
            product_description: Natural language description of the product
            
        Returns:
            Dictionary with format rules, examples, and section content
        """
        format_rules = self.get_format_rules()
        section_content = self.get_section_content()
        
        # If format_rules is empty, use section_content as fallback
        if not format_rules and section_content:
            format_rules = section_content
        
        return {
            "tool_name": self.name,
            "format_rules": format_rules,
            "examples": self.get_examples(),
            "section_content": section_content,
            "product_description": product_description,
        }


class GenericCategoryTool(BaseCategoryTool):
    """
    A generic tool that can be instantiated for any category.
    It relies entirely on the Knowledge Base for rules and content.
    """
    
    def __init__(self, name: str, section_name: str, description: str = ""):
        self._name = name
        self._section_name = section_name
        self._description = description or f"Tool for retrieving format rules and guidance for {name}."
        # Initialize parent which sets up self.kb
        super().__init__()

    @property
    def name(self) -> str:
        return self._name

    @property
    def description(self) -> str:
        return self._description

    @property
    def section_name(self) -> str:
        return self._section_name

    def get_examples(self) -> List[str]:
        """
        Generic tool doesn't have hardcoded examples. 
         Ideally these would be extracted from the KB too.
        """
        return []
