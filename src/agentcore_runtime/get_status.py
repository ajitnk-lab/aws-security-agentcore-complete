#!/usr/bin/env python3
"""Get AgentCore Runtime status and endpoint"""

import subprocess
import sys
import json

def get_agentcore_status():
    """Get AgentCore Runtime status and HTTP endpoint"""
    try:
        print("Getting AgentCore Runtime status...")
        
        cmd = ["agentcore", "status", "--verbose"]
        print(f"Running: {' '.join(cmd)}")
        
        result = subprocess.run(cmd, capture_output=True, text=True)
        
        if result.returncode == 0:
            print("✅ AgentCore Runtime status retrieved")
            print("STDOUT:", result.stdout)
            
            # Try to extract HTTP endpoint from output
            lines = result.stdout.split('\n')
            for line in lines:
                if 'http' in line.lower() and 'endpoint' in line.lower():
                    print(f"🔗 HTTP Endpoint: {line}")
            
            return True
        else:
            print("❌ Failed to get status")
            print("STDERR:", result.stderr)
            return False
            
    except Exception as e:
        print(f"ERROR: {e}")
        return False

if __name__ == "__main__":
    success = get_agentcore_status()
    sys.exit(0 if success else 1)
