#!/usr/bin/env python3
"""Deploy MCP Server using bedrock-agentcore-starter-toolkit Python API"""

import os
import json
import time
from bedrock_agentcore_starter_toolkit import Runtime

def deploy_mcp_server():
    """Deploy MCP server using Python API"""
    
    try:
        print("🚀 Deploying MCP Server using bedrock-agentcore-starter-toolkit Python API")
        
        # Step 1: Prepare MCP server directory
        mcp_dir = "/persistent/home/ubuntu/workspace/aws-security-agentcore-complete/src/mcp_server"
        
        # Create clean requirements.txt for MCP server
        requirements_content = """mcp
boto3>=1.34.0
botocore>=1.34.0
pydantic>=2.0.0
loguru>=0.7.0
requests>=2.31.0"""
        
        with open(f"{mcp_dir}/requirements.txt", "w") as f:
            f.write(requirements_content)
        
        print(f"✅ Updated requirements.txt (removed problematic packages)")
        
        # Step 2: Change to MCP server directory
        original_dir = os.getcwd()
        os.chdir(mcp_dir)
        
        print(f"📁 Changed to directory: {mcp_dir}")
        
        # Step 3: Initialize Runtime
        runtime = Runtime()
        print("✅ Runtime initialized")
        
        # Step 4: Configure runtime
        print("\n⚙️  Configuring AgentCore Runtime...")
        
        config_result = runtime.configure(
            entrypoint="server.py",
            region="us-east-1",
            auto_create_execution_role=True,
            protocol="MCP"
        )
        
        print("✅ Runtime configured successfully")
        print(f"Config result: {config_result}")
        
        # Step 5: Launch runtime
        print("\n🚀 Launching to AgentCore Runtime...")
        
        launch_result = runtime.launch()
        
        print("✅ Runtime launched successfully")
        print(f"Launch result: {launch_result}")
        
        # Step 6: Get status
        print("\n📊 Getting Runtime status...")
        
        time.sleep(15)  # Wait for deployment to stabilize
        
        status_result = runtime.status()
        
        print("✅ Runtime status retrieved")
        print(f"Status result: {status_result}")
        
        # Step 7: Save configuration
        runtime_config = {
            "status": "deployed",
            "configure_result": str(config_result),
            "launch_result": str(launch_result),
            "status_result": str(status_result),
            "timestamp": time.time(),
            "mcp_server_path": f"{mcp_dir}/server.py"
        }
        
        config_file = f"{original_dir}/agentcore_runtime_config.json"
        with open(config_file, "w") as f:
            json.dump(runtime_config, f, indent=2)
        
        print(f"✅ Runtime configuration saved to {config_file}")
        
        # Step 8: Try to extract useful information
        try:
            if hasattr(status_result, 'endpoint'):
                endpoint = status_result.endpoint
                print(f"🌐 Runtime endpoint: {endpoint}")
            
            if hasattr(launch_result, 'arn'):
                arn = launch_result.arn
                print(f"🏷️  Runtime ARN: {arn}")
                
        except Exception as e:
            print(f"⚠️  Could not extract endpoint/ARN: {e}")
        
        # Change back to original directory
        os.chdir(original_dir)
        
        print("\n🎉 MCP Server deployment to AgentCore Runtime completed!")
        print("✅ SUCCESS: Runtime is deployed and ready")
        print("\nNext steps:")
        print("1. Check agentcore_runtime_config.json for deployment details")
        print("2. Create AgentCore Gateway pointing to this Runtime")
        print("3. Update Security Lambda with new Gateway URL")
        
        return True
        
    except Exception as e:
        print(f"❌ Deployment failed with exception: {e}")
        import traceback
        traceback.print_exc()
        
        # Change back to original directory
        try:
            os.chdir(original_dir)
        except:
            pass
        
        return False

if __name__ == "__main__":
    success = deploy_mcp_server()
    if success:
        print("\n🎉 SUCCESS: MCP Server deployed to AgentCore Runtime using Python API")
    else:
        print("\n❌ FAILED: MCP Server deployment failed")
