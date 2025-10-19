#!/usr/bin/env python3
"""Test AgentCore Gateway with MCP protocol"""

import json
import sys
import os
import requests
import base64

def get_oauth_token():
    """Get OAuth token from Cognito"""
    try:
        if not os.path.exists("client-info.json"):
            print("ERROR: client-info.json not found")
            return None
        
        with open("client-info.json", "r") as f:
            client_info = json.load(f)
        
        # Get token using client credentials flow
        token_url = client_info["token_endpoint"]
        client_id = client_info["client_id"]
        client_secret = client_info["client_secret"]
        
        # Encode credentials
        credentials = f"{client_id}:{client_secret}"
        encoded_credentials = base64.b64encode(credentials.encode()).decode()
        
        headers = {
            "Authorization": f"Basic {encoded_credentials}",
            "Content-Type": "application/x-www-form-urlencoded"
        }
        
        data = {
            "grant_type": "client_credentials",
            "scope": "read write"
        }
        
        response = requests.post(token_url, headers=headers, data=data)
        
        if response.status_code == 200:
            token_data = response.json()
            return token_data.get("access_token")
        else:
            print(f"Token request failed: {response.status_code}")
            print(response.text)
            return None
            
    except Exception as e:
        print(f"ERROR getting token: {e}")
        return None

def test_gateway_mcp():
    """Test Gateway with MCP protocol using Bearer token"""
    try:
        print("Testing AgentCore Gateway with MCP protocol...")
        
        # Load gateway config
        if not os.path.exists("gateway-config.json"):
            print("ERROR: gateway-config.json not found")
            return False
        
        with open("gateway-config.json", "r") as f:
            gateway_config = json.load(f)
        
        gateway_url = gateway_config["gateway_url"]
        
        # Get OAuth token
        print("Getting OAuth token...")
        access_token = get_oauth_token()
        if not access_token:
            print("ERROR: Failed to get OAuth token")
            return False
        
        print("✅ Got OAuth token")
        
        # Test MCP tools/list request
        print(f"Testing Gateway endpoint: {gateway_url}")
        
        test_payload = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/list",
            "params": {}
        }
        
        headers = {
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json"
        }
        
        response = requests.post(gateway_url, json=test_payload, headers=headers, timeout=30)
        
        if response.status_code == 200:
            print("✅ Gateway test successful")
            print("Response:", json.dumps(response.json(), indent=2))
            return True
        else:
            print(f"❌ Gateway test failed: {response.status_code}")
            print("Response:", response.text)
            return False
            
    except Exception as e:
        print(f"ERROR: {e}")
        return False

if __name__ == "__main__":
    success = test_gateway_mcp()
    sys.exit(0 if success else 1)
