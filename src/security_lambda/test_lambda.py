#!/usr/bin/env python3
"""Test Security Lambda with sample Bedrock Agent event"""

import boto3
import json
import sys

def test_lambda():
    """Test Lambda directly with test event"""
    try:
        # Load Lambda config
        try:
            with open("lambda-config.json", "r") as f:
                lambda_config = json.load(f)
            function_name = lambda_config["function_name"]
        except FileNotFoundError:
            function_name = "SecurityMCPToolsLambda"
        
        # Initialize Lambda client
        lambda_client = boto3.client('lambda', region_name='us-east-1')
        
        # Create test event (Bedrock Agent format)
        test_event = {
            "actionGroup": "check_security_services",
            "apiPath": "/security/check",
            "httpMethod": "POST",
            "parameters": [
                {"name": "region", "value": "us-east-1"},
                {"name": "services", "value": ["guardduty", "securityhub"]}
            ],
            "requestBody": {
                "content": {
                    "application/json": {
                        "properties": []
                    }
                }
            }
        }
        
        print(f"Testing Lambda function: {function_name}")
        print(f"Test event: {json.dumps(test_event, indent=2)}")
        
        # Invoke Lambda
        response = lambda_client.invoke(
            FunctionName=function_name,
            InvocationType='RequestResponse',
            Payload=json.dumps(test_event)
        )
        
        # Parse response
        response_payload = json.loads(response['Payload'].read())
        
        print(f"✅ Lambda test completed")
        print(f"Status Code: {response['StatusCode']}")
        print(f"Response: {json.dumps(response_payload, indent=2)}")
        
        return response['StatusCode'] == 200
        
    except Exception as e:
        print(f"ERROR testing Lambda: {e}")
        return False

if __name__ == "__main__":
    success = test_lambda()
    sys.exit(0 if success else 1)
