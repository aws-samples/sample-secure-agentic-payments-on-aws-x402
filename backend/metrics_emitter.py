"""
CloudWatch metrics emission for payment system monitoring.

This module provides metrics tracking for payment success rates, latency,
and other operational metrics to enable monitoring and alerting.
"""

import time
import boto3
from decimal import Decimal
from typing import Optional
from botocore.exceptions import ClientError
import logging


logger = logging.getLogger(__name__)


class MetricsEmitter:
    """
    Emit CloudWatch metrics for payment system monitoring.
    
    Tracks payment success/failure rates, latency, and operational metrics
    to enable monitoring, alerting, and performance analysis.
    """
    
    def __init__(self, namespace: str = "PaymentGovernor", region_name: str = "us-east-1"):
        """
        Initialize MetricsEmitter.
        
        Args:
            namespace: CloudWatch metrics namespace
            region_name: AWS region for CloudWatch
        """
        self.namespace = namespace
        self.region_name = region_name
        self._client = None
    
    @property
    def client(self):
        """Lazy initialization of CloudWatch client."""
        if self._client is None:
            self._client = boto3.client('cloudwatch', region_name=self.region_name)
        return self._client
    
    def emit_payment_success(
        self,
        agent_id: str,
        amount: Decimal,
        network: str,
        latency_seconds: float
    ) -> None:
        """
        Emit metrics for successful payment.
        
        Args:
            agent_id: Bedrock Agent identifier
            amount: Payment amount in USDC
            network: Network name (base, polygon)
            latency_seconds: Time taken to complete payment
        """
        try:
            timestamp = time.time()
            
            metric_data = [
                {
                    'MetricName': 'PaymentSuccess',
                    'Dimensions': [
                        {'Name': 'AgentId', 'Value': agent_id},
                        {'Name': 'Network', 'Value': network}
                    ],
                    'Value': 1.0,
                    'Unit': 'Count',
                    'Timestamp': timestamp
                },
                {
                    'MetricName': 'PaymentAmount',
                    'Dimensions': [
                        {'Name': 'AgentId', 'Value': agent_id},
                        {'Name': 'Network', 'Value': network}
                    ],
                    'Value': float(amount),
                    'Unit': 'None',
                    'Timestamp': timestamp
                },
                {
                    'MetricName': 'PaymentLatency',
                    'Dimensions': [
                        {'Name': 'AgentId', 'Value': agent_id},
                        {'Name': 'Network', 'Value': network}
                    ],
                    'Value': latency_seconds,
                    'Unit': 'Seconds',
                    'Timestamp': timestamp
                }
            ]
            
            self.client.put_metric_data(
                Namespace=self.namespace,
                MetricData=metric_data
            )
            
        except ClientError as e:
            logger.error(f"Failed to emit success metrics: {e}")
    
    def emit_payment_failure(
        self,
        agent_id: str,
        network: str,
        error_category: str,
        reason: str
    ) -> None:
        """
        Emit metrics for failed payment.
        
        Args:
            agent_id: Bedrock Agent identifier
            network: Network name (base, polygon)
            error_category: Category of error (validation, infrastructure, payment)
            reason: Failure reason
        """
        try:
            timestamp = time.time()
            
            metric_data = [
                {
                    'MetricName': 'PaymentFailure',
                    'Dimensions': [
                        {'Name': 'AgentId', 'Value': agent_id},
                        {'Name': 'Network', 'Value': network},
                        {'Name': 'ErrorCategory', 'Value': error_category}
                    ],
                    'Value': 1.0,
                    'Unit': 'Count',
                    'Timestamp': timestamp
                }
            ]
            
            self.client.put_metric_data(
                Namespace=self.namespace,
                MetricData=metric_data
            )
            
        except ClientError as e:
            logger.error(f"Failed to emit failure metrics: {e}")
    
    def emit_success_rate(
        self,
        agent_id: str,
        success_count: int,
        total_count: int,
        time_window_seconds: int = 300
    ) -> None:
        """
        Emit payment success rate metric.
        
        Args:
            agent_id: Bedrock Agent identifier
            success_count: Number of successful payments
            total_count: Total number of payment attempts
            time_window_seconds: Time window for calculation (default 5 minutes)
        """
        if total_count == 0:
            return
        
        try:
            success_rate = (success_count / total_count) * 100.0
            
            metric_data = [
                {
                    'MetricName': 'PaymentSuccessRate',
                    'Dimensions': [
                        {'Name': 'AgentId', 'Value': agent_id}
                    ],
                    'Value': success_rate,
                    'Unit': 'Percent',
                    'Timestamp': time.time()
                }
            ]
            
            self.client.put_metric_data(
                Namespace=self.namespace,
                MetricData=metric_data
            )
            
        except ClientError as e:
            logger.error(f"Failed to emit success rate metrics: {e}")
    
    def emit_budget_exhaustion(
        self,
        agent_id: str,
        spent_amount: Decimal,
        daily_limit: Decimal
    ) -> None:
        """
        Emit metric when agent budget is exhausted.
        
        Args:
            agent_id: Bedrock Agent identifier
            spent_amount: Amount spent today
            daily_limit: Daily spending limit
        """
        try:
            metric_data = [
                {
                    'MetricName': 'BudgetExhausted',
                    'Dimensions': [
                        {'Name': 'AgentId', 'Value': agent_id}
                    ],
                    'Value': 1.0,
                    'Unit': 'Count',
                    'Timestamp': time.time()
                },
                {
                    'MetricName': 'BudgetUtilization',
                    'Dimensions': [
                        {'Name': 'AgentId', 'Value': agent_id}
                    ],
                    'Value': float((spent_amount / daily_limit) * 100),
                    'Unit': 'Percent',
                    'Timestamp': time.time()
                }
            ]
            
            self.client.put_metric_data(
                Namespace=self.namespace,
                MetricData=metric_data
            )
            
        except ClientError as e:
            logger.error(f"Failed to emit budget exhaustion metrics: {e}")
    
    def emit_allowlist_rejection(
        self,
        agent_id: str,
        target_url: str
    ) -> None:
        """
        Emit metric when payment is rejected due to allowlist.
        
        Args:
            agent_id: Bedrock Agent identifier
            target_url: URL that was rejected
        """
        try:
            metric_data = [
                {
                    'MetricName': 'AllowlistRejection',
                    'Dimensions': [
                        {'Name': 'AgentId', 'Value': agent_id}
                    ],
                    'Value': 1.0,
                    'Unit': 'Count',
                    'Timestamp': time.time()
                }
            ]
            
            self.client.put_metric_data(
                Namespace=self.namespace,
                MetricData=metric_data
            )
            
        except ClientError as e:
            logger.error(f"Failed to emit allowlist rejection metrics: {e}")
    
    def emit_latency_warning(
        self,
        agent_id: str,
        operation: str,
        latency_seconds: float,
        threshold_seconds: float = 5.0
    ) -> None:
        """
        Emit metric when operation exceeds latency threshold.
        
        Args:
            agent_id: Bedrock Agent identifier
            operation: Operation that exceeded threshold
            latency_seconds: Actual latency
            threshold_seconds: Threshold that was exceeded
        """
        try:
            metric_data = [
                {
                    'MetricName': 'LatencyWarning',
                    'Dimensions': [
                        {'Name': 'AgentId', 'Value': agent_id},
                        {'Name': 'Operation', 'Value': operation}
                    ],
                    'Value': 1.0,
                    'Unit': 'Count',
                    'Timestamp': time.time()
                },
                {
                    'MetricName': 'OperationLatency',
                    'Dimensions': [
                        {'Name': 'AgentId', 'Value': agent_id},
                        {'Name': 'Operation', 'Value': operation}
                    ],
                    'Value': latency_seconds,
                    'Unit': 'Seconds',
                    'Timestamp': time.time()
                }
            ]
            
            self.client.put_metric_data(
                Namespace=self.namespace,
                MetricData=metric_data
            )
            
        except ClientError as e:
            logger.error(f"Failed to emit latency warning metrics: {e}")
