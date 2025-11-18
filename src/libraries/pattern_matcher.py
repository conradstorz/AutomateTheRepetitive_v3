#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Pattern Matcher for File Processing

Provides pattern matching utilities for the AutomateTheRepetitive framework.
Currently a simple implementation that can be extended as needed.
"""

from pathlib import Path
from typing import List, Optional, Dict, Any
import re
import fnmatch
from loguru import logger


class PatternMatcher:
    """
    Pattern matching utility for files and text.
    
    This class provides various pattern matching capabilities including
    filename patterns, regex matching, and glob-style wildcards.
    """
    
    def __init__(self, patterns: List[str] = None):
        """
        Initialize pattern matcher.
        
        Args:
            patterns: List of patterns to match against
        """
        self.patterns = patterns or []
        self._compiled_regex = {}
    
    def add_pattern(self, pattern: str):
        """Add a pattern to the matcher."""
        if pattern not in self.patterns:
            self.patterns.append(pattern)
    
    def remove_pattern(self, pattern: str):
        """Remove a pattern from the matcher."""
        if pattern in self.patterns:
            self.patterns.remove(pattern)
            # Clear cached regex if it exists
            if pattern in self._compiled_regex:
                del self._compiled_regex[pattern]
    
    def matches_filename(self, filename: str) -> bool:
        """
        Check if filename matches any of the configured patterns using glob-style matching.
        
        Args:
            filename: Filename to check
            
        Returns:
            True if filename matches any pattern
        """
        for pattern in self.patterns:
            if fnmatch.fnmatch(filename, pattern):
                return True
        return False
    
    def matches_regex(self, text: str, pattern: str) -> bool:
        """
        Check if text matches a regex pattern.
        
        Args:
            text: Text to check
            pattern: Regex pattern
            
        Returns:
            True if text matches pattern
        """
        try:
            # Cache compiled regex for performance
            if pattern not in self._compiled_regex:
                self._compiled_regex[pattern] = re.compile(pattern, re.IGNORECASE)
            
            return bool(self._compiled_regex[pattern].search(text))
        
        except re.error as e:
            logger.warning(f"Invalid regex pattern '{pattern}': {e}")
            return False
    
    def find_matches(self, text: str, pattern: str) -> List[str]:
        """
        Find all matches of a pattern in text.
        
        Args:
            text: Text to search
            pattern: Pattern to find
            
        Returns:
            List of matched strings
        """
        try:
            if pattern not in self._compiled_regex:
                self._compiled_regex[pattern] = re.compile(pattern, re.IGNORECASE)
            
            return self._compiled_regex[pattern].findall(text)
        
        except re.error as e:
            logger.warning(f"Invalid regex pattern '{pattern}': {e}")
            return []
    
    def get_confidence_score(self, filename: str) -> float:
        """
        Get confidence score for filename matching.
        
        Args:
            filename: Filename to score
            
        Returns:
            Confidence score (0.0 to 100.0)
        """
        if not self.patterns:
            return 0.0
        
        best_score = 0.0
        
        for pattern in self.patterns:
            if fnmatch.fnmatch(filename, pattern):
                # Calculate score based on specificity
                if '*' in pattern or '?' in pattern:
                    # Wildcard patterns get lower scores
                    score = 70.0
                else:
                    # Exact matches get higher scores
                    score = 95.0
                
                best_score = max(best_score, score)
        
        return best_score
    
    def extract_date_patterns(self, text: str) -> List[str]:
        """
        Extract date patterns from text using common date formats.
        
        Args:
            text: Text to search for dates
            
        Returns:
            List of date strings found
        """
        date_patterns = [
            r'\b\d{4}-\d{2}-\d{2}\b',      # YYYY-MM-DD
            r'\b\d{2}-\d{2}-\d{4}\b',      # DD-MM-YYYY
            r'\b\d{4}_\d{2}_\d{2}\b',      # YYYY_MM_DD
            r'\b\d{2}_\d{2}_\d{4}\b',      # DD_MM_YYYY
            r'\b\d{8}\b',                  # YYYYMMDD
            r'\b\d{2}/\d{2}/\d{4}\b',      # MM/DD/YYYY
        ]
        
        dates = []
        for pattern in date_patterns:
            matches = self.find_matches(text, pattern)
            dates.extend(matches)
        
        # Remove duplicates while preserving order
        return list(dict.fromkeys(dates))
    
    def get_status(self) -> Dict[str, Any]:
        """Get status information about the pattern matcher."""
        return {
            "patterns_count": len(self.patterns),
            "patterns": self.patterns,
            "cached_regex_count": len(self._compiled_regex)
        }


# Convenience functions for common use cases
def matches_any_pattern(filename: str, patterns: List[str]) -> bool:
    """Check if filename matches any of the given patterns."""
    matcher = PatternMatcher(patterns)
    return matcher.matches_filename(filename)


def extract_dates_from_filename(filename: str) -> List[str]:
    """Extract date patterns from a filename."""
    matcher = PatternMatcher()
    return matcher.extract_date_patterns(filename)


def get_pattern_confidence(filename: str, patterns: List[str]) -> float:
    """Get confidence score for filename against patterns."""
    matcher = PatternMatcher(patterns)
    return matcher.get_confidence_score(filename)


# Legacy compatibility - create a default instance
default_matcher = PatternMatcher()