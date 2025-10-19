#!/usr/bin/env python3
"""Test the complete end-to-end flow with all deployed components"""

import requests
import base64
import json
import boto3

def test_oauth_token():
    """Test getting OAuth token from existing Cognito setup"""
    
    try:
        print("🔐 Testing OAuth token retrieval...")
        
        # Existing Cognito configuration from Lambda environment
        client_id = "6aarhftf6bopppar05humcp2r6"
        client_secret = ""  # Empty in environment
        token_url = "https://security-chatbot-oauth-domain.auth.us-east-1.amazoncognito.com/oauth2/token"
        
        # Try to get token
        credentials = f"{client_id}:{client_secret}"
        encoded_credentials = base64.b64encode(credentials.encode()).decode()
        
        response = requests.post(
            token_url,
            headers={
                'Authorization': f'Basic {encoded_credentials}',
                'Content-Type': 'application/x-www-form-urlencoded'
            },
            data='grant_type=client_credentials',
            timeout=10
        )
        
        print(f"Token response status: {response.status_code}")
        
        if response.status_code == 200:
            token_data = response.json()
            token = token_data['access_token']
            print(f"✅ OAuth token obtained: {token[:20]}...")
            return token
        else:
            print(f"❌ Token request failed: {response.status_code} - {response.text}")
            return None
            
    except Exception as e:
        print(f"❌ OAuth token test failed: {e}")
        return None

def test_gateway_with_token(token):
    """Test the existing Gateway with OAuth token"""
    
    try:
        print("🌉 Testing existing Gateway with OAuth token...")
        
        gateway_url = "https://security-chatbot-gateway-41f3cc60-fmqz5lmy6j.gateway.bedrock-agentcore.us-east-1.amazonaws.com/mcp"
        
        # Test tools/list
        mcp_request = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/list"
        }
        
        response = requests.post(
            gateway_url,
            json=mcp_request,
            headers={
                'Authorization': f'Bearer {token}',
                'Content-Type': 'application/json'
            },
            timeout=30
        )
        
        print(f"Gateway response status: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            print(f"✅ Gateway responded successfully")
            print(f"Response: {json.dumps(result, indent=2)}")
            
            if 'result' in result and 'tools' in result['result']:
                tools = result['result']['tools']
                print(f"🛠️  Found {len(tools)} tools:")
                for tool in tools:
                    print(f"  - {tool.get('name', 'Unknown')}")
                return True
            else:
                print("⚠️  Gateway responded but no tools found")
                return False
        else:
            print(f"❌ Gateway request failed: {response.status_code} - {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ Gateway test failed: {e}")
        return False

def test_security_lambda():
    """Test the Security Lambda directly"""
    
    try:
        print("🔧 Testing Security Lambda directly...")
        
        # Create test event for Bedrock Agent
        test_event = {
            "actionGroup": "checkSecurityStatus",
            "apiPath": "/security",
            "httpMethod": "POST",
            "parameters": [
                {"name": "region", "value": "us-east-1"},
                {"name": "service", "value": "guardduty"}
            ]
        }
        
        # Invoke Lambda
        lambda_client = boto3.client('lambda', region_name='us-east-1')
        
        response = lambda_client.invoke(
            FunctionName='SecurityMCPToolsLambda',
            Payload=json.dumps(test_event)
        )
        
        # Parse response
        payload = response['Payload'].read().decode('utf-8')
        result = json.loads(payload)
        
        print(f"✅ Lambda invoked successfully")
        print(f"Response: {json.dumps(result, indent=2)}")
        
        # Check if response has proper format
        if 'messageVersion' in result and 'response' in result:
            print("✅ Lambda response has correct format")
            
            response_body = result['response'].get('responseBody', {})
            if 'application/json' in response_body:
                body = response_body['application/json'].get('body', '{}')
                try:
                    parsed_body = json.loads(body)
                    print(f"📋 Response body: {json.dumps(parsed_body, indent=2)}")
                    return True
                except:
                    print(f"📋 Response body (raw): {body}")
                    return True
            else:
                print("⚠️  No JSON response body found")
                return False
        else:
            print("❌ Lambda response format is incorrect")
            return False
            
    except Exception as e:
        print(f"❌ Lambda test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_web_api():
    """Test the Web API endpoint"""
    
    try:
        print("🌐 Testing Web API endpoint...")
        
        api_url = "https://aecstvj5pg.execute-api.us-east-1.amazonaws.com/prod/chat"
        
        test_message = {
            "message": "Check security services status in us-east-1"
        }
        
        response = requests.post(
            api_url,
            json=test_message,
            headers={
                'Content-Type': 'application/json',
                'Origin': 'http://aws-security-agentcore-frontend-67a89eaf.s3-website-us-east-1.amazonaws.com'
            },
            timeout=30
        )
        
        print(f"Web API response status: {response.status_code}")
        print(f"Response: {response.text}")
        
        if response.status_code == 200:
            print("✅ Web API responded successfully")
            return True
        else:
            print(f"❌ Web API failed: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ Web API test failed: {e}")
        return False

def main():
    """Run complete end-to-end testing"""
    
    print("🚀 COMPLETE END-TO-END TESTING")
    print("="*80)
    
    results = {}
    
    # Test 1: OAuth Token
    print("\n1️⃣  TESTING OAUTH TOKEN")
    print("-"*40)
    token = test_oauth_token()
    results['oauth'] = token is not None
    
    # Test 2: Gateway (if token works)
    if token:
        print("\n2️⃣  TESTING GATEWAY")
        print("-"*40)
        results['gateway'] = test_gateway_with_token(token)
    else:
        results['gateway'] = False
        print("\n2️⃣  SKIPPING GATEWAY (no token)")
    
    # Test 3: Security Lambda
    print("\n3️⃣  TESTING SECURITY LAMBDA")
    print("-"*40)
    results['lambda'] = test_security_lambda()
    
    # Test 4: Web API
    print("\n4️⃣  TESTING WEB API")
    print("-"*40)
    results['web_api'] = test_web_api()
    
    # Summary
    print("\n" + "="*80)
    print("🎯 TEST RESULTS SUMMARY")
    print("="*80)
    
    for test_name, passed in results.items():
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"{test_name.upper():15} {status}")
    
    total_tests = len(results)
    passed_tests = sum(results.values())
    
    print(f"\nOVERALL: {passed_tests}/{total_tests} tests passed ({passed_tests/total_tests*100:.1f}%)")
    
    if passed_tests == total_tests:
        print("🎉 ALL TESTS PASSED! The solution is working end-to-end!")
    elif passed_tests >= total_tests * 0.75:
        print("✅ MOSTLY WORKING! Minor issues to fix.")
    else:
        print("⚠️  NEEDS WORK! Several components need attention.")

if __name__ == "__main__":
    main()
