#!/usr/bin/env python3
"""Deploy final working Lambda with complete parameter mapping and OAuth"""

import os
import zipfile
import tempfile
import subprocess
import boto3

def deploy_final_lambda():
    """Deploy final Lambda with complete functionality"""
    
    try:
        print("🚀 Deploying final working Lambda with complete parameter mapping...")
        
        # Create temporary directory
        with tempfile.TemporaryDirectory() as temp_dir:
            print(f"Working in: {temp_dir}")
            
            # Install requests to temp directory
            print("Installing requests library...")
            subprocess.run([
                "pip", "install", "requests", "-t", temp_dir
            ], check=True)
            
            # Create the complete Lambda function code
            lambda_code = '''
import json
import os
import requests
import base64
import time

# Complete tool signatures and parameter mapping from training
GATEWAY_TOOL_SIGNATURES = {
    'SecurityMCPTools___CheckSecurityServices': {
        'parameters': {
            'region': {'type': 'string', 'required': False, 'default': 'us-east-1'},
            'services': {'type': 'array', 'required': False, 'default': ['guardduty', 'inspector', 'accessanalyzer', 'securityhub', 'trustedadvisor', 'macie']},
            'account_id': {'type': 'string', 'required': False, 'default': None},
            'aws_profile': {'type': 'string', 'required': False, 'default': 'default'},
            'store_in_context': {'type': 'boolean', 'required': False, 'default': True},
            'debug': {'type': 'boolean', 'required': False, 'default': True}
        }
    },
    'SecurityMCPTools___GetSecurityFindings': {
        'parameters': {
            'region': {'type': 'string', 'required': False, 'default': 'us-east-1'},
            'service': {'type': 'string', 'required': True, 'default': None},
            'max_findings': {'type': 'integer', 'required': False, 'default': 100},
            'severity_filter': {'type': 'string', 'required': False, 'default': None},
            'aws_profile': {'type': 'string', 'required': False, 'default': 'default'},
            'check_enabled': {'type': 'boolean', 'required': False, 'default': True}
        }
    },
    'SecurityMCPTools___CheckStorageEncryption': {
        'parameters': {
            'region': {'type': 'string', 'required': False, 'default': 'us-east-1'},
            'services': {'type': 'array', 'required': False, 'default': ['s3', 'ebs', 'rds', 'dynamodb', 'efs', 'elasticache']},
            'include_unencrypted_only': {'type': 'boolean', 'required': False, 'default': False},
            'aws_profile': {'type': 'string', 'required': False, 'default': 'default'},
            'store_in_context': {'type': 'boolean', 'required': False, 'default': True}
        }
    },
    'SecurityMCPTools___CheckNetworkSecurity': {
        'parameters': {
            'region': {'type': 'string', 'required': False, 'default': 'us-east-1'},
            'services': {'type': 'array', 'required': False, 'default': ['elb', 'vpc', 'apigateway', 'cloudfront']},
            'include_non_compliant_only': {'type': 'boolean', 'required': False, 'default': False},
            'aws_profile': {'type': 'string', 'required': False, 'default': 'default'},
            'store_in_context': {'type': 'boolean', 'required': False, 'default': True}
        }
    },
    'SecurityMCPTools___ListServicesInRegion': {
        'parameters': {
            'region': {'type': 'string', 'required': False, 'default': 'us-east-1'},
            'aws_profile': {'type': 'string', 'required': False, 'default': 'default'},
            'store_in_context': {'type': 'boolean', 'required': False, 'default': True}
        }
    },
    'SecurityMCPTools___GetStoredSecurityContext': {
        'parameters': {
            'region': {'type': 'string', 'required': False, 'default': 'us-east-1'},
            'detailed': {'type': 'boolean', 'required': False, 'default': False}
        }
    }
}

OPERATION_TO_TOOL_MAP = {
    'checkSecurityStatus': 'SecurityMCPTools___CheckSecurityServices',
    'getSecurityFindings': 'SecurityMCPTools___GetSecurityFindings',
    'checkStorageEncryption': 'SecurityMCPTools___CheckStorageEncryption',
    'checkNetworkSecurity': 'SecurityMCPTools___CheckNetworkSecurity',
    'listServicesInRegion': 'SecurityMCPTools___ListServicesInRegion',
    'getStoredContext': 'SecurityMCPTools___GetStoredSecurityContext',
}

PARAMETER_NAME_MAP = {
    'SecurityMCPTools___CheckSecurityServices': {
        'region': 'region', 'service': 'services', 'services': 'services',
        'accountId': 'account_id', 'account_id': 'account_id',
        'awsProfile': 'aws_profile', 'aws_profile': 'aws_profile',
        'storeInContext': 'store_in_context', 'store_in_context': 'store_in_context',
        'debug': 'debug',
    },
    'SecurityMCPTools___GetSecurityFindings': {
        'region': 'region', 'service': 'service',
        'maxFindings': 'max_findings', 'max_findings': 'max_findings',
        'severityFilter': 'severity_filter', 'severity_filter': 'severity_filter', 'severity': 'severity_filter',
        'awsProfile': 'aws_profile', 'aws_profile': 'aws_profile',
        'checkEnabled': 'check_enabled', 'check_enabled': 'check_enabled',
    },
    'SecurityMCPTools___CheckStorageEncryption': {
        'region': 'region', 'service': 'services', 'services': 'services',
        'includeUnencryptedOnly': 'include_unencrypted_only', 'include_unencrypted_only': 'include_unencrypted_only', 'unencryptedOnly': 'include_unencrypted_only',
        'awsProfile': 'aws_profile', 'aws_profile': 'aws_profile',
        'storeInContext': 'store_in_context', 'store_in_context': 'store_in_context',
    },
    'SecurityMCPTools___CheckNetworkSecurity': {
        'region': 'region', 'service': 'services', 'services': 'services',
        'includeNonCompliantOnly': 'include_non_compliant_only', 'include_non_compliant_only': 'include_non_compliant_only', 'nonCompliantOnly': 'include_non_compliant_only',
        'awsProfile': 'aws_profile', 'aws_profile': 'aws_profile',
        'storeInContext': 'store_in_context', 'store_in_context': 'store_in_context',
    },
    'SecurityMCPTools___ListServicesInRegion': {
        'region': 'region', 'awsProfile': 'aws_profile', 'aws_profile': 'aws_profile',
        'storeInContext': 'store_in_context', 'store_in_context': 'store_in_context',
    },
    'SecurityMCPTools___GetStoredSecurityContext': {
        'region': 'region', 'detailed': 'detailed',
    }
}

def map_parameters(operation_id, bedrock_parameters):
    """Complete parameter mapping from Bedrock to Gateway format"""
    tool_name = OPERATION_TO_TOOL_MAP.get(operation_id)
    if not tool_name:
        raise ValueError(f"Unknown operation: {operation_id}")
    
    tool_sig = GATEWAY_TOOL_SIGNATURES.get(tool_name)
    if not tool_sig:
        raise ValueError(f"Unknown tool: {tool_name}")
    
    param_map = PARAMETER_NAME_MAP.get(tool_name, {})
    
    # Start with defaults
    mapped_params = {}
    for param_name, param_def in tool_sig['parameters'].items():
        default_value = param_def.get('default')
        if default_value is not None:
            mapped_params[param_name] = default_value
    
    # Map provided parameters
    for bedrock_param in bedrock_parameters:
        bedrock_name = bedrock_param.get('name')
        bedrock_value = bedrock_param.get('value')
        
        if not bedrock_name or bedrock_value is None:
            continue
        
        gateway_name = param_map.get(bedrock_name)
        if not gateway_name:
            print(f"Warning: Unknown parameter '{bedrock_name}' for operation '{operation_id}', skipping")
            continue
        
        param_def = tool_sig['parameters'].get(gateway_name, {})
        expected_type = param_def.get('type', 'string')
        
        # Convert value to expected type
        try:
            if expected_type == 'array':
                if isinstance(bedrock_value, list):
                    mapped_params[gateway_name] = bedrock_value
                elif isinstance(bedrock_value, str):
                    if ',' in bedrock_value:
                        mapped_params[gateway_name] = [v.strip() for v in bedrock_value.split(',')]
                    else:
                        mapped_params[gateway_name] = [bedrock_value]
                else:
                    mapped_params[gateway_name] = [str(bedrock_value)]
            elif expected_type == 'integer':
                mapped_params[gateway_name] = int(bedrock_value)
            elif expected_type == 'boolean':
                if isinstance(bedrock_value, bool):
                    mapped_params[gateway_name] = bedrock_value
                elif isinstance(bedrock_value, str):
                    mapped_params[gateway_name] = bedrock_value.lower() in ['true', '1', 'yes', 'on']
                else:
                    mapped_params[gateway_name] = bool(bedrock_value)
            else:  # string
                mapped_params[gateway_name] = str(bedrock_value)
        except (ValueError, TypeError) as e:
            print(f"Warning: Failed to convert parameter '{bedrock_name}' to {expected_type}: {e}")
            continue
    
    # Remove None values
    mapped_params = {k: v for k, v in mapped_params.items() if v is not None}
    return tool_name, mapped_params

def get_oauth_token():
    """Get OAuth token with retry logic"""
    client_id = os.environ.get('COGNITO_CLIENT_ID')
    client_secret = os.environ.get('COGNITO_CLIENT_SECRET', '')
    token_url = os.environ.get('TOKEN_URL')
    
    if not client_id or not token_url:
        raise ValueError("Missing COGNITO_CLIENT_ID or TOKEN_URL environment variables")
    
    credentials = f"{client_id}:{client_secret}"
    encoded_credentials = base64.b64encode(credentials.encode()).decode()
    
    for attempt in range(3):
        try:
            response = requests.post(
                token_url,
                headers={
                    'Authorization': f'Basic {encoded_credentials}',
                    'Content-Type': 'application/x-www-form-urlencoded'
                },
                data='grant_type=client_credentials',
                timeout=30
            )
            
            if response.status_code == 200:
                token_data = response.json()
                print(f"Token obtained successfully (expires in {token_data.get('expires_in')}s)")
                return token_data['access_token']
            
            print(f"Token request failed (attempt {attempt + 1}): {response.status_code}")
            print(f"Response: {response.text}")
            
            if response.status_code in [400, 401, 403]:
                # Don't retry auth errors
                raise Exception(f"Authentication failed: {response.status_code} - {response.text}")
            
        except requests.exceptions.Timeout:
            print(f"Token request timeout (attempt {attempt + 1})")
            if attempt < 2:
                time.sleep(2 ** attempt)
                continue
            raise Exception("Token request timed out after retries")
        
        except requests.exceptions.RequestException as e:
            print(f"Token request error (attempt {attempt + 1}): {e}")
            if attempt < 2:
                time.sleep(2 ** attempt)
                continue
            raise
    
    raise Exception("Failed to get token after 3 attempts")

def lambda_handler(event, context):
    """Complete Lambda handler with OAuth and parameter mapping"""
    
    print(f"Received event: {json.dumps(event, indent=2)}")
    
    # Validate event structure
    if 'actionGroup' not in event:
        return error_response(event, 'Missing actionGroup in event')
    
    try:
        # Get OAuth token
        token = get_oauth_token()
        print("✅ OAuth token obtained successfully")
        
        # Extract and map parameters using complete mapping
        operation_id = event.get('actionGroup', '')
        parameters = event.get('parameters', [])
        
        print(f"Operation: {operation_id}")
        print(f"Bedrock Parameters: {parameters}")
        
        # Use complete parameter mapping
        tool_name, mapped_params = map_parameters(operation_id, parameters)
        
        print(f"Mapped Tool: {tool_name}")
        print(f"Mapped Parameters: {json.dumps(mapped_params, indent=2)}")
        
        # Build MCP request
        mcp_request = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {
                "name": tool_name,
                "arguments": mapped_params
            }
        }
        
        print(f"MCP Request: {json.dumps(mcp_request, indent=2)}")
        
        # Call Gateway
        gateway_url = os.environ.get('GATEWAY_URL')
        
        response = requests.post(
            gateway_url,
            json=mcp_request,
            headers={
                'Authorization': f'Bearer {token}',
                'Content-Type': 'application/json'
            },
            timeout=30
        )
        
        print(f"Gateway Response Status: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            print(f"Gateway Response: {json.dumps(result, indent=2)}")
            
            mcp_result = result.get('result', {})
            return success_response(event, mcp_result)
        else:
            error_msg = f'Gateway error: {response.status_code} - {response.text}'
            print(f"Error: {error_msg}")
            return error_response(event, error_msg)
            
    except Exception as e:
        error_msg = f'Lambda error: {str(e)}'
        print(f"Exception: {error_msg}")
        import traceback
        traceback.print_exc()
        return error_response(event, error_msg)

def success_response(event, data):
    """Return properly formatted success response - FIXED FORMAT"""
    return {
        'messageVersion': '1.0',  # REQUIRED
        'response': {  # REQUIRED wrapper
            'actionGroup': event.get('actionGroup', ''),
            'apiPath': event.get('apiPath', ''),
            'httpMethod': event.get('httpMethod', ''),
            'httpStatusCode': 200,
            'responseBody': {
                'application/json': {
                    'body': json.dumps(data)  # MUST be string, not dict
                }
            }
        }
    }

def error_response(event, error_msg):
    """Return properly formatted error response - FIXED FORMAT"""
    return {
        'messageVersion': '1.0',  # REQUIRED
        'response': {  # REQUIRED wrapper
            'actionGroup': event.get('actionGroup', ''),
            'apiPath': event.get('apiPath', ''),
            'httpMethod': event.get('httpMethod', ''),
            'httpStatusCode': 500,
            'responseBody': {
                'application/json': {
                    'body': json.dumps({'error': error_msg})  # MUST be string, not dict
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
    success = deploy_final_lambda()
    if success:
        print("\n🎉 SUCCESS: Final Lambda deployed with complete functionality")
        print("✅ Complete parameter mapping for all 6 tools")
        print("✅ OAuth token handling with retry logic")
        print("✅ Fixed response format (messageVersion + response wrapper)")
        print("✅ Gateway connection with MCP protocol")
        print("\nReady to test the complete end-to-end flow!")
    else:
        print("\n❌ FAILED: Lambda deployment failed")
