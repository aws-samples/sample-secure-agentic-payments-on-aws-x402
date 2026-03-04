"""
Unit tests for AllowlistValidator in the Autonomous Payment Governor system.

Tests cover:
- URL pattern matching with wildcards
- Empty allowlist rejection
- Cache behavior
- DynamoDB integration
"""

import pytest
from unittest.mock import Mock, MagicMock
import time
from backend.allowlist_validator import AllowlistValidator


class TestAllowlistValidator:
    """Test suite for AllowlistValidator class."""
    
    def test_exact_url_match(self):
        """Test that exact URL matches are accepted."""
        # Arrange
        mock_dynamodb = Mock()
        mock_dynamodb.scan.return_value = {
            'Items': [
                {'url_pattern': {'S': 'https://api.example.com/premium'}}
            ]
        }
        validator = AllowlistValidator(mock_dynamodb)
        
        # Act
        result = validator.is_allowed('https://api.example.com/premium')
        
        # Assert
        assert result is True
    
    def test_wildcard_path_match(self):
        """Test that wildcard patterns match correctly."""
        # Arrange
        mock_dynamodb = Mock()
        mock_dynamodb.scan.return_value = {
            'Items': [
                {'url_pattern': {'S': 'https://api.example.com/*'}}
            ]
        }
        validator = AllowlistValidator(mock_dynamodb)
        
        # Act
        result1 = validator.is_allowed('https://api.example.com/v1/resource')
        result2 = validator.is_allowed('https://api.example.com/v2/data')
        
        # Assert
        assert result1 is True
        assert result2 is True
    
    def test_wildcard_subdomain_match(self):
        """Test that wildcard subdomain patterns work correctly."""
        # Arrange
        mock_dynamodb = Mock()
        mock_dynamodb.scan.return_value = {
            'Items': [
                {'url_pattern': {'S': 'https://*.example.com/*'}}
            ]
        }
        validator = AllowlistValidator(mock_dynamodb)
        
        # Act
        result1 = validator.is_allowed('https://api.example.com/resource')
        result2 = validator.is_allowed('https://data.example.com/endpoint')
        result3 = validator.is_allowed('https://example.com/resource')  # No subdomain
        
        # Assert
        assert result1 is True
        assert result2 is True
        assert result3 is False  # Doesn't match *.example.com pattern
    
    def test_url_not_in_allowlist_rejected(self):
        """Test that URLs not in allowlist are rejected."""
        # Arrange
        mock_dynamodb = Mock()
        mock_dynamodb.scan.return_value = {
            'Items': [
                {'url_pattern': {'S': 'https://api.example.com/*'}}
            ]
        }
        validator = AllowlistValidator(mock_dynamodb)
        
        # Act
        result = validator.is_allowed('https://malicious.com/api')
        
        # Assert
        assert result is False
    
    def test_empty_allowlist_rejects_all_urls(self):
        """
        Edge case: Empty allowlist should reject all payment requests.
        
        This is a critical security feature - if no URLs are explicitly allowed,
        all payment requests should be rejected.
        
        Validates: Requirements 2.5
        """
        # Arrange
        mock_dynamodb = Mock()
        mock_dynamodb.scan.return_value = {
            'Items': []  # Empty allowlist
        }
        validator = AllowlistValidator(mock_dynamodb)
        
        # Act
        result1 = validator.is_allowed('https://api.example.com/premium')
        result2 = validator.is_allowed('https://trusted.com/api')
        
        # Assert
        assert result1 is False
        assert result2 is False
    
    def test_multiple_patterns_any_match_accepted(self):
        """Test that URL matching any pattern is accepted."""
        # Arrange
        mock_dynamodb = Mock()
        mock_dynamodb.scan.return_value = {
            'Items': [
                {'url_pattern': {'S': 'https://api.example.com/*'}},
                {'url_pattern': {'S': 'https://data.example.org/*'}},
                {'url_pattern': {'S': 'https://service.example.net/v1/*'}}
            ]
        }
        validator = AllowlistValidator(mock_dynamodb)
        
        # Act
        result1 = validator.is_allowed('https://api.example.com/resource')
        result2 = validator.is_allowed('https://data.example.org/endpoint')
        result3 = validator.is_allowed('https://service.example.net/v1/data')
        result4 = validator.is_allowed('https://other.com/api')
        
        # Assert
        assert result1 is True
        assert result2 is True
        assert result3 is True
        assert result4 is False
    
    def test_cache_reduces_dynamodb_calls(self):
        """Test that caching reduces DynamoDB queries."""
        # Arrange
        mock_dynamodb = Mock()
        mock_dynamodb.scan.return_value = {
            'Items': [
                {'url_pattern': {'S': 'https://api.example.com/*'}}
            ]
        }
        validator = AllowlistValidator(mock_dynamodb)
        
        # Act - Make multiple calls
        validator.is_allowed('https://api.example.com/v1')
        validator.is_allowed('https://api.example.com/v2')
        validator.is_allowed('https://api.example.com/v3')
        
        # Assert - DynamoDB should only be called once due to caching
        assert mock_dynamodb.scan.call_count == 1
    
    def test_cache_expires_after_ttl(self):
        """Test that cache expires after TTL and refreshes from DynamoDB."""
        # Arrange
        mock_dynamodb = Mock()
        mock_dynamodb.scan.return_value = {
            'Items': [
                {'url_pattern': {'S': 'https://api.example.com/*'}}
            ]
        }
        validator = AllowlistValidator(mock_dynamodb)
        validator._cache_ttl = 1  # Set TTL to 1 second for testing
        
        # Act - First call
        validator.is_allowed('https://api.example.com/v1')
        assert mock_dynamodb.scan.call_count == 1
        
        # Wait for cache to expire
        time.sleep(1.1)
        
        # Second call after cache expiry
        validator.is_allowed('https://api.example.com/v2')
        
        # Assert - DynamoDB should be called twice (initial + after expiry)
        assert mock_dynamodb.scan.call_count == 2
    
    def test_dynamodb_error_returns_empty_list(self):
        """Test that DynamoDB errors result in rejecting all URLs (fail closed)."""
        # Arrange
        mock_dynamodb = Mock()
        mock_dynamodb.scan.side_effect = Exception("DynamoDB connection error")
        validator = AllowlistValidator(mock_dynamodb)
        
        # Act
        result = validator.is_allowed('https://api.example.com/premium')
        
        # Assert - Should reject URL when DynamoDB is unavailable (fail closed)
        assert result is False
    
    def test_malformed_dynamodb_items_ignored(self):
        """Test that malformed DynamoDB items are safely ignored."""
        # Arrange
        mock_dynamodb = Mock()
        mock_dynamodb.scan.return_value = {
            'Items': [
                {'url_pattern': {'S': 'https://api.example.com/*'}},
                {'invalid_key': {'S': 'should be ignored'}},  # Missing url_pattern
                {'url_pattern': {'N': '123'}},  # Wrong type (Number instead of String)
                {'url_pattern': {'S': 'https://valid.com/*'}}
            ]
        }
        validator = AllowlistValidator(mock_dynamodb)
        
        # Act
        result1 = validator.is_allowed('https://api.example.com/resource')
        result2 = validator.is_allowed('https://valid.com/endpoint')
        
        # Assert - Only valid patterns should be used
        assert result1 is True
        assert result2 is True
    
    def test_custom_table_name(self):
        """Test that custom table name is used in DynamoDB queries."""
        # Arrange
        mock_dynamodb = Mock()
        mock_dynamodb.scan.return_value = {'Items': []}
        custom_table = "custom_allowlist_table"
        validator = AllowlistValidator(mock_dynamodb, table_name=custom_table)
        
        # Act
        validator.is_allowed('https://api.example.com/test')
        
        # Assert
        mock_dynamodb.scan.assert_called_once()
        call_args = mock_dynamodb.scan.call_args
        assert call_args[1]['TableName'] == custom_table
    
    def test_case_sensitive_matching(self):
        """Test that URL matching is case-sensitive."""
        # Arrange
        mock_dynamodb = Mock()
        mock_dynamodb.scan.return_value = {
            'Items': [
                {'url_pattern': {'S': 'https://api.example.com/Premium'}}
            ]
        }
        validator = AllowlistValidator(mock_dynamodb)
        
        # Act
        result_exact = validator.is_allowed('https://api.example.com/Premium')
        result_lowercase = validator.is_allowed('https://api.example.com/premium')
        
        # Assert
        assert result_exact is True
        assert result_lowercase is False  # Case doesn't match
    
    def test_special_characters_in_pattern(self):
        """Test that special characters in patterns work correctly."""
        # Arrange
        mock_dynamodb = Mock()
        mock_dynamodb.scan.return_value = {
            'Items': [
                {'url_pattern': {'S': 'https://api.example.com/v[12]/*'}}
            ]
        }
        validator = AllowlistValidator(mock_dynamodb)
        
        # Act
        result_v1 = validator.is_allowed('https://api.example.com/v1/resource')
        result_v2 = validator.is_allowed('https://api.example.com/v2/resource')
        result_v3 = validator.is_allowed('https://api.example.com/v3/resource')
        
        # Assert
        assert result_v1 is True
        assert result_v2 is True
        assert result_v3 is False  # v3 not in [12]
    
    def test_query_string_and_fragment_matching(self):
        """Test that URLs with query strings and fragments match correctly."""
        # Arrange
        mock_dynamodb = Mock()
        mock_dynamodb.scan.return_value = {
            'Items': [
                {'url_pattern': {'S': 'https://api.example.com/resource*'}}
            ]
        }
        validator = AllowlistValidator(mock_dynamodb)
        
        # Act
        result1 = validator.is_allowed('https://api.example.com/resource?param=value')
        result2 = validator.is_allowed('https://api.example.com/resource#section')
        result3 = validator.is_allowed('https://api.example.com/resource?a=1&b=2')
        
        # Assert
        assert result1 is True
        assert result2 is True
        assert result3 is True
