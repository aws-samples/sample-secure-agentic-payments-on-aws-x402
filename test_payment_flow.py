#!/usr/bin/env python3
"""
Test script to demonstrate the Payment Governor flow.
This simulates a 402 payment scenario without needing a real API.
"""

import json
from decimal import Decimal
from backend.x402_protocol import X402PaymentRequest, X402PaymentProof
from backend.payment_executor import EVMPaymentExecutor
from backend.allowlist_validator import AllowlistValidator
from backend.budget_manager import BudgetManager
from backend.payment_orchestrator import PaymentOrchestrator
import boto3
from moto import mock_aws

# Test configuration
TEST_CONFIG = {
    "target_url": "https://api.example.com/premium-data",
    "payment_amount": "0.1",  # 0.1 USDC
    "recipient_address": "0x0000000000000000000000000000000000000001",  # Example recipient (40 hex chars)
    "network": "base",  # or "polygon"
    "agent_id": "test-agent-001",
    "max_payment": "1.0",  # Agent willing to pay up to 1 USDC
}

def simulate_402_response():
    """Simulate an API returning 402 Payment Required"""
    return {
        "X-Payment-Amount": TEST_CONFIG["payment_amount"],
        "X-Payment-Recipient": TEST_CONFIG["recipient_address"],
        "X-Payment-Token": "USDC",
        "X-Payment-Network": TEST_CONFIG["network"],
    }

def test_payment_parsing():
    """Test 1: Parse 402 payment headers"""
    print("\n" + "="*60)
    print("TEST 1: Parsing 402 Payment Headers")
    print("="*60)
    
    headers = simulate_402_response()
    print(f"\nAPI returned 402 with headers:")
    for key, value in headers.items():
        print(f"  {key}: {value}")
    
    parser = X402PaymentRequest(headers)
    is_valid, error = parser.validate()
    
    print(f"\nValidation result: {'✓ VALID' if is_valid else '✗ INVALID'}")
    if not is_valid:
        print(f"Error: {error}")
    else:
        print(f"  Amount: {parser.amount} USDC")
        print(f"  Recipient: {parser.recipient}")
        print(f"  Network: {parser.network}")
    
    return is_valid

def test_allowlist_validation():
    """Test 2: Check if URL is in allowlist"""
    print("\n" + "="*60)
    print("TEST 2: URL Allowlist Validation")
    print("="*60)
    
    print(f"\nChecking URL: {TEST_CONFIG['target_url']}")
    print("\nNOTE: In production, this checks DynamoDB.")
    print("For this test, we'll simulate an allowed URL.")
    
    # Simulate allowlist check
    is_allowed = True  # In production, this queries DynamoDB
    
    print(f"\nAllowlist result: {'✓ ALLOWED' if is_allowed else '✗ REJECTED'}")
    return is_allowed

def test_budget_check():
    """Test 3: Check agent's daily budget"""
    print("\n" + "="*60)
    print("TEST 3: Budget Validation")
    print("="*60)
    
    daily_limit = Decimal("100.0")
    current_spent = Decimal("5.0")
    payment_amount = Decimal(TEST_CONFIG["payment_amount"])
    
    print(f"\nAgent: {TEST_CONFIG['agent_id']}")
    print(f"Daily limit: {daily_limit} USDC")
    print(f"Already spent today: {current_spent} USDC")
    print(f"Requested payment: {payment_amount} USDC")
    print(f"Remaining budget: {daily_limit - current_spent} USDC")
    
    has_budget = (current_spent + payment_amount) <= daily_limit
    
    print(f"\nBudget check: {'✓ APPROVED' if has_budget else '✗ EXCEEDED'}")
    return has_budget

def test_payment_execution():
    """Test 4: Show what would happen during payment execution"""
    print("\n" + "="*60)
    print("TEST 4: Payment Execution (Simulation)")
    print("="*60)
    
    print(f"\nYour wallet would:")
    print(f"  1. Sign a USDC transfer transaction")
    print(f"  2. Send {TEST_CONFIG['payment_amount']} USDC")
    print(f"  3. To recipient: {TEST_CONFIG['recipient_address']}")
    print(f"  4. On network: {TEST_CONFIG['network']}")
    
    print(f"\nTransaction details:")
    print(f"  Token: USDC (ERC-20)")
    print(f"  Amount: {TEST_CONFIG['payment_amount']} USDC")
    print(f"  Gas: ~0.0001 ETH (estimated)")
    
    # Simulate transaction
    mock_tx_hash = "0x0000000000000000000000000000000000000000000000000000000000000001"
    mock_block = 12345678
    
    print(f"\n✓ Transaction broadcast (simulated)")
    print(f"  TX Hash: {mock_tx_hash}")
    print(f"  Block: {mock_block}")
    
    return mock_tx_hash, mock_block

def test_payment_proof():
    """Test 5: Generate payment proof for API retry"""
    print("\n" + "="*60)
    print("TEST 5: Payment Proof Generation")
    print("="*60)
    
    mock_tx_hash, mock_block = test_payment_execution()
    
    # Create mock receipt
    mock_receipt = {
        "transactionHash": mock_tx_hash,
        "blockNumber": mock_block,
        "status": 1
    }
    
    proof = X402PaymentProof(mock_receipt, TEST_CONFIG["network"])
    proof_header = proof.to_header_value()
    
    print(f"\nPayment proof generated:")
    print(f"  Header: X-Payment-Proof")
    print(f"  Value: {proof_header[:50]}... (base64 encoded)")
    
    # Decode to show contents
    import base64
    decoded = json.loads(base64.b64decode(proof_header))
    print(f"\nProof contents:")
    print(f"  Transaction: {decoded['tx_hash']}")
    print(f"  Block: {decoded['block']}")
    print(f"  Chain ID: {decoded['chain_id']}")
    print(f"  Timestamp: {decoded['timestamp']}")
    
    return proof_header

def main():
    """Run all tests"""
    print("\n" + "="*60)
    print("PAYMENT GOVERNOR TEST FLOW")
    print("="*60)
    print("\nThis simulates what happens when a Bedrock Agent")
    print("encounters a 402 Payment Required response.")
    
    # Run tests
    if not test_payment_parsing():
        print("\n✗ Payment parsing failed!")
        return
    
    if not test_allowlist_validation():
        print("\n✗ URL not in allowlist!")
        return
    
    if not test_budget_check():
        print("\n✗ Insufficient budget!")
        return
    
    proof = test_payment_proof()
    
    print("\n" + "="*60)
    print("FINAL STEP: API Retry with Proof")
    print("="*60)
    print(f"\nThe agent would now retry the API request:")
    print(f"  URL: {TEST_CONFIG['target_url']}")
    print(f"  Header: X-Payment-Proof: {proof[:30]}...")
    print(f"\nThe API would:")
    print(f"  1. Verify the payment proof on-chain")
    print(f"  2. Check the transaction is confirmed")
    print(f"  3. Return the premium data")
    
    print("\n" + "="*60)
    print("✓ TEST COMPLETE")
    print("="*60)
    print("\nSUMMARY:")
    print(f"  • Payment amount: {TEST_CONFIG['payment_amount']} USDC")
    print(f"  • Recipient: {TEST_CONFIG['recipient_address']}")
    print(f"  • Network: {TEST_CONFIG['network']}")
    print(f"  • Your wallet would be charged: {TEST_CONFIG['payment_amount']} USDC + gas")
    print(f"  • Recipient would receive: {TEST_CONFIG['payment_amount']} USDC")

if __name__ == "__main__":
    main()
