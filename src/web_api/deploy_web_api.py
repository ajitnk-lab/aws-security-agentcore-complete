#!/usr/bin/env python3
"""Deploy Web API Lambda and API Gateway"""

import boto3
import json
import zipfile
import os
import sys
import subprocess

def create_web_api_package():
    """Create Web API Lambda deployment package"""
    try:
        print("Creating Web API Lambda deployment package...")
        
        # Create temp directory for package
        package_dir = "/tmp/web_api_package"
        os.makedirs(package_dir, exist_ok=True)
        
        # Copy Lambda function
        lambda_file = "web_api_lambda.py"
        if not os.path.exists(lambda_file):
            print(f"ERROR: {lambda_file} not found")
            return None
        
        # Copy to package directory
        subprocess.run(["cp", lambda_file, package_dir], check=True)
        
        # Create zip file
        zip_path = "/tmp/web_api_lambda.zip"
        with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
            for root, dirs, files in os.walk(package_dir):
                for file in files:
                    file_path = os.path.join(root, file)
                    arcname = os.path.relpath(file_path, package_dir)
                    zipf.write(file_path, arcname)
        
        print(f"✅ Created Web API package: {zip_path}")
        return zip_path
        
    except Exception as e:
        print(f"ERROR creating package: {e}")
        return None

def deploy_web_api():
    """Deploy Web API Lambda and API Gateway"""
    try:
        # Create deployment package
        zip_path = create_web_api_package()
        if not zip_path:
            return False
        
        # Initialize clients
        lambda_client = boto3.client('lambda', region_name='us-east-1')
        iam_client = boto3.client('iam', region_name='us-east-1')
        apigateway_client = boto3.client('apigateway', region_name='us-east-1')
        
        # Create IAM role for Web API Lambda
        role_name = "WebAPILambdaRole"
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
                Description="Role for Web API Lambda"
            )
            role_arn = role_response['Role']['Arn']
            print(f"✅ Created IAM role: {role_arn}")
        except iam_client.exceptions.EntityAlreadyExistsException:
            role_response = iam_client.get_role(RoleName=role_name)
            role_arn = role_response['Role']['Arn']
            print(f"✅ Using existing IAM role: {role_arn}")
        
        # Attach policies
        policies = [
            "arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole",
            "arn:aws:iam::aws:policy/AmazonBedrockFullAccess"
        ]
        
        for policy_arn in policies:
            try:
                iam_client.attach_role_policy(RoleName=role_name, PolicyArn=policy_arn)
            except:
                pass  # Policy might already be attached
        
        # Load agent config to get agent ID and alias ID
        try:
            with open("../bedrock_agent/agent-config.json", "r") as f:
                agent_config = json.load(f)
            agent_id = agent_config["agent_id"]
            alias_id = agent_config["alias_id"]
        except:
            agent_id = "PLACEHOLDER_AGENT_ID"
            alias_id = "PLACEHOLDER_ALIAS_ID"
        
        # Read zip file
        with open(zip_path, 'rb') as f:
            zip_content = f.read()
        
        # Create or update Lambda function
        function_name = "SecurityWebAPILambda"
        
        try:
            # Try to create new function
            response = lambda_client.create_function(
                FunctionName=function_name,
                Runtime='python3.9',
                Role=role_arn,
                Handler='web_api_lambda.lambda_handler',
                Code={'ZipFile': zip_content},
                Description='Web API Lambda for Security MCP Tools frontend',
                Timeout=30,
                Environment={
                    'Variables': {
                        'BEDROCK_AGENT_ID': agent_id,
                        'BEDROCK_AGENT_ALIAS_ID': alias_id
                    }
                }
            )
            print(f"✅ Created Web API Lambda: {response['FunctionArn']}")
            
        except lambda_client.exceptions.ResourceConflictException:
            # Function exists, update it
            response = lambda_client.update_function_code(
                FunctionName=function_name,
                ZipFile=zip_content
            )
            print(f"✅ Updated Web API Lambda: {response['FunctionArn']}")
        
        lambda_arn = response['FunctionArn']
        
        # Create API Gateway
        api_name = "SecurityMCPToolsAPI"
        
        # Check if API already exists
        apis = apigateway_client.get_rest_apis()
        existing_api = None
        for api in apis['items']:
            if api['name'] == api_name:
                existing_api = api
                break
        
        if existing_api:
            api_id = existing_api['id']
            print(f"✅ Using existing API Gateway: {api_id}")
        else:
            # Create new API
            api_response = apigateway_client.create_rest_api(
                name=api_name,
                description='API for Security MCP Tools',
                endpointConfiguration={'types': ['REGIONAL']}
            )
            api_id = api_response['id']
            print(f"✅ Created API Gateway: {api_id}")
        
        # Get root resource
        resources = apigateway_client.get_resources(restApiId=api_id)
        root_resource_id = None
        for resource in resources['items']:
            if resource['path'] == '/':
                root_resource_id = resource['id']
                break
        
        # Create /chat resource
        try:
            chat_resource = apigateway_client.create_resource(
                restApiId=api_id,
                parentId=root_resource_id,
                pathPart='chat'
            )
            chat_resource_id = chat_resource['id']
            print(f"✅ Created /chat resource: {chat_resource_id}")
        except:
            # Resource might already exist
            for resource in resources['items']:
                if resource.get('pathPart') == 'chat':
                    chat_resource_id = resource['id']
                    break
            print(f"✅ Using existing /chat resource: {chat_resource_id}")
        
        # Create POST method
        try:
            apigateway_client.put_method(
                restApiId=api_id,
                resourceId=chat_resource_id,
                httpMethod='POST',
                authorizationType='NONE'
            )
            print("✅ Created POST method")
        except:
            print("✅ POST method already exists")
        
        # Create OPTIONS method for CORS
        try:
            apigateway_client.put_method(
                restApiId=api_id,
                resourceId=chat_resource_id,
                httpMethod='OPTIONS',
                authorizationType='NONE'
            )
            print("✅ Created OPTIONS method")
        except:
            print("✅ OPTIONS method already exists")
        
        # Set up Lambda integration for POST
        try:
            apigateway_client.put_integration(
                restApiId=api_id,
                resourceId=chat_resource_id,
                httpMethod='POST',
                type='AWS_PROXY',
                integrationHttpMethod='POST',
                uri=f'arn:aws:apigateway:us-east-1:lambda:path/2015-03-31/functions/{lambda_arn}/invocations'
            )
            print("✅ Set up Lambda integration")
        except:
            print("✅ Lambda integration already exists")
        
        # Add Lambda permission for API Gateway
        try:
            lambda_client.add_permission(
                FunctionName=function_name,
                StatementId=f'apigateway-{api_id}',
                Action='lambda:InvokeFunction',
                Principal='apigateway.amazonaws.com',
                SourceArn=f'arn:aws:execute-api:us-east-1:*:{api_id}/*/*'
            )
            print("✅ Added Lambda permission for API Gateway")
        except:
            print("✅ Lambda permission already exists")
        
        # Deploy API
        try:
            deployment = apigateway_client.create_deployment(
                restApiId=api_id,
                stageName='prod',
                description='Production deployment'
            )
            print("✅ Deployed API to prod stage")
        except:
            print("✅ API already deployed")
        
        # Get invoke URL
        invoke_url = f"https://{api_id}.execute-api.us-east-1.amazonaws.com/prod"
        
        # Save API config
        api_config = {
            "api_id": api_id,
            "api_name": api_name,
            "invoke_url": invoke_url,
            "lambda_arn": lambda_arn,
            "function_name": function_name,
            "region": "us-east-1"
        }
        
        with open("api-config.json", "w") as f:
            json.dump(api_config, f, indent=2)
        
        print("💾 Saved api-config.json")
        print(f"🔗 API Gateway URL: {invoke_url}/chat")
        
        return True
        
    except Exception as e:
        print(f"ERROR deploying Web API: {e}")
        return False

def test_api_gateway():
    """Test API Gateway endpoint"""
    try:
        import requests
        
        # Load API config
        with open("api-config.json", "r") as f:
            api_config = json.load(f)
        
        api_url = f"{api_config['invoke_url']}/chat"
        
        # Test request
        test_payload = {
            "query": "Check which security services are enabled in us-east-1",
            "sessionId": "test-session"
        }
        
        print(f"Testing API Gateway: {api_url}")
        
        response = requests.post(api_url, json=test_payload, timeout=30)
        
        if response.status_code == 200:
            print("✅ API Gateway test successful")
            print(f"Response: {response.json()}")
            return True
        else:
            print(f"❌ API Gateway test failed: {response.status_code}")
            print(f"Response: {response.text}")
            return False
            
    except Exception as e:
        print(f"ERROR testing API Gateway: {e}")
        return False

if __name__ == "__main__":
    success = deploy_web_api()
    if success:
        print("\nTesting API Gateway...")
        test_api_gateway()
    
    sys.exit(0 if success else 1)
