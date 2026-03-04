#!/usr/bin/env python3
"""
Validate the Bedrock Agent action schema against OpenAPI 3.0 specification.

This script checks that the action schema is properly formatted and contains
all required fields for Bedrock Agent integration.
"""

import json
import sys
from pathlib import Path


def validate_action_schema(schema_path: str) -> tuple[bool, list[str]]:
    """
    Validate the action schema structure.
    
    Args:
        schema_path: Path to the action schema JSON file
        
    Returns:
        Tuple of (is_valid, list of error messages)
    """
    errors = []
    
    try:
        with open(schema_path, 'r') as f:
            schema = json.load(f)
    except json.JSONDecodeError as e:
        return False, [f"Invalid JSON: {e}"]
    except FileNotFoundError:
        return False, [f"File not found: {schema_path}"]
    
    # Check OpenAPI version
    if 'openapi' not in schema:
        errors.append("Missing 'openapi' field")
    elif not schema['openapi'].startswith('3.0'):
        errors.append(f"Invalid OpenAPI version: {schema['openapi']} (expected 3.0.x)")
    
    # Check info section
    if 'info' not in schema:
        errors.append("Missing 'info' section")
    else:
        info = schema['info']
        if 'title' not in info:
            errors.append("Missing 'info.title'")
        if 'version' not in info:
            errors.append("Missing 'info.version'")
    
    # Check paths section
    if 'paths' not in schema:
        errors.append("Missing 'paths' section")
        return len(errors) == 0, errors
    
    paths = schema['paths']
    if not paths:
        errors.append("'paths' section is empty")
        return len(errors) == 0, errors
    
    # Check executePayment operation
    if '/execute-payment' not in paths:
        errors.append("Missing '/execute-payment' path")
        return len(errors) == 0, errors
    
    execute_payment = paths['/execute-payment']
    if 'post' not in execute_payment:
        errors.append("Missing POST method for '/execute-payment'")
        return len(errors) == 0, errors
    
    operation = execute_payment['post']
    
    # Check operation fields
    required_operation_fields = ['summary', 'description', 'operationId', 'requestBody', 'responses']
    for field in required_operation_fields:
        if field not in operation:
            errors.append(f"Missing '{field}' in executePayment operation")
    
    # Check request body
    if 'requestBody' in operation:
        request_body = operation['requestBody']
        if 'content' not in request_body:
            errors.append("Missing 'content' in requestBody")
        elif 'application/json' not in request_body['content']:
            errors.append("Missing 'application/json' content type in requestBody")
        else:
            json_content = request_body['content']['application/json']
            if 'schema' not in json_content:
                errors.append("Missing schema in requestBody")
            else:
                schema_obj = json_content['schema']
                if 'properties' not in schema_obj:
                    errors.append("Missing properties in requestBody schema")
                else:
                    properties = schema_obj['properties']
                    
                    # Check required input parameters
                    if 'target_url' not in properties:
                        errors.append("Missing 'target_url' parameter in requestBody")
                    else:
                        target_url = properties['target_url']
                        if target_url.get('type') != 'string':
                            errors.append("'target_url' must be of type 'string'")
                        if target_url.get('format') != 'uri':
                            errors.append("'target_url' must have format 'uri'")
                    
                    if 'max_payment_amount' not in properties:
                        errors.append("Missing 'max_payment_amount' parameter in requestBody")
                    else:
                        max_amount = properties['max_payment_amount']
                        if max_amount.get('type') != 'number':
                            errors.append("'max_payment_amount' must be of type 'number'")
                
                # Check required fields
                if 'required' not in schema_obj:
                    errors.append("Missing 'required' array in requestBody schema")
                else:
                    required = schema_obj['required']
                    if 'target_url' not in required:
                        errors.append("'target_url' must be in required array")
                    if 'max_payment_amount' not in required:
                        errors.append("'max_payment_amount' must be in required array")
    
    # Check responses
    if 'responses' in operation:
        responses = operation['responses']
        
        # Check for success response (200)
        if '200' not in responses:
            errors.append("Missing '200' success response")
        else:
            success_response = responses['200']
            if 'content' not in success_response:
                errors.append("Missing 'content' in 200 response")
            elif 'application/json' not in success_response['content']:
                errors.append("Missing 'application/json' in 200 response")
            else:
                json_content = success_response['content']['application/json']
                if 'schema' not in json_content:
                    errors.append("Missing schema in 200 response")
                else:
                    response_schema = json_content['schema']
                    if 'properties' not in response_schema:
                        errors.append("Missing properties in 200 response schema")
                    else:
                        props = response_schema['properties']
                        required_props = ['success', 'api_response', 'transaction_hash', 'amount_paid']
                        for prop in required_props:
                            if prop not in props:
                                errors.append(f"Missing '{prop}' in 200 response schema")
        
        # Check for error responses (400, 500)
        for status_code in ['400', '500']:
            if status_code not in responses:
                errors.append(f"Missing '{status_code}' error response")
            else:
                error_response = responses[status_code]
                if 'content' in error_response and 'application/json' in error_response['content']:
                    json_content = error_response['content']['application/json']
                    if 'schema' in json_content:
                        error_schema = json_content['schema']
                        if 'properties' in error_schema:
                            props = error_schema['properties']
                            required_error_props = ['success', 'error', 'error_code', 'error_category']
                            for prop in required_error_props:
                                if prop not in props:
                                    errors.append(f"Missing '{prop}' in {status_code} response schema")
    
    return len(errors) == 0, errors


def main():
    """Main entry point."""
    schema_path = Path(__file__).parent.parent / 'infrastructure' / 'bedrock_agent_action_schema.json'
    
    print(f"Validating action schema: {schema_path}")
    print("-" * 80)
    
    is_valid, errors = validate_action_schema(str(schema_path))
    
    if is_valid:
        print("✅ Action schema is valid!")
        print("\nSchema contains:")
        print("  - OpenAPI 3.0 specification")
        print("  - executePayment operation")
        print("  - Required input parameters: target_url, max_payment_amount")
        print("  - Success response (200) with api_response, transaction_hash, amount_paid")
        print("  - Error responses (400, 500) with error details")
        print("\n✅ Schema satisfies Requirement 9.1")
        return 0
    else:
        print("❌ Action schema validation failed!")
        print("\nErrors found:")
        for i, error in enumerate(errors, 1):
            print(f"  {i}. {error}")
        return 1


if __name__ == '__main__':
    sys.exit(main())
