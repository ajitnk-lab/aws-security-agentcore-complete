#!/usr/bin/env python3
"""Deploy MCP Server to AgentCore Runtime using bedrock-agentcore-starter-toolkit"""

import os
import sys
import json
from bedrock_agentcore_starter_toolkit import Runtime

def deploy_mcp_server():
    """Deploy MCP server to AgentCore Runtime"""
    try:
        # Path to MCP server
        mcp_server_path = "/persistent/home/ubuntu/workspace/aws-security-agentcore-complete/src/mcp_server/server.py"
        
        if not os.path.exists(mcp_server_path):
            print(f"ERROR: MCP server not found at {mcp_server_path}")
            return False
        
        print(f"Deploying MCP server: {mcp_server_path}")
        
        # Initialize Runtime
        runtime = Runtime()
        
        # Step 1: Configure runtime with MCP server
        print("Step 1: Configuring runtime...")
        config_result = runtime.configure(
            entrypoint=mcp_server_path,
            region="us-east-1",
            auto_create_execution_role=True
        )
        print(f"Configure result: {config_result}")
        
        # Step 2: Launch runtime
        print("Step 2: Launching runtime...")
        launch_result = runtime.launch()
        print(f"Launch result: {launch_result}")
        
        # Step 3: Get status
        print("Step 3: Getting runtime status...")
        status_result = runtime.status()
        print(f"Status result: {status_result}")
        
        print("✅ AgentCore Runtime deployment successful")
        
        # Save configuration for Gateway creation
        runtime_config = {
            "configure": config_result,
            "launch": launch_result,
            "status": status_result
        }
        
        with open("runtime_config.json", "w") as f:
            json.dump(runtime_config, f, indent=2)
        
        print("Runtime configuration saved to runtime_config.json")
        return True
        
    except Exception as e:
        print(f"ERROR: Runtime deployment failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = deploy_mcp_server()
    sys.exit(0 if success else 1)
