#!/usr/bin/env python3
"""Configure AgentCore Runtime with MCP server"""

import subprocess
import sys
import os

def configure_agentcore_runtime():
    """Configure AgentCore Runtime with server.py"""
    try:
        # Change to MCP server directory
        mcp_server_path = "/persistent/home/ubuntu/workspace/aws-security-agentcore-complete/src/mcp_server"
        server_file = os.path.join(mcp_server_path, "server.py")
        
        if not os.path.exists(server_file):
            print(f"ERROR: server.py not found at {server_file}")
            return False
        
        print(f"Configuring AgentCore Runtime with {server_file}")
        
        # Run agentcore configure command
        cmd = [
            "agentcore", "configure", 
            "-e", server_file,
            "--region", "us-east-1"
        ]
        
        print(f"Running: {' '.join(cmd)}")
        result = subprocess.run(cmd, capture_output=True, text=True, cwd=mcp_server_path)
        
        if result.returncode == 0:
            print("✅ AgentCore Runtime configured successfully")
            print("STDOUT:", result.stdout)
            return True
        else:
            print("❌ AgentCore Runtime configuration failed")
            print("STDERR:", result.stderr)
            print("STDOUT:", result.stdout)
            return False
            
    except Exception as e:
        print(f"ERROR: Exception during configuration: {e}")
        return False

if __name__ == "__main__":
    success = configure_agentcore_runtime()
    sys.exit(0 if success else 1)
