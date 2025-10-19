#!/usr/bin/env python3
"""Deploy to AgentCore Runtime"""

import subprocess
import sys
import os

def deploy_to_agentcore():
    """Deploy MCP server to AgentCore Runtime"""
    try:
        mcp_server_path = "/persistent/home/ubuntu/workspace/aws-security-agentcore-complete/src/mcp_server"
        
        print("Deploying to AgentCore Runtime...")
        
        cmd = ["agentcore", "launch"]
        print(f"Running: {' '.join(cmd)}")
        
        result = subprocess.run(cmd, capture_output=True, text=True, cwd=mcp_server_path)
        
        if result.returncode == 0:
            print("✅ Deployed to AgentCore Runtime successfully")
            print("STDOUT:", result.stdout)
            return True
        else:
            print("❌ Deployment failed")
            print("STDERR:", result.stderr)
            return False
            
    except Exception as e:
        print(f"ERROR: {e}")
        return False

if __name__ == "__main__":
    success = deploy_to_agentcore()
    sys.exit(0 if success else 1)
