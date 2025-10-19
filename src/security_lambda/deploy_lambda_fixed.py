#!/usr/bin/env python3
"""Deploy Security Lambda with IAM role propagation fix"""

import boto3
import json
import zipfile
import os
import sys
import subprocess
import time

def deploy_lambda():
    """Deploy Lambda using boto3 with IAM role propagation fix"""
    try:
        # Create deployment package
        zip_path = create_deployment_package()
        if not zip_path:
            return False
        
        # Initialize boto3 client
        lambda_client = boto3.client('lambda', region_name='us-east-1')
        iam_client = boto3.client('iam', region_name='us-east-1')
        
        # Create IAM role for Lambda
        role_name = "SecurityLambdaRole"
        trust_policy = {
            "Version": "2012-10-17",
            "Statement": [
                {
                    "Effect": "Allow",
                    "Principal": {"Service": "lambda.amazonaws.com"},
                    "Action": "sts:AssumeRole"
                }
            ]
        }
        
        try:
            role_response = iam_client.create_role(
                RoleName=role_name,
                AssumeRolePolicyDocument=json.dumps(trust_policy),
                Description="Role for Security Lambda"
            )
            role_arn = role_response['Role']['Arn']
            print(f"✅ Created IAM role: {role_arn}")
            
            # Wait for role propagation
            print("⏳ Waiting 10 seconds for IAM role propagation...")
            time.sleep(10)
            
        except iam_client.exceptions.EntityAlreadyExistsException:
            role_response = iam_client.get_role(RoleName=role_name)
            role_arn = role_response['Role']['Arn']
            print(f"✅ Using existing IAM role: {role_arn}")
        
        # Attach basic execution policy
        try:
            iam_client.attach_role_policy(
                RoleName=role_name,
                PolicyArn="arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole"
            )
        except:
            pass  # Policy might already be attached
        
        # Read zip file
        with open(zip_path, 'rb') as f:
            zip_content = f.read()
        
        # Create or update Lambda function
        function_name = "SecurityMCPToolsLambda"
        
        try:
            # Try to create new function
            response = lambda_client.create_function(
                FunctionName=function_name,
                Runtime='python3.9',
                Role=role_arn,
                Handler='gateway_proxy_lambda.lambda_handler',
                Code={'ZipFile': zip_content},
                Description='Security Lambda for Bedrock Agent to AgentCore Gateway',
                Timeout=30,
                Environment={
                    'Variables': {
                        'GATEWAY_URL': 'PLACEHOLDER_GATEWAY_URL',
                        'COGNITO_CLIENT_ID': 'PLACEHOLDER_CLIENT_ID',
                        'COGNITO_CLIENT_SECRET': 'PLACEHOLDER_CLIENT_SECRET',
                        'COGNITO_TOKEN_ENDPOINT': 'PLACEHOLDER_TOKEN_ENDPOINT'
                    }
                }
            )
            print(f"✅ Created Lambda function: {response['FunctionArn']}")
            
        except lambda_client.exceptions.ResourceConflictException:
            # Function exists, update it
            response = lambda_client.update_function_code(
                FunctionName=function_name,
                ZipFile=zip_content
            )
            print(f"✅ Updated Lambda function: {response['FunctionArn']}")
        
        # Save Lambda ARN for later use
        lambda_arn = response['FunctionArn']
        with open("lambda-config.json", "w") as f:
            json.dump({
                "function_name": function_name,
                "function_arn": lambda_arn,
                "role_arn": role_arn
            }, f, indent=2)
        
        print("💾 Saved lambda-config.json")
        return True
        
    except Exception as e:
        print(f"ERROR deploying Lambda: {e}")
        return False

def create_deployment_package():
    """Create Lambda deployment package with requests library"""
    try:
        print("Creating Lambda deployment package...")
        
        # Create temp directory for package
        package_dir = "/tmp/lambda_package"
        os.makedirs(package_dir, exist_ok=True)
        
        # Install requests library
        print("Installing requests library...")
        subprocess.run([
            sys.executable, "-m", "pip", "install", 
            "requests", "-t", package_dir
        ], check=True)
        
        # Copy Lambda function
        lambda_file = "gateway_proxy_lambda.py"
        if not os.path.exists(lambda_file):
            print(f"ERROR: {lambda_file} not found")
            return None
        
        # Copy to package directory
        subprocess.run(["cp", lambda_file, package_dir], check=True)
        
        # Create zip file
        zip_path = "/tmp/security_lambda.zip"
        with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
            for root, dirs, files in os.walk(package_dir):
                for file in files:
                    file_path = os.path.join(root, file)
                    arcname = os.path.relpath(file_path, package_dir)
                    zipf.write(file_path, arcname)
        
        print(f"✅ Created deployment package: {zip_path}")
        return zip_path
        
    except Exception as e:
        print(f"ERROR creating package: {e}")
        return None

if __name__ == "__main__":
    success = deploy_lambda()
    sys.exit(0 if success else 1)
