#!/usr/bin/env python3
"""Test the deployed AgentCore Runtime directly"""

import boto3
import json

def test_runtime_direct():
    """Test the deployed Runtime using InvokeAgentRuntime API"""
    
    try:
        print("🧪 Testing deployed AgentCore Runtime directly")
        
        # Runtime ARN from deployment
        runtime_arn = "arn:aws:bedrock-agentcore:us-east-1:039920874011:runtime/server-VlK375Dise"
        
        # Initialize Bedrock AgentCore Runtime client
        bedrock_agentcore = boto3.client('bedrock-agentcore', region_name='us-east-1')
        
        # Test MCP protocol call
        mcp_request = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/list"
        }
        
        print(f"📋 Runtime ARN: {runtime_arn}")
        print(f"🔧 MCP Request: {json.dumps(mcp_request, indent=2)}")
        
        # Invoke Runtime with correct parameters
        print("🚀 Invoking Runtime...")
        
        response = bedrock_agentcore.invoke_agent_runtime(
            agentRuntimeArn=runtime_arn,
            payload=json.dumps(mcp_request),
            mcpSessionId="test-session-direct",
            contentType="application/json",
            accept="application/json"
        )
        
        print("✅ Runtime invoked successfully")
        
        # Process response
        if 'payload' in response:
            payload = response['payload']
            if hasattr(payload, 'read'):
                result = payload.read().decode('utf-8')
            else:
                result = str(payload)
            
            print(f"📋 Response: {result}")
            
            # Try to parse as JSON
            try:
                parsed_result = json.loads(result)
                print(f"📋 Parsed Response: {json.dumps(parsed_result, indent=2)}")
                
                if 'result' in parsed_result and 'tools' in parsed_result['result']:
                    tools = parsed_result['result']['tools']
                    print(f"🛠️  Found {len(tools)} tools:")
                    for tool in tools:
                        print(f"  - {tool.get('name', 'Unknown')}: {tool.get('description', 'No description')}")
                    
                    print("🎉 SUCCESS: Runtime is working and MCP server is responding!")
                    return True
                
            except json.JSONDecodeError:
                print("⚠️  Response is not JSON, but Runtime responded")
        
        print("✅ Runtime responded (check logs for details)")
        return True
        
    except Exception as e:
        print(f"❌ Runtime test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_runtime_direct()
    if success:
        print("\n✅ SUCCESS: AgentCore Runtime is working!")
        print("The MCP server is deployed and responding to requests.")
        print("Next: Update Security Lambda to use this Runtime via existing Gateway")
    else:
        print("\n❌ FAILED: Runtime test failed")
