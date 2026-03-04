"""
Unit tests for x402 protocol handler.

Tests cover payment request parsing, validation, and payment proof building.
"""

import pytest
from decimal import Decimal
import json
import base64
from backend.x402_protocol import X402PaymentRequest, X402PaymentProof


class TestX402PaymentRequest:
    """Test suite for X402PaymentRequest parser."""
    
    def test_parse_valid_payment_request(self):
        """Test parsing valid 402 response headers."""
        # Arrange
        headers = {
            "X-Payment-Amount": "10.50",
            "X-Payment-Recipient": "0x0000000000000000000000000000000000000001",
            "X-Payment-Token": "USDC",
            "X-Payment-Network": "base",
            "X-Payment-Nonce": "12345"
        }
        
        # Act
        request = X402PaymentRequest(headers)
        
        # Assert
        assert request.amount == Decimal("10.50")
        assert request.recipient == "0x0000000000000000000000000000000000000001"
        assert request.token == "USDC"
        assert request.network == "base"
        assert request.nonce == "12345"
    
    def test_parse_with_default_token(self):
        """Test that token defaults to USDC when not specified."""
        # Arrange
        headers = {
            "X-Payment-Amount": "5.00",
            "X-Payment-Recipient": "0x0000000000000000000000000000000000000001",
            "X-Payment-Network": "base"
        }
        
        # Act
        request = X402PaymentRequest(headers)
        
        # Assert
        assert request.token == "USDC"
    
    def test_parse_with_default_network(self):
        """Test that network defaults to base when not specified."""
        # Arrange
        headers = {
            "X-Payment-Amount": "5.00",
            "X-Payment-Recipient": "0x0000000000000000000000000000000000000001",
            "X-Payment-Token": "USDC"
        }
        
        # Act
        request = X402PaymentRequest(headers)
        
        # Assert
        assert request.network == "base"
    
    def test_parse_missing_amount(self):
        """Test parsing when amount is missing."""
        # Arrange
        headers = {
            "X-Payment-Recipient": "0x0000000000000000000000000000000000000001"
        }
        
        # Act
        request = X402PaymentRequest(headers)
        
        # Assert
        assert request.amount is None
    
    def test_parse_invalid_amount_format(self):
        """Test parsing when amount has invalid format."""
        # Arrange
        headers = {
            "X-Payment-Amount": "not-a-number",
            "X-Payment-Recipient": "0x0000000000000000000000000000000000000001"
        }
        
        # Act
        request = X402PaymentRequest(headers)
        
        # Assert
        assert request.amount is None
    
    def test_validate_success(self):
        """Test validation passes for valid payment request."""
        # Arrange
        headers = {
            "X-Payment-Amount": "10.00",
            "X-Payment-Recipient": "0x0000000000000000000000000000000000000001",
            "X-Payment-Token": "USDC",
            "X-Payment-Network": "base"
        }
        request = X402PaymentRequest(headers)
        
        # Act
        valid, error = request.validate()
        
        # Assert
        assert valid is True
        assert error == ""
    
    def test_validate_missing_amount(self):
        """Test validation fails when amount is missing."""
        # Arrange
        headers = {
            "X-Payment-Recipient": "0x0000000000000000000000000000000000000001"
        }
        request = X402PaymentRequest(headers)
        
        # Act
        valid, error = request.validate()
        
        # Assert
        assert valid is False
        assert "Invalid payment amount" in error
    
    def test_validate_zero_amount(self):
        """Test validation fails for zero amount."""
        # Arrange
        headers = {
            "X-Payment-Amount": "0",
            "X-Payment-Recipient": "0x0000000000000000000000000000000000000001"
        }
        request = X402PaymentRequest(headers)
        
        # Act
        valid, error = request.validate()
        
        # Assert
        assert valid is False
        assert "Invalid payment amount" in error
    
    def test_validate_negative_amount(self):
        """Test validation fails for negative amount."""
        # Arrange
        headers = {
            "X-Payment-Amount": "-5.00",
            "X-Payment-Recipient": "0x0000000000000000000000000000000000000001"
        }
        request = X402PaymentRequest(headers)
        
        # Act
        valid, error = request.validate()
        
        # Assert
        assert valid is False
        assert "Invalid payment amount" in error
    
    def test_validate_missing_recipient(self):
        """Test validation fails when recipient is missing."""
        # Arrange
        headers = {
            "X-Payment-Amount": "10.00"
        }
        request = X402PaymentRequest(headers)
        
        # Act
        valid, error = request.validate()
        
        # Assert
        assert valid is False
        assert "Invalid recipient address" in error
    
    def test_validate_invalid_recipient_format(self):
        """Test validation fails for invalid EVM address format."""
        invalid_addresses = [
            "not-an-address",
            "0x123",  # Too short
            "0xGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGG",  # Invalid hex
            "0000000000000000000000000000000000000001",  # Missing 0x prefix
            "0x00000000000000000000000000000000000000010",  # Too long (41 hex chars)
        ]
        
        for address in invalid_addresses:
            headers = {
                "X-Payment-Amount": "10.00",
                "X-Payment-Recipient": address
            }
            request = X402PaymentRequest(headers)
            
            # Act
            valid, error = request.validate()
            
            # Assert
            assert valid is False, f"Should reject invalid address: {address}"
            assert "Invalid recipient address" in error
    
    def test_validate_valid_evm_addresses(self):
        """Test validation accepts valid EVM addresses."""
        valid_addresses = [
            "0x0000000000000000000000000000000000000001",
            "0x0000000000000000000000000000000000000000",
            "0x1111111111111111111111111111111111111111",
            "0x2222222222222222222222222222222222222222"
        ]
        
        for address in valid_addresses:
            headers = {
                "X-Payment-Amount": "10.00",
                "X-Payment-Recipient": address,
                "X-Payment-Token": "USDC",
                "X-Payment-Network": "base"
            }
            request = X402PaymentRequest(headers)
            
            # Act
            valid, error = request.validate()
            
            # Assert
            assert valid is True, f"Should accept valid address: {address}"
            assert error == ""
    
    def test_validate_unsupported_token(self):
        """Test validation fails for unsupported token."""
        # Arrange
        headers = {
            "X-Payment-Amount": "10.00",
            "X-Payment-Recipient": "0x0000000000000000000000000000000000000001",
            "X-Payment-Token": "ETH"
        }
        request = X402PaymentRequest(headers)
        
        # Act
        valid, error = request.validate()
        
        # Assert
        assert valid is False
        assert "Unsupported payment token" in error
        assert "ETH" in error
    
    def test_validate_unsupported_network(self):
        """Test validation fails for unsupported network."""
        # Arrange
        headers = {
            "X-Payment-Amount": "10.00",
            "X-Payment-Recipient": "0x0000000000000000000000000000000000000001",
            "X-Payment-Token": "USDC",
            "X-Payment-Network": "solana"  # Changed from ethereum to solana (actually unsupported)
        }
        request = X402PaymentRequest(headers)
        
        # Act
        valid, error = request.validate()
        
        # Assert
        assert valid is False
        assert "Unsupported network" in error
        assert "solana" in error
    
    def test_validate_polygon_network(self):
        """Test validation accepts polygon network."""
        # Arrange
        headers = {
            "X-Payment-Amount": "10.00",
            "X-Payment-Recipient": "0x0000000000000000000000000000000000000001",
            "X-Payment-Token": "USDC",
            "X-Payment-Network": "polygon"
        }
        request = X402PaymentRequest(headers)
        
        # Act
        valid, error = request.validate()
        
        # Assert
        assert valid is True
        assert error == ""
    
    def test_validate_ethereum_network(self):
        """Test validation accepts ethereum network."""
        # Arrange
        headers = {
            "X-Payment-Amount": "10.00",
            "X-Payment-Recipient": "0x0000000000000000000000000000000000000001",
            "X-Payment-Token": "USDC",
            "X-Payment-Network": "ethereum"
        }
        request = X402PaymentRequest(headers)
        
        # Act
        valid, error = request.validate()
        
        # Assert
        assert valid is True
        assert error == ""


class TestX402PaymentProof:
    """Test suite for X402PaymentProof builder."""
    
    def test_create_payment_proof_base_network(self):
        """Test creating payment proof for Base network."""
        # Arrange
        tx_receipt = {
            "transactionHash": "0xabc123def456",
            "blockNumber": 12345
        }
        
        # Act
        proof = X402PaymentProof(tx_receipt, "base")
        
        # Assert
        assert proof.transaction_hash == "0xabc123def456"
        assert proof.block_number == 12345
        assert proof.chain_id == 8453  # Base chain ID
        assert isinstance(proof.timestamp, int)
        assert proof.timestamp > 0
    
    def test_create_payment_proof_polygon_network(self):
        """Test creating payment proof for Polygon network."""
        # Arrange
        tx_receipt = {
            "transactionHash": "0x789ghi012jkl",
            "blockNumber": 67890
        }
        
        # Act
        proof = X402PaymentProof(tx_receipt, "polygon")
        
        # Assert
        assert proof.transaction_hash == "0x789ghi012jkl"
        assert proof.block_number == 67890
        assert proof.chain_id == 137  # Polygon chain ID
    
    def test_create_payment_proof_unknown_network(self):
        """Test creating payment proof for unknown network defaults to chain ID 0."""
        # Arrange
        tx_receipt = {
            "transactionHash": "0xunknown",
            "blockNumber": 11111
        }
        
        # Act
        proof = X402PaymentProof(tx_receipt, "unknown-network")
        
        # Assert
        assert proof.chain_id == 0
    
    def test_to_header_value_format(self):
        """Test serialization to header value format."""
        # Arrange
        tx_receipt = {
            "transactionHash": "0xtest123",
            "blockNumber": 99999
        }
        proof = X402PaymentProof(tx_receipt, "base")
        
        # Act
        header_value = proof.to_header_value()
        
        # Assert
        # Should be base64-encoded
        assert isinstance(header_value, str)
        
        # Decode and verify structure
        decoded = base64.b64decode(header_value).decode()
        proof_data = json.loads(decoded)
        
        assert proof_data["tx_hash"] == "0xtest123"
        assert proof_data["block"] == 99999
        assert proof_data["chain_id"] == 8453
        assert "timestamp" in proof_data
        assert isinstance(proof_data["timestamp"], int)
    
    def test_to_header_value_includes_all_fields(self):
        """Test that serialized proof includes all required fields."""
        # Arrange
        tx_receipt = {
            "transactionHash": "0xfull123",
            "blockNumber": 55555
        }
        proof = X402PaymentProof(tx_receipt, "polygon")
        
        # Act
        header_value = proof.to_header_value()
        
        # Decode
        decoded = base64.b64decode(header_value).decode()
        proof_data = json.loads(decoded)
        
        # Assert all required fields are present
        assert "tx_hash" in proof_data
        assert "block" in proof_data
        assert "timestamp" in proof_data
        assert "chain_id" in proof_data
        
        # Verify values
        assert proof_data["tx_hash"] == "0xfull123"
        assert proof_data["block"] == 55555
        assert proof_data["chain_id"] == 137
    
    def test_handle_hexbytes_transaction_hash(self):
        """Test handling HexBytes object for transaction hash."""
        # Arrange - Simulate HexBytes object with hex() method
        class MockHexBytes:
            def hex(self):
                return "0xhexbytes123"
        
        tx_receipt = {
            "transactionHash": MockHexBytes(),
            "blockNumber": 77777
        }
        
        # Act
        proof = X402PaymentProof(tx_receipt, "base")
        
        # Assert
        assert proof.transaction_hash == "0xhexbytes123"
    
    def test_case_insensitive_network_name(self):
        """Test that network name is case-insensitive."""
        # Arrange
        tx_receipt = {
            "transactionHash": "0xcase123",
            "blockNumber": 11111
        }
        
        # Test various cases
        networks = ["BASE", "Base", "bAsE", "POLYGON", "Polygon", "PoLyGoN"]
        expected_chain_ids = [8453, 8453, 8453, 137, 137, 137]
        
        for network, expected_id in zip(networks, expected_chain_ids):
            proof = X402PaymentProof(tx_receipt, network)
            assert proof.chain_id == expected_id
