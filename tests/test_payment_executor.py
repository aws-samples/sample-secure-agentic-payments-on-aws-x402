"""
Unit tests for EVMPaymentExecutor class.

Tests the initialization and setup of the EVM payment executor for L2 networks.
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
from backend.payment_executor import EVMPaymentExecutor


class TestEVMPaymentExecutorInit:
    """Test EVMPaymentExecutor initialization and setup."""
    
    def test_init_with_base_network(self):
        """Test initialization with Base network."""
        # Arrange
        network = "base"
        rpc_endpoint = "https://mainnet.base.org"
        
        # Mock web3 connection
        with patch('backend.payment_executor.Web3') as mock_web3_class:
            mock_web3_instance = MagicMock()
            mock_web3_instance.is_connected.return_value = True
            mock_web3_instance.eth.contract.return_value = Mock()
            mock_web3_class.return_value = mock_web3_instance
            mock_web3_class.HTTPProvider = Mock()
            mock_web3_class.to_checksum_address = lambda x: x
            
            # Act
            executor = EVMPaymentExecutor(network, rpc_endpoint)
            
            # Assert
            assert executor.network == "base"
            assert executor.web3 == mock_web3_instance
            assert executor.usdc_contract is not None
    
    def test_init_with_polygon_network(self):
        """Test initialization with Polygon network."""
        # Arrange
        network = "polygon"
        rpc_endpoint = "https://polygon-rpc.com"
        
        # Mock web3 connection
        with patch('backend.payment_executor.Web3') as mock_web3_class:
            mock_web3_instance = MagicMock()
            mock_web3_instance.is_connected.return_value = True
            mock_web3_instance.eth.contract.return_value = Mock()
            mock_web3_class.return_value = mock_web3_instance
            mock_web3_class.HTTPProvider = Mock()
            mock_web3_class.to_checksum_address = lambda x: x
            
            # Act
            executor = EVMPaymentExecutor(network, rpc_endpoint)
            
            # Assert
            assert executor.network == "polygon"
            assert executor.web3 == mock_web3_instance
            assert executor.usdc_contract is not None
    
    def test_init_with_unsupported_network(self):
        """Test initialization fails with unsupported network."""
        # Arrange
        network = "solana"  # Changed from ethereum to solana (actually unsupported)
        rpc_endpoint = "https://api.mainnet-beta.solana.com"
        
        # Act & Assert
        with pytest.raises(ValueError) as exc_info:
            EVMPaymentExecutor(network, rpc_endpoint)
        
        assert "Unsupported network" in str(exc_info.value)
        assert "solana" in str(exc_info.value)
    
    def test_init_with_unreachable_rpc(self):
        """Test initialization fails when RPC endpoint is unreachable."""
        # Arrange
        network = "base"
        rpc_endpoint = "https://invalid-rpc-endpoint.com"
        
        # Mock web3 connection failure
        with patch('backend.payment_executor.Web3') as mock_web3_class:
            mock_web3_instance = MagicMock()
            mock_web3_instance.is_connected.return_value = False
            mock_web3_class.return_value = mock_web3_instance
            mock_web3_class.HTTPProvider = Mock()
            
            # Act & Assert
            with pytest.raises(ConnectionError) as exc_info:
                EVMPaymentExecutor(network, rpc_endpoint)
            
            assert "Failed to connect to any RPC endpoint" in str(exc_info.value)
    
    def test_init_case_insensitive_network(self):
        """Test initialization handles network name case-insensitively."""
        # Arrange
        network = "BASE"  # Uppercase
        rpc_endpoint = "https://mainnet.base.org"
        
        # Mock web3 connection
        with patch('backend.payment_executor.Web3') as mock_web3_class:
            mock_web3_instance = MagicMock()
            mock_web3_instance.is_connected.return_value = True
            mock_web3_instance.eth.contract.return_value = Mock()
            mock_web3_class.return_value = mock_web3_instance
            mock_web3_class.HTTPProvider = Mock()
            mock_web3_class.to_checksum_address = lambda x: x
            
            # Act
            executor = EVMPaymentExecutor(network, rpc_endpoint)
            
            # Assert
            assert executor.network == "base"  # Should be normalized to lowercase
    
    def test_usdc_contract_loaded_with_correct_address(self):
        """Test USDC contract is loaded with correct address for network."""
        # Arrange
        network = "base"
        rpc_endpoint = "https://mainnet.base.org"
        expected_usdc_address = "0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913"
        
        # Mock web3 connection
        with patch('backend.payment_executor.Web3') as mock_web3_class:
            mock_web3_instance = MagicMock()
            mock_web3_instance.is_connected.return_value = True
            mock_contract = Mock()
            mock_web3_instance.eth.contract.return_value = mock_contract
            mock_web3_class.return_value = mock_web3_instance
            mock_web3_class.HTTPProvider = Mock()
            mock_web3_class.to_checksum_address = lambda x: x
            
            # Act
            executor = EVMPaymentExecutor(network, rpc_endpoint)
            
            # Assert
            # Verify contract was created with correct address
            mock_web3_instance.eth.contract.assert_called_once()
            call_kwargs = mock_web3_instance.eth.contract.call_args[1]
            assert call_kwargs['address'] == expected_usdc_address
            assert 'abi' in call_kwargs


class TestWaitForConfirmation:
    """Test wait_for_confirmation() method."""
    
    def test_wait_for_confirmation_success(self):
        """Test successful transaction confirmation."""
        # Arrange
        network = "base"
        rpc_endpoint = "https://mainnet.base.org"
        tx_hash = "0x0000000000000000000000000000000000000000000000000000000000000001"
        
        mock_receipt = {
            'transactionHash': tx_hash,
            'blockNumber': 12345,
            'status': 1,
            'gasUsed': 50000
        }
        
        with patch('backend.payment_executor.Web3') as mock_web3_class:
            mock_web3_instance = MagicMock()
            mock_web3_instance.is_connected.return_value = True
            mock_web3_instance.eth.contract.return_value = Mock()
            mock_web3_instance.eth.wait_for_transaction_receipt.return_value = mock_receipt
            mock_web3_class.return_value = mock_web3_instance
            mock_web3_class.HTTPProvider = Mock()
            mock_web3_class.to_checksum_address = lambda x: x
            
            executor = EVMPaymentExecutor(network, rpc_endpoint)
            
            # Act
            receipt = executor.wait_for_confirmation(tx_hash, timeout=5)
            
            # Assert
            assert receipt['transactionHash'] == tx_hash
            assert receipt['blockNumber'] == 12345
            assert receipt['status'] == 1
            assert receipt['gasUsed'] == 50000
    
    def test_wait_for_confirmation_timeout(self):
        """Test timeout when transaction is not confirmed."""
        # Arrange
        network = "base"
        rpc_endpoint = "https://mainnet.base.org"
        tx_hash = "0x0000000000000000000000000000000000000000000000000000000000000001"
        
        with patch('backend.payment_executor.Web3') as mock_web3_class:
            mock_web3_instance = MagicMock()
            mock_web3_instance.is_connected.return_value = True
            mock_web3_instance.eth.contract.return_value = Mock()
            # Simulate timeout from wait_for_transaction_receipt
            from web3.exceptions import TimeExhausted
            mock_web3_instance.eth.wait_for_transaction_receipt.side_effect = TimeExhausted(
                "Transaction is not in the chain after 1 seconds"
            )
            mock_web3_class.return_value = mock_web3_instance
            mock_web3_class.HTTPProvider = Mock()
            mock_web3_class.to_checksum_address = lambda x: x
            
            executor = EVMPaymentExecutor(network, rpc_endpoint)
            
            # Act & Assert
            with pytest.raises(TimeoutError) as exc_info:
                executor.wait_for_confirmation(tx_hash, timeout=1)
            
            assert "not confirmed within 1s" in str(exc_info.value)
            assert tx_hash in str(exc_info.value)
    
    def test_wait_for_confirmation_polls_multiple_times(self):
        """Test that wait_for_transaction_receipt is called and returns receipt."""
        # Arrange
        network = "base"
        rpc_endpoint = "https://mainnet.base.org"
        tx_hash = "0x0000000000000000000000000000000000000000000000000000000000000001"
        
        mock_receipt = {
            'transactionHash': tx_hash,
            'blockNumber': 12345,
            'status': 1,
            'gasUsed': 50000
        }
        
        with patch('backend.payment_executor.Web3') as mock_web3_class:
            mock_web3_instance = MagicMock()
            mock_web3_instance.is_connected.return_value = True
            mock_web3_instance.eth.contract.return_value = Mock()
            mock_web3_instance.eth.wait_for_transaction_receipt.return_value = mock_receipt
            
            mock_web3_class.return_value = mock_web3_instance
            mock_web3_class.HTTPProvider = Mock()
            mock_web3_class.to_checksum_address = lambda x: x
            
            executor = EVMPaymentExecutor(network, rpc_endpoint)
            
            # Act
            receipt = executor.wait_for_confirmation(tx_hash, timeout=5)
            
            # Assert
            assert receipt['status'] == 1
            mock_web3_instance.eth.wait_for_transaction_receipt.assert_called_once_with(
                tx_hash, timeout=5, poll_latency=0.5
            )
    
    def test_wait_for_confirmation_with_failed_transaction(self):
        """Test handling of transaction that failed on-chain (status: 0)."""
        # Arrange
        network = "base"
        rpc_endpoint = "https://mainnet.base.org"
        tx_hash = "0x0000000000000000000000000000000000000000000000000000000000000001"
        
        mock_receipt = {
            'transactionHash': tx_hash,
            'blockNumber': 12345,
            'status': 0,  # Failed transaction
            'gasUsed': 50000
        }
        
        with patch('backend.payment_executor.Web3') as mock_web3_class:
            mock_web3_instance = MagicMock()
            mock_web3_instance.is_connected.return_value = True
            mock_web3_instance.eth.contract.return_value = Mock()
            mock_web3_instance.eth.wait_for_transaction_receipt.return_value = mock_receipt
            mock_web3_class.return_value = mock_web3_instance
            mock_web3_class.HTTPProvider = Mock()
            mock_web3_class.to_checksum_address = lambda x: x
            
            executor = EVMPaymentExecutor(network, rpc_endpoint)
            
            # Act & Assert
            with pytest.raises(ValueError) as exc_info:
                executor.wait_for_confirmation(tx_hash, timeout=5)
            
            assert "failed on-chain" in str(exc_info.value)
            assert "status: 0" in str(exc_info.value)
    
    def test_wait_for_confirmation_normalizes_tx_hash(self):
        """Test that tx_hash without 0x prefix is normalized."""
        # Arrange
        network = "base"
        rpc_endpoint = "https://mainnet.base.org"
        tx_hash_without_prefix = "0000000000000000000000000000000000000000000000000000000000000001"
        tx_hash_with_prefix = "0x" + tx_hash_without_prefix
        
        mock_receipt = {
            'transactionHash': tx_hash_with_prefix,
            'blockNumber': 12345,
            'status': 1,
            'gasUsed': 50000
        }
        
        with patch('backend.payment_executor.Web3') as mock_web3_class:
            mock_web3_instance = MagicMock()
            mock_web3_instance.is_connected.return_value = True
            mock_web3_instance.eth.contract.return_value = Mock()
            mock_web3_instance.eth.wait_for_transaction_receipt.return_value = mock_receipt
            mock_web3_class.return_value = mock_web3_instance
            mock_web3_class.HTTPProvider = Mock()
            mock_web3_class.to_checksum_address = lambda x: x
            
            executor = EVMPaymentExecutor(network, rpc_endpoint)
            
            # Act
            receipt = executor.wait_for_confirmation(tx_hash_without_prefix, timeout=5)
            
            # Assert
            assert receipt['status'] == 1
            # Verify it was called with normalized hash
            mock_web3_instance.eth.wait_for_transaction_receipt.assert_called_with(
                tx_hash_with_prefix, timeout=5, poll_latency=0.5
            )
    
    def test_wait_for_confirmation_respects_custom_timeout(self):
        """Test that custom timeout value is passed to wait_for_transaction_receipt."""
        # Arrange
        network = "base"
        rpc_endpoint = "https://mainnet.base.org"
        tx_hash = "0x0000000000000000000000000000000000000000000000000000000000000001"
        custom_timeout = 2
        
        with patch('backend.payment_executor.Web3') as mock_web3_class:
            mock_web3_instance = MagicMock()
            mock_web3_instance.is_connected.return_value = True
            mock_web3_instance.eth.contract.return_value = Mock()
            from web3.exceptions import TimeExhausted
            mock_web3_instance.eth.wait_for_transaction_receipt.side_effect = TimeExhausted(
                "Transaction is not in the chain after 2 seconds"
            )
            mock_web3_class.return_value = mock_web3_instance
            mock_web3_class.HTTPProvider = Mock()
            mock_web3_class.to_checksum_address = lambda x: x
            
            executor = EVMPaymentExecutor(network, rpc_endpoint)
            
            # Act & Assert
            with pytest.raises(TimeoutError) as exc_info:
                executor.wait_for_confirmation(tx_hash, timeout=custom_timeout)
            
            # Verify timeout message includes custom timeout
            assert f"not confirmed within {custom_timeout}s" in str(exc_info.value)
            # Verify wait_for_transaction_receipt was called with correct timeout
            mock_web3_instance.eth.wait_for_transaction_receipt.assert_called_once_with(
                tx_hash, timeout=custom_timeout, poll_latency=0.5
            )



class TestEVMPaymentExecutorExecutePayment:
    """Test EVMPaymentExecutor.execute_payment() method."""
    
    def test_execute_payment_success(self):
        """Test successful USDC payment execution."""
        # Arrange
        network = "base"
        rpc_endpoint = "https://mainnet.base.org"
        private_key = "0x0000000000000000000000000000000000000000000000000000000000000001"
        recipient = "0x0000000000000000000000000000000000000001"
        amount_usdc = 10.5
        
        with patch('backend.payment_executor.Web3') as mock_web3_class:
            # Setup mocks
            mock_web3_instance = MagicMock()
            mock_web3_instance.is_connected.return_value = True
            mock_web3_instance.eth.get_transaction_count.return_value = 5
            mock_web3_instance.eth.gas_price = 1000000000  # 1 gwei
            mock_web3_instance.eth.chain_id = 8453  # Base chain ID
            
            # Mock contract
            mock_contract = MagicMock()
            mock_transfer_func = MagicMock()
            mock_transfer_func.estimate_gas.return_value = 65000
            mock_transfer_func.build_transaction.return_value = {
                'from': '0xSenderAddress',
                'to': recipient,
                'value': 0,
                'nonce': 5,
                'gas': 78000,
                'gasPrice': 1000000000,
                'chainId': 8453,
                'data': '0x...'
            }
            mock_contract.functions.transfer.return_value = mock_transfer_func
            mock_web3_instance.eth.contract.return_value = mock_contract
            
            # Mock transaction sending - return HexBytes object
            class HexBytes:
                def __init__(self, data):
                    self.data = data
                def hex(self):
                    return '0x' + self.data.hex()
            
            mock_web3_instance.eth.send_raw_transaction.return_value = HexBytes(bytes.fromhex(
                '0000000000000000000000000000000000000000000000000000000000000001'
            ))
            
            mock_web3_class.return_value = mock_web3_instance
            mock_web3_class.HTTPProvider = Mock()
            mock_web3_class.to_checksum_address = lambda x: x if x.startswith('0x') else '0x' + x
            
            # Mock Account
            with patch('backend.payment_executor.Account') as mock_account_class:
                mock_account = MagicMock()
                mock_account.address = '0xSenderAddress'
                mock_signed_tx = MagicMock()
                mock_signed_tx.rawTransaction = bytes.fromhex('abcdef')
                mock_account.sign_transaction.return_value = mock_signed_tx
                mock_account_class.from_key.return_value = mock_account
                
                # Act
                executor = EVMPaymentExecutor(network, rpc_endpoint)
                tx_hash = executor.execute_payment(private_key, recipient, amount_usdc)
                
                # Assert
                assert tx_hash.startswith('0x')
                assert len(tx_hash) == 66  # 0x + 64 hex chars
                mock_transfer_func.estimate_gas.assert_called_once()
                mock_account.sign_transaction.assert_called_once()
                mock_web3_instance.eth.send_raw_transaction.assert_called_once()
    
    def test_execute_payment_with_private_key_without_prefix(self):
        """Test payment execution accepts private key without 0x prefix."""
        # Arrange
        network = "base"
        rpc_endpoint = "https://mainnet.base.org"
        private_key = "0000000000000000000000000000000000000000000000000000000000000001"  # No 0x
        recipient = "0x0000000000000000000000000000000000000001"
        amount_usdc = 5.0
        
        with patch('backend.payment_executor.Web3') as mock_web3_class:
            mock_web3_instance = MagicMock()
            mock_web3_instance.is_connected.return_value = True
            mock_web3_instance.eth.get_transaction_count.return_value = 0
            mock_web3_instance.eth.gas_price = 1000000000
            mock_web3_instance.eth.chain_id = 8453
            
            mock_contract = MagicMock()
            mock_transfer_func = MagicMock()
            mock_transfer_func.estimate_gas.return_value = 65000
            mock_transfer_func.build_transaction.return_value = {'nonce': 0}
            mock_contract.functions.transfer.return_value = mock_transfer_func
            mock_web3_instance.eth.contract.return_value = mock_contract
            mock_web3_instance.eth.send_raw_transaction.return_value = bytes(32)
            
            mock_web3_class.return_value = mock_web3_instance
            mock_web3_class.HTTPProvider = Mock()
            mock_web3_class.to_checksum_address = lambda x: x
            
            with patch('backend.payment_executor.Account') as mock_account_class:
                mock_account = MagicMock()
                mock_account.address = '0xSenderAddress'
                mock_signed_tx = MagicMock()
                mock_signed_tx.rawTransaction = bytes(32)
                mock_account.sign_transaction.return_value = mock_signed_tx
                mock_account_class.from_key.return_value = mock_account
                
                # Act
                executor = EVMPaymentExecutor(network, rpc_endpoint)
                tx_hash = executor.execute_payment(private_key, recipient, amount_usdc)
                
                # Assert
                # Verify Account.from_key was called with 0x-prefixed key
                mock_account_class.from_key.assert_called_once()
                called_key = mock_account_class.from_key.call_args[0][0]
                assert called_key.startswith('0x')
    
    def test_execute_payment_invalid_private_key(self):
        """Test payment execution fails with invalid private key."""
        # Arrange
        network = "base"
        rpc_endpoint = "https://mainnet.base.org"
        private_key = "invalid_key"
        recipient = "0x0000000000000000000000000000000000000001"
        amount_usdc = 5.0
        
        with patch('backend.payment_executor.Web3') as mock_web3_class:
            mock_web3_instance = MagicMock()
            mock_web3_instance.is_connected.return_value = True
            mock_web3_instance.eth.contract.return_value = MagicMock()
            mock_web3_class.return_value = mock_web3_instance
            mock_web3_class.HTTPProvider = Mock()
            mock_web3_class.to_checksum_address = lambda x: x
            
            with patch('backend.payment_executor.Account') as mock_account_class:
                mock_account_class.from_key.side_effect = Exception("Invalid key")
                
                # Act & Assert
                executor = EVMPaymentExecutor(network, rpc_endpoint)
                with pytest.raises(ValueError) as exc_info:
                    executor.execute_payment(private_key, recipient, amount_usdc)
                
                assert "Invalid private key" in str(exc_info.value)
    
    def test_execute_payment_invalid_recipient_address(self):
        """Test payment execution fails with invalid recipient address."""
        # Arrange
        network = "base"
        rpc_endpoint = "https://mainnet.base.org"
        private_key = "0x0000000000000000000000000000000000000000000000000000000000000001"
        recipient = "invalid_address"
        amount_usdc = 5.0
        
        with patch('backend.payment_executor.Web3') as mock_web3_class:
            mock_web3_instance = MagicMock()
            mock_web3_instance.is_connected.return_value = True
            mock_web3_instance.eth.contract.return_value = MagicMock()
            mock_web3_class.return_value = mock_web3_instance
            mock_web3_class.HTTPProvider = Mock()
            # Mock to_checksum_address to work for init but fail for invalid address
            def checksum_side_effect(addr):
                if addr.startswith('0x833') or addr.startswith('0x279'):  # USDC addresses
                    return addr
                raise Exception("Invalid address")
            mock_web3_class.to_checksum_address = Mock(side_effect=checksum_side_effect)
            
            with patch('backend.payment_executor.Account') as mock_account_class:
                mock_account = MagicMock()
                mock_account.address = '0xSenderAddress'
                mock_account_class.from_key.return_value = mock_account
                
                # Act & Assert
                executor = EVMPaymentExecutor(network, rpc_endpoint)
                with pytest.raises(ValueError) as exc_info:
                    executor.execute_payment(private_key, recipient, amount_usdc)
                
                assert "Invalid recipient address" in str(exc_info.value)
    
    def test_execute_payment_zero_amount(self):
        """Test payment execution fails with zero amount."""
        # Arrange
        network = "base"
        rpc_endpoint = "https://mainnet.base.org"
        private_key = "0x0000000000000000000000000000000000000000000000000000000000000001"
        recipient = "0x0000000000000000000000000000000000000001"
        amount_usdc = 0.0
        
        with patch('backend.payment_executor.Web3') as mock_web3_class:
            mock_web3_instance = MagicMock()
            mock_web3_instance.is_connected.return_value = True
            mock_web3_instance.eth.contract.return_value = MagicMock()
            mock_web3_class.return_value = mock_web3_instance
            mock_web3_class.HTTPProvider = Mock()
            mock_web3_class.to_checksum_address = lambda x: x
            
            with patch('backend.payment_executor.Account') as mock_account_class:
                mock_account = MagicMock()
                mock_account.address = '0xSenderAddress'
                mock_account_class.from_key.return_value = mock_account
                
                # Act & Assert
                executor = EVMPaymentExecutor(network, rpc_endpoint)
                with pytest.raises(ValueError) as exc_info:
                    executor.execute_payment(private_key, recipient, amount_usdc)
                
                assert "Amount must be positive" in str(exc_info.value)
    
    def test_execute_payment_negative_amount(self):
        """Test payment execution fails with negative amount."""
        # Arrange
        network = "base"
        rpc_endpoint = "https://mainnet.base.org"
        private_key = "0x0000000000000000000000000000000000000000000000000000000000000001"
        recipient = "0x0000000000000000000000000000000000000001"
        amount_usdc = -5.0
        
        with patch('backend.payment_executor.Web3') as mock_web3_class:
            mock_web3_instance = MagicMock()
            mock_web3_instance.is_connected.return_value = True
            mock_web3_instance.eth.contract.return_value = MagicMock()
            mock_web3_class.return_value = mock_web3_instance
            mock_web3_class.HTTPProvider = Mock()
            mock_web3_class.to_checksum_address = lambda x: x
            
            with patch('backend.payment_executor.Account') as mock_account_class:
                mock_account = MagicMock()
                mock_account.address = '0xSenderAddress'
                mock_account_class.from_key.return_value = mock_account
                
                # Act & Assert
                executor = EVMPaymentExecutor(network, rpc_endpoint)
                with pytest.raises(ValueError) as exc_info:
                    executor.execute_payment(private_key, recipient, amount_usdc)
                
                assert "Amount must be positive" in str(exc_info.value)
    
    def test_execute_payment_correct_usdc_decimals(self):
        """Test payment converts USDC amount to correct decimal units (6 decimals)."""
        # Arrange
        network = "base"
        rpc_endpoint = "https://mainnet.base.org"
        private_key = "0x0000000000000000000000000000000000000000000000000000000000000001"
        recipient = "0x0000000000000000000000000000000000000001"
        amount_usdc = 1.5  # Should convert to 1,500,000 units
        
        with patch('backend.payment_executor.Web3') as mock_web3_class:
            mock_web3_instance = MagicMock()
            mock_web3_instance.is_connected.return_value = True
            mock_web3_instance.eth.get_transaction_count.return_value = 0
            mock_web3_instance.eth.gas_price = 1000000000
            mock_web3_instance.eth.chain_id = 8453
            
            mock_contract = MagicMock()
            mock_transfer_func = MagicMock()
            mock_transfer_func.estimate_gas.return_value = 65000
            mock_transfer_func.build_transaction.return_value = {'nonce': 0}
            mock_contract.functions.transfer.return_value = mock_transfer_func
            mock_web3_instance.eth.contract.return_value = mock_contract
            mock_web3_instance.eth.send_raw_transaction.return_value = bytes(32)
            
            mock_web3_class.return_value = mock_web3_instance
            mock_web3_class.HTTPProvider = Mock()
            mock_web3_class.to_checksum_address = lambda x: x
            
            with patch('backend.payment_executor.Account') as mock_account_class:
                mock_account = MagicMock()
                mock_account.address = '0xSenderAddress'
                mock_signed_tx = MagicMock()
                mock_signed_tx.rawTransaction = bytes(32)
                mock_account.sign_transaction.return_value = mock_signed_tx
                mock_account_class.from_key.return_value = mock_account
                
                # Act
                executor = EVMPaymentExecutor(network, rpc_endpoint)
                executor.execute_payment(private_key, recipient, amount_usdc)
                
                # Assert
                # Verify transfer was called twice (once for estimate_gas, once for build_transaction)
                assert mock_contract.functions.transfer.call_count == 2
                # Check the arguments of the calls
                calls = mock_contract.functions.transfer.call_args_list
                # Both calls should have same arguments
                for call in calls:
                    assert call[0][0] == recipient
                    assert call[0][1] == 1500000  # 1.5 * 10^6


class TestEVMPaymentExecutorWaitForConfirmation:
    """Test EVMPaymentExecutor.wait_for_confirmation() method."""
    
    def test_wait_for_confirmation_success(self):
        """Test successful transaction confirmation."""
        # Arrange
        network = "base"
        rpc_endpoint = "https://mainnet.base.org"
        tx_hash = "0x0000000000000000000000000000000000000000000000000000000000000001"
        
        with patch('backend.payment_executor.Web3') as mock_web3_class:
            mock_web3_instance = MagicMock()
            mock_web3_instance.is_connected.return_value = True
            mock_web3_instance.eth.contract.return_value = MagicMock()
            
            # Mock receipt with successful status
            mock_receipt = {
                'transactionHash': tx_hash,
                'blockNumber': 12345,
                'status': 1,
                'gasUsed': 65000
            }
            mock_web3_instance.eth.wait_for_transaction_receipt.return_value = mock_receipt
            
            mock_web3_class.return_value = mock_web3_instance
            mock_web3_class.HTTPProvider = Mock()
            mock_web3_class.to_checksum_address = lambda x: x
            
            # Act
            executor = EVMPaymentExecutor(network, rpc_endpoint)
            receipt = executor.wait_for_confirmation(tx_hash, timeout=5)
            
            # Assert
            assert receipt['transactionHash'] == tx_hash
            assert receipt['blockNumber'] == 12345
            assert receipt['status'] == 1
    
    def test_wait_for_confirmation_timeout(self):
        """Test timeout when transaction not confirmed."""
        # Arrange
        network = "base"
        rpc_endpoint = "https://mainnet.base.org"
        tx_hash = "0x0000000000000000000000000000000000000000000000000000000000000001"
        
        with patch('backend.payment_executor.Web3') as mock_web3_class:
            mock_web3_instance = MagicMock()
            mock_web3_instance.is_connected.return_value = True
            mock_web3_instance.eth.contract.return_value = MagicMock()
            
            # Mock timeout from wait_for_transaction_receipt
            from web3.exceptions import TimeExhausted
            mock_web3_instance.eth.wait_for_transaction_receipt.side_effect = TimeExhausted(
                "Transaction is not in the chain after 1 seconds"
            )
            
            mock_web3_class.return_value = mock_web3_instance
            mock_web3_class.HTTPProvider = Mock()
            mock_web3_class.to_checksum_address = lambda x: x
            
            # Act & Assert
            executor = EVMPaymentExecutor(network, rpc_endpoint)
            with pytest.raises(TimeoutError) as exc_info:
                executor.wait_for_confirmation(tx_hash, timeout=1)
            
            assert "not confirmed within" in str(exc_info.value)
            assert tx_hash in str(exc_info.value)
    
    def test_wait_for_confirmation_transaction_failed(self):
        """Test handling of failed (reverted) transaction."""
        # Arrange
        network = "base"
        rpc_endpoint = "https://mainnet.base.org"
        tx_hash = "0x0000000000000000000000000000000000000000000000000000000000000001"
        
        with patch('backend.payment_executor.Web3') as mock_web3_class:
            mock_web3_instance = MagicMock()
            mock_web3_instance.is_connected.return_value = True
            mock_web3_instance.eth.contract.return_value = MagicMock()
            
            # Mock receipt with failed status
            mock_receipt = {
                'transactionHash': tx_hash,
                'blockNumber': 12345,
                'status': 0,  # Failed
                'gasUsed': 65000
            }
            mock_web3_instance.eth.wait_for_transaction_receipt.return_value = mock_receipt
            
            mock_web3_class.return_value = mock_web3_instance
            mock_web3_class.HTTPProvider = Mock()
            mock_web3_class.to_checksum_address = lambda x: x
            
            # Act & Assert
            executor = EVMPaymentExecutor(network, rpc_endpoint)
            with pytest.raises(ValueError) as exc_info:
                executor.wait_for_confirmation(tx_hash, timeout=5)
            
            assert "failed on-chain" in str(exc_info.value)
            assert tx_hash in str(exc_info.value)
    
    def test_wait_for_confirmation_invalid_tx_hash(self):
        """Test that invalid tx hash triggers timeout from wait_for_transaction_receipt."""
        # Arrange
        network = "base"
        rpc_endpoint = "https://mainnet.base.org"
        tx_hash = "invalid_hash"
        
        with patch('backend.payment_executor.Web3') as mock_web3_class:
            mock_web3_instance = MagicMock()
            mock_web3_instance.is_connected.return_value = True
            mock_web3_instance.eth.contract.return_value = MagicMock()
            # Mock timeout from wait_for_transaction_receipt
            from web3.exceptions import TimeExhausted
            mock_web3_instance.eth.wait_for_transaction_receipt.side_effect = TimeExhausted(
                "Transaction is not in the chain after 1 seconds"
            )
            mock_web3_class.return_value = mock_web3_instance
            mock_web3_class.HTTPProvider = Mock()
            mock_web3_class.to_checksum_address = lambda x: x
            
            # Act & Assert
            executor = EVMPaymentExecutor(network, rpc_endpoint)
            # Should timeout since invalid hash won't be found
            with pytest.raises(TimeoutError) as exc_info:
                executor.wait_for_confirmation(tx_hash, timeout=1)
            
            assert "not confirmed within" in str(exc_info.value)
    
    def test_wait_for_confirmation_polls_multiple_times(self):
        """Test that wait_for_transaction_receipt is called and returns receipt."""
        # Arrange
        network = "base"
        rpc_endpoint = "https://mainnet.base.org"
        tx_hash = "0x0000000000000000000000000000000000000000000000000000000000000001"
        
        with patch('backend.payment_executor.Web3') as mock_web3_class:
            mock_web3_instance = MagicMock()
            mock_web3_instance.is_connected.return_value = True
            mock_web3_instance.eth.contract.return_value = MagicMock()
            
            mock_receipt = {
                'transactionHash': tx_hash,
                'blockNumber': 12345,
                'status': 1,
                'gasUsed': 65000
            }
            mock_web3_instance.eth.wait_for_transaction_receipt.return_value = mock_receipt
            
            mock_web3_class.return_value = mock_web3_instance
            mock_web3_class.HTTPProvider = Mock()
            mock_web3_class.to_checksum_address = lambda x: x
            
            # Act
            executor = EVMPaymentExecutor(network, rpc_endpoint)
            receipt = executor.wait_for_confirmation(tx_hash, timeout=5)
            
            # Assert
            assert receipt['status'] == 1
            mock_web3_instance.eth.wait_for_transaction_receipt.assert_called_once_with(
                tx_hash, timeout=5, poll_latency=0.5
            )
