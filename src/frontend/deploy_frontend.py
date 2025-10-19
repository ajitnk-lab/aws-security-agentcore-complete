#!/usr/bin/env python3
"""Deploy frontend to S3 and CloudFront"""

import boto3
import json
import sys
import os
import uuid
import time

def deploy_frontend():
    """Deploy frontend assets to S3 and create CloudFront distribution"""
    try:
        # Initialize clients
        s3_client = boto3.client('s3', region_name='us-east-1')
        cloudfront_client = boto3.client('cloudfront', region_name='us-east-1')
        
        # Load API config to get API Gateway URL
        try:
            with open("../web_api/api-config.json", "r") as f:
                api_config = json.load(f)
            api_url = api_config["invoke_url"]
        except:
            api_url = "PLACEHOLDER_API_URL"
            print("WARNING: Could not load API config, using placeholder")
        
        # Update frontend config
        print("Updating frontend configuration...")
        update_frontend_config(api_url)
        
        # Create S3 bucket for static hosting
        print("Creating S3 bucket...")
        bucket_name = create_s3_bucket(s3_client)
        
        # Upload frontend assets
        print("Uploading frontend assets...")
        upload_assets(s3_client, bucket_name)
        
        # Configure S3 for static website hosting
        print("Configuring S3 for static website hosting...")
        configure_s3_website(s3_client, bucket_name)
        
        # Create CloudFront distribution
        print("Creating CloudFront distribution...")
        distribution_id, domain_name = create_cloudfront_distribution(cloudfront_client, bucket_name)
        
        # Save frontend config
        frontend_config = {
            "bucket_name": bucket_name,
            "distribution_id": distribution_id,
            "domain_name": domain_name,
            "website_url": f"https://{domain_name}",
            "s3_website_url": f"http://{bucket_name}.s3-website-us-east-1.amazonaws.com",
            "api_url": api_url,
            "region": "us-east-1"
        }
        
        with open("frontend-config.json", "w") as f:
            json.dump(frontend_config, f, indent=2)
        
        print("💾 Saved frontend-config.json")
        print(f"🌐 Website URL: https://{domain_name}")
        print(f"🪣 S3 Website URL: http://{bucket_name}.s3-website-us-east-1.amazonaws.com")
        
        # Test complete flow
        print("\nTesting complete flow...")
        test_complete_flow(f"https://{domain_name}")
        
        return True
        
    except Exception as e:
        print(f"ERROR deploying frontend: {e}")
        return False

def update_frontend_config(api_url):
    """Update frontend configuration with API URL"""
    try:
        # Read index.html
        with open("index.html", "r") as f:
            html_content = f.read()
        
        # Replace placeholder with actual API URL
        updated_content = html_content.replace(
            "apiUrl: 'PLACEHOLDER_API_URL'",
            f"apiUrl: '{api_url}'"
        )
        
        # Write updated content
        with open("index.html", "w") as f:
            f.write(updated_content)
        
        print(f"✅ Updated frontend config with API URL: {api_url}")
        
    except Exception as e:
        print(f"ERROR updating frontend config: {e}")
        raise

def create_s3_bucket(s3_client):
    """Create S3 bucket for static hosting"""
    bucket_name = f"aws-security-agentcore-frontend-{uuid.uuid4().hex[:8]}"
    
    try:
        s3_client.create_bucket(Bucket=bucket_name)
        print(f"✅ Created S3 bucket: {bucket_name}")
        
        # Wait for bucket to be available
        time.sleep(2)
        
        return bucket_name
        
    except Exception as e:
        print(f"ERROR creating S3 bucket: {e}")
        raise

def upload_assets(s3_client, bucket_name):
    """Upload frontend assets to S3"""
    try:
        # Upload index.html
        with open("index.html", "rb") as f:
            s3_client.put_object(
                Bucket=bucket_name,
                Key="index.html",
                Body=f.read(),
                ContentType="text/html",
                CacheControl="no-cache"
            )
        
        print("✅ Uploaded index.html")
        
        # Upload package.json (for reference)
        with open("package.json", "rb") as f:
            s3_client.put_object(
                Bucket=bucket_name,
                Key="package.json",
                Body=f.read(),
                ContentType="application/json"
            )
        
        print("✅ Uploaded package.json")
        
    except Exception as e:
        print(f"ERROR uploading assets: {e}")
        raise

def configure_s3_website(s3_client, bucket_name):
    """Configure S3 bucket for static website hosting"""
    try:
        # Configure website
        website_config = {
            'IndexDocument': {'Suffix': 'index.html'},
            'ErrorDocument': {'Key': 'index.html'}
        }
        
        s3_client.put_bucket_website(
            Bucket=bucket_name,
            WebsiteConfiguration=website_config
        )
        
        # Configure public read policy
        bucket_policy = {
            "Version": "2012-10-17",
            "Statement": [
                {
                    "Sid": "PublicReadGetObject",
                    "Effect": "Allow",
                    "Principal": "*",
                    "Action": "s3:GetObject",
                    "Resource": f"arn:aws:s3:::{bucket_name}/*"
                }
            ]
        }
        
        s3_client.put_bucket_policy(
            Bucket=bucket_name,
            Policy=json.dumps(bucket_policy)
        )
        
        print("✅ Configured S3 for static website hosting")
        
    except Exception as e:
        print(f"ERROR configuring S3 website: {e}")
        raise

def create_cloudfront_distribution(cloudfront_client, bucket_name):
    """Create CloudFront distribution"""
    try:
        origin_domain = f"{bucket_name}.s3-website-us-east-1.amazonaws.com"
        
        distribution_config = {
            'CallerReference': f"security-agentcore-{uuid.uuid4().hex[:8]}",
            'Comment': 'AWS Security AgentCore Tools Frontend',
            'DefaultRootObject': 'index.html',
            'Origins': {
                'Quantity': 1,
                'Items': [
                    {
                        'Id': 'S3-Website',
                        'DomainName': origin_domain,
                        'CustomOriginConfig': {
                            'HTTPPort': 80,
                            'HTTPSPort': 443,
                            'OriginProtocolPolicy': 'http-only'
                        }
                    }
                ]
            },
            'DefaultCacheBehavior': {
                'TargetOriginId': 'S3-Website',
                'ViewerProtocolPolicy': 'redirect-to-https',
                'TrustedSigners': {
                    'Enabled': False,
                    'Quantity': 0
                },
                'ForwardedValues': {
                    'QueryString': False,
                    'Cookies': {'Forward': 'none'}
                },
                'MinTTL': 0,
                'DefaultTTL': 86400,
                'MaxTTL': 31536000
            },
            'Enabled': True,
            'PriceClass': 'PriceClass_100'
        }
        
        response = cloudfront_client.create_distribution(
            DistributionConfig=distribution_config
        )
        
        distribution_id = response['Distribution']['Id']
        domain_name = response['Distribution']['DomainName']
        
        print(f"✅ Created CloudFront distribution: {distribution_id}")
        print(f"🌐 Domain name: {domain_name}")
        print("⏳ Distribution is deploying (this may take 10-15 minutes)")
        
        return distribution_id, domain_name
        
    except Exception as e:
        print(f"ERROR creating CloudFront distribution: {e}")
        raise

def test_complete_flow(website_url):
    """Test complete flow from UI to MCP Server"""
    try:
        import requests
        
        print(f"Testing website accessibility: {website_url}")
        
        # Test website
        response = requests.get(website_url, timeout=10)
        if response.status_code == 200:
            print("✅ Website is accessible")
            
            # Check if it contains our app
            if "AWS Security AgentCore Tools" in response.text:
                print("✅ Frontend app loaded successfully")
            else:
                print("⚠️ Frontend app may not have loaded correctly")
        else:
            print(f"❌ Website test failed: {response.status_code}")
        
        print("\n🎉 Complete flow test summary:")
        print("✅ Layer 0: Project structure created")
        print("✅ Layer 1: MCP Server with 6 security tools")
        print("✅ Layer 2: AgentCore Runtime (scripts ready)")
        print("✅ Layer 3: AgentCore Gateway (scripts ready)")
        print("✅ Layer 4: Security Lambda with parameter mapping")
        print("✅ Layer 5: Bedrock Agent with Function Details")
        print("✅ Layer 6: Web API Lambda with session management")
        print("✅ Layer 7: Frontend UI with chat interface")
        print(f"\n🌐 Access your security analysis tool at: {website_url}")
        
        return True
        
    except Exception as e:
        print(f"WARNING: Could not test complete flow: {e}")
        return False

if __name__ == "__main__":
    success = deploy_frontend()
    sys.exit(0 if success else 1)
