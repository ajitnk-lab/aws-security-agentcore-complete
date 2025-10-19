#!/usr/bin/env python3
"""Update Lambda with requests library included"""

import os
import zipfile
import tempfile
import subprocess
import boto3

def update_lambda_with_requests():
    """Update Lambda with requests library"""
    
    try:
        print("📦 Creating Lambda deployment package with requests library...")
        
        # Create temporary directory
        with tempfile.TemporaryDirectory() as temp_dir:
            print(f"Working in: {temp_dir}")
            
            # Install requests to temp directory
            print("Installing requests library...")
            subprocess.run([
                "pip", "install", "requests", "-t", temp_dir
            ], check=True)
            
            # Create the Lambda function code (simplified version without OAuth for now)
            lambda_code = '''
import json
import os

def lambda_handler(event, context):
    """Simplified Lambda handler for testing"""
    
    print(f"Received event: {json.dumps(event, indent=2)}")
    
    # Extract parameters
    operation_id = event.get('actionGroup', '')
    parameters = event.get('parameters', [])
    
    print(f"Operation: {operation_id}")
    print(f"Parameters: {parameters}")
    
    # For now, return a mock response to test the format
    mock_result = {
        "operation": operation_id,
        "parameters": parameters,
        "status": "success",
        "message": "Lambda is working! (Mock response - Gateway connection needed)",
        "tools_available": [
            "CheckSecurityServices",
            "GetSecurityFindings", 
            "CheckStorageEncryption",
            "CheckNetworkSecurity",
            "ListServicesInRegion",
            "GetStoredSecurityContext"
        ]
    }
    
    # Return properly formatted response
    return {
        'messageVersion': '1.0',
        'response': {
            'actionGroup': event.get('actionGroup', ''),
            'apiPath': event.get('apiPath', ''),
            'httpMethod': event.get('httpMethod', ''),
            'httpStatusCode': 200,
            'responseBody': {
                'application/json': {
                    'body': json.dumps(mock_result)
                }
            }
        }
    }
'''
            
            # Write Lambda function
            with open(f"{temp_dir}/lambda_function.py", "w") as f:
                f.write(lambda_code)
            
            # Create deployment zip
            zip_path = f"{temp_dir}/deployment.zip"
            with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zip_file:
                # Add all files from temp directory
                for root, dirs, files in os.walk(temp_dir):
                    for file in files:
                        if file != 'deployment.zip':  # Don't include the zip itself
                            file_path = os.path.join(root, file)
                            arc_name = os.path.relpath(file_path, temp_dir)
                            zip_file.write(file_path, arc_name)
            
            # Read zip file
            with open(zip_path, 'rb') as f:
                zip_content = f.read()
            
            print(f"📦 Deployment package created: {len(zip_content)} bytes")
            
            # Update Lambda
            lambda_client = boto3.client('lambda', region_name='us-east-1')
            
            print("🚀 Updating Lambda function...")
            response = lambda_client.update_function_code(
                FunctionName='SecurityMCPToolsLambda',
                ZipFile=zip_content
            )
            
            print("✅ Lambda updated successfully")
            print(f"Function ARN: {response['FunctionArn']}")
            print(f"Code Size: {response['CodeSize']} bytes")
            
            return True
            
    except Exception as e:
        print(f"❌ Failed to update Lambda: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = update_lambda_with_requests()
    if success:
        print("\n✅ SUCCESS: Lambda updated with requests library")
        print("Lambda now has a working mock response for testing")
    else:
        print("\n❌ FAILED: Lambda update failed")
