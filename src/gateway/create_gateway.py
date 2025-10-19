#!/usr/bin/env python3
"""Create AgentCore Gateway"""

import json
import sys
import os
from agentcore_client import GatewayClient

def create_mcp_gateway():
    """Create AgentCore Gateway with saved auth config"""
    try:
        print("Creating AgentCore Gateway...")
        
        # Load auth config
        if not os.path.exists("auth-config.json"):
            print("ERROR: auth-config.json not found. Run setup_oauth.py first.")
            return False
        
        with open("auth-config.json", "r") as f:
            auth_config = json.load(f)
        
        # Initialize Gateway Client
        client = GatewayClient(region='us-east-1')
        
        print("Creating MCP Gateway with OAuth...")
        
        # Create MCP Gateway
        gateway_result = client.create_mcp_gateway(
            gateway_name="SecurityMCPToolsGateway",
            description="Gateway for Security MCP Tools",
            authorizer_id=auth_config["authorizer_id"]
        )
        
        print("✅ AgentCore Gateway created successfully")
        print("Gateway Result:", json.dumps(gateway_result, indent=2, default=str))
        
        # Fix IAM permissions
        print("Fixing IAM permissions...")
        client.fix_iam_permissions(gateway_result)
        print("✅ IAM permissions fixed")
        
        # Create Lambda target
        print("Creating Lambda target...")
        target_result = client.create_mcp_gateway_target(
            gateway_id=gateway_result["gateway_id"],
            target_type='lambda',
            target_payload=None
        )
        print("✅ Lambda target created")
        print("Target Result:", json.dumps(target_result, indent=2, default=str))
        
        # Save gateway config
        gateway_config = {
            "gateway_id": gateway_result.get("gateway_id"),
            "gateway_url": gateway_result.get("gateway_url"),
            "target_id": target_result.get("target_id"),
            "lambda_arn": target_result.get("lambda_arn"),
            "region": "us-east-1"
        }
        
        with open("gateway-config.json", "w") as f:
            json.dump(gateway_config, f, indent=2, default=str)
        
        print("💾 Saved gateway-config.json")
        
        return True
        
    except Exception as e:
        print(f"ERROR: {e}")
        return False

if __name__ == "__main__":
    success = create_mcp_gateway()
    sys.exit(0 if success else 1)
