#!/usr/bin/env python3
"""Setup OAuth/Cognito for AgentCore Gateway"""

import json
import sys
import os
from agentcore_client import GatewayClient

def setup_oauth_cognito():
    """Create OAuth/Cognito using Python SDK"""
    try:
        print("Setting up OAuth/Cognito for AgentCore Gateway...")
        
        # Initialize Gateway Client
        client = GatewayClient(region='us-east-1')
        
        print("Creating OAuth authorizer with Cognito...")
        
        # Create OAuth authorizer with Cognito
        auth_result = client.create_oauth_authorizer_with_cognito(
            authorizer_name="SecurityMCPToolsAuth",
            description="OAuth authorizer for Security MCP Tools"
        )
        
        print("✅ OAuth/Cognito setup successful")
        print("Auth Result:", json.dumps(auth_result, indent=2, default=str))
        
        # Save auth config
        auth_config = {
            "authorizer_id": auth_result.get("authorizer_id"),
            "cognito_user_pool_id": auth_result.get("cognito_user_pool_id"),
            "cognito_user_pool_client_id": auth_result.get("cognito_user_pool_client_id"),
            "cognito_domain": auth_result.get("cognito_domain"),
            "region": "us-east-1"
        }
        
        with open("auth-config.json", "w") as f:
            json.dump(auth_config, f, indent=2, default=str)
        
        print("💾 Saved auth-config.json")
        
        # Save client info
        client_info = {
            "client_id": auth_result.get("cognito_user_pool_client_id"),
            "client_secret": auth_result.get("cognito_user_pool_client_secret"),
            "token_endpoint": f"https://{auth_result.get('cognito_domain')}.auth.us-east-1.amazoncognito.com/oauth2/token",
            "region": "us-east-1"
        }
        
        with open("client-info.json", "w") as f:
            json.dump(client_info, f, indent=2, default=str)
        
        print("💾 Saved client-info.json")
        
        return True
        
    except Exception as e:
        print(f"ERROR: {e}")
        return False

if __name__ == "__main__":
    success = setup_oauth_cognito()
    sys.exit(0 if success else 1)
