"""
URL Allowlist Validator

This module implements URL allowlist validation for the Autonomous Payment Governor.
It validates payment destinations against approved URL patterns stored in DynamoDB,
supporting wildcard patterns and in-memory caching for performance.

Requirements: 2.1, 2.2, 2.3, 2.4, 2.5
"""

import fnmatch
import time
from typing import Optional


class AllowlistValidator:
    """
    Validate payment destinations against approved URL patterns.
    
    This class queries DynamoDB to retrieve approved URL patterns and validates
    payment destination URLs against them. It supports wildcard patterns (e.g.,
    "*.example.com") and implements in-memory caching with a 5-minute TTL to
    reduce DynamoDB queries.
    
    An empty allowlist rejects all payment requests as a security measure.
    
    Attributes:
        dynamodb: Boto3 DynamoDB client for querying allowlist table
        table_name: Name of the DynamoDB allowlist table
        _cache: In-memory cache for allowlist patterns
        _cache_ttl: Cache time-to-live in seconds (default 300 = 5 minutes)
    
    Requirements: 2.1, 2.2, 2.3, 2.4, 2.5
    """
    
    def __init__(self, dynamodb_client, table_name: str = "payment_governor_allowlist"):
        """
        Initialize AllowlistValidator with DynamoDB client.
        
        Args:
            dynamodb_client: Boto3 DynamoDB client instance
            table_name: Name of the DynamoDB allowlist table
        
        Requirements: 2.1
        """
        self.dynamodb = dynamodb_client
        self.table_name = table_name
        self._cache = {}
        self._cache_ttl = 300  # 5 minutes in seconds
    
    def is_allowed(self, url: str) -> bool:
        """
        Check if URL matches any allowlist pattern.
        
        Retrieves allowlist patterns from DynamoDB (with caching) and checks
        if the provided URL matches any pattern using wildcard matching.
        
        If the allowlist is empty, all URLs are rejected as a security measure.
        
        Args:
            url: Target URL to validate against allowlist
        
        Returns:
            True if URL matches any allowlist pattern, False otherwise
        
        Requirements: 2.1, 2.2, 2.3, 2.4, 2.5
        """
        patterns = self._get_patterns()
        
        # Empty allowlist rejects all URLs (Requirement 2.5)
        if not patterns:
            return False
        
        # Check if URL matches any pattern
        for pattern in patterns:
            if self._matches_pattern(url, pattern):
                return True
        
        return False
    
    def _get_patterns(self) -> list[str]:
        """
        Retrieve allowlist patterns with in-memory caching.
        
        Queries DynamoDB for all url_pattern values and caches them for 5 minutes
        to reduce database load. Cache is automatically refreshed when TTL expires.
        
        Returns:
            List of URL patterns from allowlist table
        
        Requirements: 2.1
        """
        now = time.time()
        
        # Check if cache is valid
        if 'patterns' in self._cache and now - self._cache.get('timestamp', 0) < self._cache_ttl:
            return self._cache['patterns']
        
        # Cache miss or expired - query DynamoDB
        try:
            response = self.dynamodb.scan(
                TableName=self.table_name,
                ProjectionExpression='url_pattern'
            )
            
            # Extract url_pattern values from DynamoDB items
            patterns = [
                item['url_pattern']['S'] 
                for item in response.get('Items', [])
                if 'url_pattern' in item and 'S' in item['url_pattern']
            ]
            
            # Update cache
            self._cache = {
                'patterns': patterns,
                'timestamp': now
            }
            
            return patterns
            
        except Exception as e:
            # On error, return empty list (fail closed for security)
            # In production, this should log the error
            return []
    
    def _matches_pattern(self, url: str, pattern: str) -> bool:
        """
        Check if URL matches wildcard pattern.
        
        Uses fnmatch for Unix shell-style wildcard matching:
        - * matches everything
        - ? matches any single character
        - [seq] matches any character in seq
        - [!seq] matches any character not in seq
        
        Examples:
        - "https://api.example.com/v1" matches "https://api.example.com/*"
        - "https://api.example.com/v1" matches "https://*.example.com/*"
        - "https://api.example.com/v1" matches "https://api.example.com/v1"
        
        Args:
            url: URL to check
            pattern: Wildcard pattern to match against
        
        Returns:
            True if URL matches pattern, False otherwise
        
        Requirements: 2.4
        """
        return fnmatch.fnmatch(url, pattern)
