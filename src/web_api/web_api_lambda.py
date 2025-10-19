import json
import boto3
import uuid
import os
from datetime import datetime

def lambda_handler(event, context):
    """
    Web API Lambda: Frontend -> Bedrock Agent with session management and CORS
    """
    
    # CORS headers
    cors_headers = {
        'Access-Control-Allow-Origin': '*',
        'Access-Control-Allow-Headers': 'Content-Type,X-Amz-Date,Authorization,X-Api-Key,X-Amz-Security-Token',
        'Access-Control-Allow-Methods': 'GET,POST,OPTIONS'
    }
    
    # Handle preflight OPTIONS request
    if event.get('httpMethod') == 'OPTIONS':
        return {
            'statusCode': 200,
            'headers': cors_headers,
            'body': json.dumps({'message': 'CORS preflight'})
        }
    
    try:
        # Get environment variables
        agent_id = os.environ.get('BEDROCK_AGENT_ID')
        alias_id = os.environ.get('BEDROCK_AGENT_ALIAS_ID', 'TSTALIASID')
        
        if not agent_id:
            return create_error_response("Missing BEDROCK_AGENT_ID environment variable", cors_headers)
        
        # Parse request body
        try:
            if event.get('body'):
                body = json.loads(event['body'])
            else:
                return create_error_response("Missing request body", cors_headers)
        except json.JSONDecodeError:
            return create_error_response("Invalid JSON in request body", cors_headers)
        
        # Extract parameters
        user_query = body.get('query', '').strip()
        session_id = body.get('sessionId')
        
        if not user_query:
            return create_error_response("Missing 'query' parameter", cors_headers)
        
        # Generate session ID if not provided
        if not session_id:
            session_id = f"session-{uuid.uuid4()}"
        
        print(f"Processing query: {user_query}")
        print(f"Session ID: {session_id}")
        print(f"Agent ID: {agent_id}")
        print(f"Alias ID: {alias_id}")
        
        # Initialize Bedrock Agent Runtime client
        bedrock_runtime = boto3.client('bedrock-agent-runtime', region_name='us-east-1')
        
        # Invoke Bedrock Agent
        response = bedrock_runtime.invoke_agent(
            agentId=agent_id,
            agentAliasId=alias_id,
            sessionId=session_id,
            inputText=user_query
        )
        
        # Process streaming response
        result_text = ""
        citations = []
        trace_data = []
        
        for event_stream in response['completion']:
            if 'chunk' in event_stream:
                chunk = event_stream['chunk']
                if 'bytes' in chunk:
                    result_text += chunk['bytes'].decode('utf-8')
            elif 'trace' in event_stream:
                trace_data.append(event_stream['trace'])
            elif 'citation' in event_stream:
                citations.append(event_stream['citation'])
        
        # Format response
        response_data = {
            'sessionId': session_id,
            'query': user_query,
            'response': result_text,
            'timestamp': datetime.utcnow().isoformat(),
            'citations': citations,
            'trace': trace_data if trace_data else None
        }
        
        print(f"Response length: {len(result_text)} characters")
        
        return {
            'statusCode': 200,
            'headers': cors_headers,
            'body': json.dumps(response_data)
        }
        
    except Exception as e:
        error_msg = f"Error invoking Bedrock Agent: {str(e)}"
        print(f"ERROR: {error_msg}")
        
        return create_error_response(error_msg, cors_headers)

def create_error_response(error_message, cors_headers):
    """Create error response with CORS headers"""
    return {
        'statusCode': 500,
        'headers': cors_headers,
        'body': json.dumps({
            'error': error_message,
            'timestamp': datetime.utcnow().isoformat()
        })
    }
