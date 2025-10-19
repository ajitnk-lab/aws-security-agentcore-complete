#!/usr/bin/env python3
"""Test AgentCore Runtime endpoint"""

import requests
import json
import sys

def test_runtime_endpoint(endpoint_url):
    """Test Runtime endpoint with curl-like request"""
    try:
        print(f"Testing Runtime endpoint: {endpoint_url}")
        
        # Test MCP protocol request
        test_payload = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/list",
            "params": {}
        }
        
        headers = {
            "Content-Type": "application/json"
        }
        
        response = requests.post(endpoint_url, json=test_payload, headers=headers, timeout=30)
        
        if response.status_code == 200:
            print("✅ Runtime endpoint test successful")
            print("Response:", json.dumps(response.json(), indent=2))
            return True
        else:
            print(f"❌ Runtime endpoint test failed: {response.status_code}")
            print("Response:", response.text)
            return False
            
    except Exception as e:
        print(f"ERROR: {e}")
        return False

if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python3 test_endpoint.py <endpoint_url>")
        sys.exit(1)
    
    endpoint_url = sys.argv[1]
    success = test_runtime_endpoint(endpoint_url)
    sys.exit(0 if success else 1)
