#!/usr/bin/env python3
"""Deploy MCP Server to AgentCore Runtime using official AWS method"""

import os
import subprocess
import json
import time

def deploy_mcp_server():
    """Deploy MCP server using official bedrock-agentcore-starter-toolkit"""
    
    try:
        print("🚀 Deploying MCP Server to AgentCore Runtime using official AWS method")
        
        # Step 1: Install the correct toolkit
        print("\n📦 Installing bedrock-agentcore-starter-toolkit...")
        result = subprocess.run([
            "pip", "install", "bedrock-agentcore-starter-toolkit"
        ], capture_output=True, text=True)
        
        if result.returncode != 0:
            print(f"❌ Failed to install toolkit: {result.stderr}")
            return False
        
        print("✅ Toolkit installed successfully")
        
        # Step 2: Prepare MCP server directory
        mcp_dir = "/persistent/home/ubuntu/workspace/aws-security-agentcore-complete/src/mcp_server"
        
        # Create requirements.txt for MCP server (without agentcore-client)
        requirements_content = """mcp
boto3>=1.34.0
botocore>=1.34.0
pydantic>=2.0.0
loguru>=0.7.0
requests>=2.31.0"""
        
        with open(f"{mcp_dir}/requirements.txt", "w") as f:
            f.write(requirements_content)
        
        print(f"✅ Updated requirements.txt (removed agentcore-client)")
        
        # Step 3: Configure AgentCore
        print("\n⚙️  Configuring AgentCore...")
        
        os.chdir(mcp_dir)
        
        # Use the official agentcore configure command
        configure_cmd = [
            "agentcore", "configure", 
            "-e", "server.py",
            "--protocol", "MCP",
            "--region", "us-east-1",
            "--non-interactive"
        ]
        
        print(f"Running: {' '.join(configure_cmd)}")
        result = subprocess.run(configure_cmd, capture_output=True, text=True)
        
        if result.returncode != 0:
            print(f"❌ Configure failed: {result.stderr}")
            print(f"STDOUT: {result.stdout}")
            
            # Try interactive mode if non-interactive fails
            print("\n🔄 Trying interactive configuration...")
            configure_cmd_interactive = [
                "agentcore", "configure", 
                "-e", "server.py",
                "--protocol", "MCP",
                "--region", "us-east-1"
            ]
            
            print("Please follow the interactive prompts...")
            result = subprocess.run(configure_cmd_interactive)
            
            if result.returncode != 0:
                print("❌ Interactive configuration also failed")
                return False
        
        print("✅ AgentCore configured successfully")
        
        # Step 4: Launch to Runtime
        print("\n🚀 Launching to AgentCore Runtime...")
        
        launch_cmd = ["agentcore", "launch"]
        print(f"Running: {' '.join(launch_cmd)}")
        
        result = subprocess.run(launch_cmd, capture_output=True, text=True)
        
        if result.returncode != 0:
            print(f"❌ Launch failed: {result.stderr}")
            print(f"STDOUT: {result.stdout}")
            return False
        
        print("✅ Successfully launched to AgentCore Runtime")
        print(f"Launch output: {result.stdout}")
        
        # Step 5: Get Runtime status and endpoint
        print("\n📊 Getting Runtime status...")
        
        time.sleep(10)  # Wait for deployment to stabilize
        
        status_cmd = ["agentcore", "status", "--verbose"]
        result = subprocess.run(status_cmd, capture_output=True, text=True)
        
        if result.returncode == 0:
            print("✅ Runtime status retrieved")
            print(f"Status: {result.stdout}")
            
            # Try to extract endpoint URL
            try:
                # Look for endpoint in output
                lines = result.stdout.split('\n')
                endpoint_url = None
                runtime_arn = None
                
                for line in lines:
                    if 'endpoint' in line.lower() or 'url' in line.lower():
                        print(f"Endpoint info: {line}")
                    if 'arn:aws:bedrock-agentcore' in line:
                        runtime_arn = line.strip()
                        print(f"Runtime ARN: {runtime_arn}")
                
                # Save configuration
                config = {
                    "status": "deployed",
                    "runtime_arn": runtime_arn,
                    "endpoint_url": endpoint_url,
                    "timestamp": time.time()
                }
                
                with open("agentcore_runtime_config.json", "w") as f:
                    json.dump(config, f, indent=2)
                
                print("✅ Runtime configuration saved to agentcore_runtime_config.json")
                
            except Exception as e:
                print(f"⚠️  Could not parse endpoint from status: {e}")
        
        else:
            print(f"⚠️  Could not get status: {result.stderr}")
        
        print("\n🎉 MCP Server deployment to AgentCore Runtime completed!")
        print("Next steps:")
        print("1. Check agentcore_runtime_config.json for deployment details")
        print("2. Use the Runtime ARN to create AgentCore Gateway")
        print("3. Update Security Lambda with new Gateway URL")
        
        return True
        
    except Exception as e:
        print(f"❌ Deployment failed with exception: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = deploy_mcp_server()
    if success:
        print("\n✅ SUCCESS: MCP Server deployed to AgentCore Runtime")
    else:
        print("\n❌ FAILED: MCP Server deployment failed")
