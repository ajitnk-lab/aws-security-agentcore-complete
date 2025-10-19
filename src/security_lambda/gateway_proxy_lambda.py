import json
import requests
import boto3
import base64
import os

def lambda_handler(event, context):
    """
    Security Lambda: Bedrock Agent -> AgentCore Gateway with Parameter Mapping
    Handles OAuth token retrieval, parameter mapping, and tool name prefixing
    """
    
    # Get environment variables
    gateway_url = os.environ.get('GATEWAY_URL')
    cognito_client_id = os.environ.get('COGNITO_CLIENT_ID')
    cognito_client_secret = os.environ.get('COGNITO_CLIENT_SECRET', '')
    cognito_token_endpoint = os.environ.get('COGNITO_TOKEN_ENDPOINT')
    
    if not gateway_url or not cognito_client_id or not cognito_token_endpoint:
        return create_error_response(event, "Missing required environment variables")
    
    try:
        # Get OAuth token from Cognito
        token = get_oauth_token(cognito_client_id, cognito_client_secret, cognito_token_endpoint)
        if not token:
            return create_error_response(event, "Failed to get OAuth token")
        
        # Extract tool call from Bedrock Agent event
        operation_id = event.get('actionGroup', '')
        parameters = event.get('parameters', [])
        
        print(f"Operation: {operation_id}")
        print(f"Parameters: {parameters}")
        
        # Convert Bedrock parameters to MCP format
        mcp_params = convert_bedrock_to_mcp_params(parameters)
        print(f"MCP Parameters: {mcp_params}")
        
        # Map operation to MCP tool name with SecurityMCPTools__ prefix
        mcp_tool_name = map_tool_name(operation_id)
        
        # Build MCP request
        mcp_request = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {
                "name": mcp_tool_name,
                "arguments": mcp_params
            }
        }
        
        print(f"MCP Request: {json.dumps(mcp_request, indent=2)}")
        
        # Call Gateway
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
            
            # Extract and format the result
            mcp_result = result.get('result', {})
            formatted_result = format_mcp_result(mcp_result)
            
            return create_success_response(event, formatted_result)
        else:
            error_msg = f'Gateway error: {response.status_code} - {response.text}'
            print(f"Error: {error_msg}")
            return create_error_response(event, error_msg)
            
    except Exception as e:
        error_msg = f'Lambda error: {str(e)}'
        print(f"Exception: {error_msg}")
        return create_error_response(event, error_msg)


def get_oauth_token(client_id, client_secret, token_endpoint):
    """Get OAuth token from Cognito using client credentials flow"""
    try:
        # Create basic auth header
        credentials = f"{client_id}:{client_secret}"
        encoded_credentials = base64.b64encode(credentials.encode()).decode()
        
        # Get token via OAuth2 client credentials flow
        token_response = requests.post(
            token_endpoint,
            headers={
                'Authorization': f'Basic {encoded_credentials}',
                'Content-Type': 'application/x-www-form-urlencoded'
            },
            data='grant_type=client_credentials',
            timeout=10
        )
        
        if token_response.status_code != 200:
            print(f"Token request failed: {token_response.status_code} - {token_response.text}")
            return None
        
        token_data = token_response.json()
        return token_data.get('access_token')
        
    except Exception as e:
        print(f"Error getting OAuth token: {e}")
        return None


def convert_bedrock_to_mcp_params(parameters):
    """Convert Bedrock Agent parameters to MCP format"""
    mcp_params = {}
    
    for param in parameters:
        param_name = param.get('name')
        param_value = param.get('value')
        
        # Map common parameter names
        if param_name == 'region':
            mcp_params['region'] = param_value
        elif param_name == 'severity':
            mcp_params['severity_filter'] = param_value
        elif param_name == 'service':
            # Handle both single service and list of services
            if isinstance(param_value, str):
                mcp_params['services'] = [param_value]
            else:
                mcp_params['services'] = param_value
        elif param_name == 'services':
            mcp_params['services'] = param_value if isinstance(param_value, list) else [param_value]
        elif param_name == 'max_findings':
            mcp_params['max_findings'] = int(param_value)
        elif param_name == 'include_unencrypted_only':
            mcp_params['include_unencrypted_only'] = param_value.lower() == 'true'
        elif param_name == 'include_non_compliant_only':
            mcp_params['include_non_compliant_only'] = param_value.lower() == 'true'
        elif param_name == 'detailed':
            mcp_params['detailed'] = param_value.lower() == 'true'
        else:
            # Pass through other parameters as-is
            mcp_params[param_name] = param_value
    
    return mcp_params


def map_tool_name(operation_id):
    """Map Bedrock operation to MCP tool name with SecurityMCPTools__ prefix"""
    tool_name_map = {
        'check_security_services': 'SecurityMCPTools__CheckSecurityServices',
        'get_security_findings': 'SecurityMCPTools__GetSecurityFindings',
        'check_storage_encryption': 'SecurityMCPTools__CheckStorageEncryption',
        'check_network_security': 'SecurityMCPTools__CheckNetworkSecurity',
        'list_services_in_region': 'SecurityMCPTools__ListServicesInRegion',
        'get_stored_security_context': 'SecurityMCPTools__GetStoredSecurityContext'
    }
    
    return tool_name_map.get(operation_id, f'SecurityMCPTools__{operation_id}')


def format_mcp_result(mcp_result):
    """Format MCP result for better readability"""
    if not isinstance(mcp_result, dict):
        return {'raw_result': mcp_result}
    
    # Handle different result types
    if 'resource_details' in mcp_result:
        # Storage/Network security results
        return {
            'summary': f"Security analysis for {mcp_result.get('region', 'unknown region')}",
            'resources_checked': mcp_result.get('resources_checked', 0),
            'compliant_resources': mcp_result.get('compliant_resources', 0),
            'non_compliant_resources': mcp_result.get('non_compliant_resources', 0),
            'compliance_by_service': mcp_result.get('compliance_by_service', {}),
            'resource_details': mcp_result.get('resource_details', []),
            'recommendations': mcp_result.get('recommendations', [])
        }
    elif 'service_statuses' in mcp_result:
        # Security services check results
        return {
            'summary': f"Security services status for {mcp_result.get('region', 'unknown region')}",
            'all_enabled': mcp_result.get('all_enabled', False),
            'services_checked': mcp_result.get('services_checked', []),
            'service_statuses': mcp_result.get('service_statuses', {}),
            'summary_text': mcp_result.get('summary', '')
        }
    elif 'findings' in mcp_result:
        # Security findings results
        return {
            'summary': f"Security findings from {mcp_result.get('service', 'unknown service')}",
            'service': mcp_result.get('service'),
            'enabled': mcp_result.get('enabled', False),
            'findings_count': mcp_result.get('findings_count', 0),
            'findings': mcp_result.get('findings', []),
            'message': mcp_result.get('message', '')
        }
    elif 'services' in mcp_result:
        # Services in region results
        return {
            'summary': f"Services in {mcp_result.get('region', 'unknown region')}",
            'region': mcp_result.get('region'),
            'services': mcp_result.get('services', []),
            'service_counts': mcp_result.get('service_counts', {}),
            'total_resources': mcp_result.get('total_resources', 0)
        }
    else:
        # Default formatting
        return mcp_result


def create_success_response(event, result):
    """Create successful Bedrock Agent response"""
    return {
        'actionGroup': event.get('actionGroup', ''),
        'apiPath': event.get('apiPath', ''),
        'httpMethod': event.get('httpMethod', ''),
        'httpStatusCode': 200,
        'responseBody': {
            'application/json': {
                'body': json.dumps(result)
            }
        }
    }


def create_error_response(event, error_message):
    """Create error Bedrock Agent response"""
    return {
        'actionGroup': event.get('actionGroup', ''),
        'apiPath': event.get('apiPath', ''),
        'httpMethod': event.get('httpMethod', ''),
        'httpStatusCode': 500,
        'responseBody': {
            'application/json': {
                'body': json.dumps({'error': error_message})
            }
        }
    }
