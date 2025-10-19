#!/usr/bin/env python3
"""Setup OAuth/Cognito for AgentCore Gateway manually"""

import boto3
import json
import time
import uuid

def setup_oauth_cognito():
    """Setup OAuth/Cognito using AWS CLI/SDK"""
    
    try:
        print("🔐 Setting up OAuth/Cognito for AgentCore Gateway...")
        
        # Initialize clients
        cognito_idp = boto3.client('cognito-idp', region_name='us-east-1')
        
        # Step 1: Create User Pool
        print("1️⃣  Creating Cognito User Pool...")
        
        user_pool_name = f"security-agentcore-pool-{int(time.time())}"
        
        user_pool_response = cognito_idp.create_user_pool(
            PoolName=user_pool_name,
            Policies={
                'PasswordPolicy': {
                    'MinimumLength': 8,
                    'RequireUppercase': False,
                    'RequireLowercase': False,
                    'RequireNumbers': False,
                    'RequireSymbols': False
                }
            },
            AutoVerifiedAttributes=['email'],
            UsernameAttributes=['email'],
            Schema=[
                {
                    'Name': 'email',
                    'AttributeDataType': 'String',
                    'Required': True,
                    'Mutable': True
                }
            ]
        )
        
        user_pool_id = user_pool_response['UserPool']['Id']
        print(f"✅ User Pool created: {user_pool_id}")
        
        # Step 2: Create User Pool Domain
        print("2️⃣  Creating User Pool Domain...")
        
        domain_name = f"security-agentcore-{int(time.time())}"
        
        try:
            domain_response = cognito_idp.create_user_pool_domain(
                Domain=domain_name,
                UserPoolId=user_pool_id
            )
            print(f"✅ Domain created: {domain_name}")
        except Exception as e:
            print(f"⚠️  Domain creation failed: {e}")
            # Try with different name
            domain_name = f"sec-agentcore-{str(uuid.uuid4())[:8]}"
            domain_response = cognito_idp.create_user_pool_domain(
                Domain=domain_name,
                UserPoolId=user_pool_id
            )
            print(f"✅ Domain created: {domain_name}")
        
        # Step 3: Create Resource Server
        print("3️⃣  Creating Resource Server...")
        
        resource_server_response = cognito_idp.create_resource_server(
            UserPoolId=user_pool_id,
            Identifier='gateway-resource-server',
            Name='AgentCore Gateway Resource Server',
            Scopes=[
                {
                    'ScopeName': 'invoke',
                    'ScopeDescription': 'Invoke gateway endpoints'
                }
            ]
        )
        
        print("✅ Resource Server created")
        
        # Step 4: Create User Pool Client
        print("4️⃣  Creating User Pool Client...")
        
        client_response = cognito_idp.create_user_pool_client(
            UserPoolId=user_pool_id,
            ClientName='security-agentcore-client',
            GenerateSecret=True,
            AllowedOAuthFlows=['client_credentials'],
            AllowedOAuthScopes=['gateway-resource-server/invoke'],
            AllowedOAuthFlowsUserPoolClient=True,
            SupportedIdentityProviders=['COGNITO']
        )
        
        client_id = client_response['UserPoolClient']['ClientId']
        print(f"✅ Client created: {client_id}")
        
        # Step 5: Get Client Secret
        print("5️⃣  Getting Client Secret...")
        
        client_details = cognito_idp.describe_user_pool_client(
            UserPoolId=user_pool_id,
            ClientId=client_id
        )
        
        client_secret = client_details['UserPoolClient']['ClientSecret']
        print(f"✅ Client secret obtained")
        
        # Step 6: Build configuration
        token_endpoint = f"https://{domain_name}.auth.us-east-1.amazoncognito.com/oauth2/token"
        
        oauth_config = {
            "user_pool_id": user_pool_id,
            "user_pool_domain": domain_name,
            "client_id": client_id,
            "client_secret": client_secret,
            "token_endpoint": token_endpoint,
            "scope": "gateway-resource-server/invoke",
            "grant_type": "client_credentials"
        }
        
        # Step 7: Save configuration
        with open("oauth_config.json", "w") as f:
            json.dump(oauth_config, f, indent=2)
        
        print("✅ OAuth configuration saved to oauth_config.json")
        
        # Step 8: Test token request
        print("6️⃣  Testing token request...")
        
        import requests
        import base64
        
        credentials = f"{client_id}:{client_secret}"
        encoded_credentials = base64.b64encode(credentials.encode()).decode()
        
        response = requests.post(
            token_endpoint,
            headers={
                'Authorization': f'Basic {encoded_credentials}',
                'Content-Type': 'application/x-www-form-urlencoded'
            },
            data='grant_type=client_credentials',
            timeout=30
        )
        
        if response.status_code == 200:
            token_data = response.json()
            print(f"✅ Token test successful! Expires in {token_data.get('expires_in')}s")
            
            # Save test token
            oauth_config['test_token'] = token_data['access_token']
            oauth_config['test_token_expires_in'] = token_data.get('expires_in')
            
            with open("oauth_config.json", "w") as f:
                json.dump(oauth_config, f, indent=2)
            
        else:
            print(f"❌ Token test failed: {response.status_code} - {response.text}")
            return False
        
        print("\n🎉 OAuth/Cognito setup completed successfully!")
        print(f"User Pool ID: {user_pool_id}")
        print(f"Domain: {domain_name}")
        print(f"Client ID: {client_id}")
        print(f"Token Endpoint: {token_endpoint}")
        print("\nNext: Update Lambda environment variables with these values")
        
        return True
        
    except Exception as e:
        print(f"❌ OAuth setup failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = setup_oauth_cognito()
    if success:
        print("\n✅ SUCCESS: OAuth/Cognito setup completed")
        print("Configuration saved to oauth_config.json")
    else:
        print("\n❌ FAILED: OAuth setup failed")
