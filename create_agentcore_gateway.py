#!/usr/bin/env python3
"""Create AgentCore Gateway pointing to the deployed Runtime"""

import json
import boto3
from bedrock_agentcore_starter_toolkit.services.gateway import GatewayClient

def create_agentcore_gateway():
    """Create AgentCore Gateway using the deployed Runtime"""
    
    try:
        print("🚀 Creating AgentCore Gateway pointing to deployed Runtime")
        
        # Load Runtime configuration
        with open("agentcore_runtime_config.json", "r") as f:
            runtime_config = json.load(f)
        
        # Extract Runtime ARN
        launch_result = runtime_config.get("launch_result", "")
        if "agent_arn" in launch_result:
            # Parse the agent_arn from the string representation
            import re
            arn_match = re.search(r"arn:aws:bedrock-agentcore:us-east-1:039920874011:runtime/server-[A-Za-z0-9]+", launch_result)
            if arn_match:
                runtime_arn = arn_match.group(0)
                print(f"📋 Runtime ARN: {runtime_arn}")
            else:
                print("❌ Could not extract Runtime ARN from launch result")
                return False
        else:
            print("❌ No agent_arn found in launch result")
            return False
        
        # Initialize Gateway client
        print("🔧 Initializing Gateway client...")
        gateway_client = GatewayClient(region_name='us-east-1')
        
        # Step 1: Create OAuth authorizer with Cognito (reuse existing if possible)
        print("🔐 Setting up OAuth authorizer...")
        
        try:
            # Try to reuse existing Cognito setup
            cognito_config = {
                'client_id': '6aarhftf6bopppar05humcp2r6',
                'token_endpoint': 'https://security-chatbot-oauth-domain.auth.us-east-1.amazoncognito.com/oauth2/token',
                'scope': 'gateway-resource-server/invoke'
            }
            
            print("✅ Using existing Cognito configuration")
            
        except Exception as e:
            print(f"⚠️  Creating new OAuth authorizer: {e}")
            
            # Create new OAuth authorizer
            cognito = gateway_client.create_oauth_authorizer_with_cognito("security-agentcore-gateway")
            cognito_config = cognito['client_info']
            
            print("✅ New OAuth authorizer created")
        
        # Step 2: Create Gateway pointing to Runtime
        print("🌉 Creating Gateway...")
        
        # The Runtime ARN is the target source for the Gateway
        gateway = gateway_client.setup_gateway(
            gateway_name="security-agentcore-gateway",
            target_source=runtime_arn,  # Use Runtime ARN as target
            target_type='runtime',
            execution_role_arn="arn:aws:iam::039920874011:role/AmazonBedrockAgentCoreSDKRuntime-us-east-1-b3eacd3343",
            authorizer_config={
                'client_id': cognito_config['client_id'],
                'token_endpoint': cognito_config['token_endpoint'],
                'scope': cognito_config.get('scope', 'gateway-resource-server/invoke')
            },
            enable_semantic_search=True,
            description="Security AgentCore Gateway pointing to MCP Runtime"
        )
        
        print("✅ Gateway created successfully")
        
        # Step 3: Get Gateway URL
        gateway_url = gateway.get_mcp_url()
        print(f"🌐 Gateway URL: {gateway_url}")
        
        # Step 4: Save Gateway configuration
        gateway_config = {
            "gateway_url": gateway_url,
            "runtime_arn": runtime_arn,
            "client_id": cognito_config['client_id'],
            "token_endpoint": cognito_config['token_endpoint'],
            "scope": cognito_config.get('scope', 'gateway-resource-server/invoke'),
            "timestamp": time.time()
        }
        
        with open("agentcore_gateway_config.json", "w") as f:
            json.dump(gateway_config, f, indent=2)
        
        print("✅ Gateway configuration saved to agentcore_gateway_config.json")
        
        print("\n🎉 AgentCore Gateway created successfully!")
        print(f"Gateway URL: {gateway_url}")
        print(f"Runtime ARN: {runtime_arn}")
        print(f"Client ID: {cognito_config['client_id']}")
        
        return True
        
    except Exception as e:
        print(f"❌ Gateway creation failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    import time
    success = create_agentcore_gateway()
    if success:
        print("\n✅ SUCCESS: AgentCore Gateway created and configured")
        print("Next step: Update Security Lambda with new Gateway URL")
    else:
        print("\n❌ FAILED: Gateway creation failed")
