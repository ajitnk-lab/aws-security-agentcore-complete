#!/usr/bin/env python3
"""Continue Bedrock Agent setup from existing agent"""

import boto3
import json
import sys
import time

def continue_agent_setup():
    """Continue setup from existing agent"""
    try:
        # Initialize clients
        bedrock_client = boto3.client('bedrock-agent', region_name='us-east-1')
        lambda_client = boto3.client('lambda', region_name='us-east-1')
        
        agent_id = "G0XCQGFBOA"  # Existing agent ID
        
        # Check current status
        response = bedrock_client.get_agent(agentId=agent_id)
        print(f"Current agent status: {response['agent']['agentStatus']}")
        
        # Load Lambda config to get ARN
        try:
            with open("../security_lambda/lambda-config.json", "r") as f:
                lambda_config = json.load(f)
            lambda_arn = lambda_config["function_arn"]
            print(f"Using Lambda ARN: {lambda_arn}")
        except:
            print("ERROR: Could not load Lambda config")
            return False
        
        # Check if action group exists
        try:
            action_groups = bedrock_client.list_agent_action_groups(
                agentId=agent_id,
                agentVersion='DRAFT'
            )
            
            existing_action_group = None
            for ag in action_groups.get('actionGroupSummaries', []):
                if ag['actionGroupName'] == 'SecurityMCPTools':
                    existing_action_group = ag
                    break
            
            if existing_action_group:
                print(f"✅ Action group already exists: {existing_action_group['actionGroupId']}")
                action_group_id = existing_action_group['actionGroupId']
            else:
                print("Creating action group...")
                action_group_id = create_action_group(bedrock_client, agent_id, lambda_arn)
                
        except Exception as e:
            print(f"Creating new action group due to error: {e}")
            action_group_id = create_action_group(bedrock_client, agent_id, lambda_arn)
        
        # Add Lambda permission
        print("Adding Lambda permission...")
        add_lambda_permission(lambda_client, agent_id)
        
        # Prepare agent
        print("Preparing agent...")
        bedrock_client.prepare_agent(agentId=agent_id)
        
        # Wait for agent to be ready
        print("Waiting for agent to reach PREPARED state...")
        if not wait_for_agent_ready(bedrock_client, agent_id):
            return False
        
        # Create agent alias
        print("Creating agent alias...")
        alias_id = create_agent_alias(bedrock_client, agent_id)
        
        # Test agent
        print("Testing agent...")
        test_agent(bedrock_client, agent_id, alias_id)
        
        # Save agent config
        agent_config = {
            "agent_id": agent_id,
            "agent_name": "SecurityMCPToolsAgent",
            "alias_id": alias_id,
            "action_group_id": action_group_id,
            "region": "us-east-1"
        }
        
        with open("agent-config.json", "w") as f:
            json.dump(agent_config, f, indent=2)
        
        print("💾 Saved agent-config.json")
        print("✅ Bedrock Agent setup completed successfully!")
        
        return True
        
    except Exception as e:
        print(f"ERROR: {e}")
        return False

def create_action_group(bedrock_client, agent_id, lambda_arn):
    """Create action group with Function Details"""
    function_schema = {
        "functions": [
            {
                "name": "check_security_services",
                "description": "Use this when you need to check which AWS security services are enabled in a region. Example: 'Check if GuardDuty and Security Hub are enabled in us-east-1'",
                "parameters": {
                    "region": {
                        "description": "AWS region to check (e.g., us-east-1)",
                        "required": True,
                        "type": "string"
                    },
                    "services": {
                        "description": "List of security services to check: guardduty, inspector, securityhub",
                        "required": False,
                        "type": "array"
                    }
                }
            },
            {
                "name": "list_services_in_region",
                "description": "Use this when you need to discover which AWS services are being used in a region. Example: 'What AWS services are running in us-west-2?'",
                "parameters": {
                    "region": {
                        "description": "AWS region to check",
                        "required": True,
                        "type": "string"
                    }
                }
            }
        ]
    }
    
    response = bedrock_client.create_agent_action_group(
        agentId=agent_id,
        agentVersion='DRAFT',
        actionGroupName='SecurityMCPTools',
        description='Security analysis tools via MCP and AgentCore',
        actionGroupExecutor={
            'lambda': lambda_arn
        },
        functionSchema={
            'functions': function_schema['functions']
        },
        actionGroupState='ENABLED'
    )
    
    action_group_id = response['agentActionGroup']['actionGroupId']
    print(f"✅ Created action group: {action_group_id}")
    return action_group_id

def add_lambda_permission(lambda_client, agent_id):
    """Add Lambda resource-based policy"""
    try:
        lambda_client.add_permission(
            FunctionName="SecurityMCPToolsLambda",
            StatementId=f'bedrock-agent-{agent_id}',
            Action='lambda:InvokeFunction',
            Principal='bedrock.amazonaws.com',
            SourceArn=f'arn:aws:bedrock:us-east-1:*:agent/{agent_id}'
        )
        print("✅ Added Lambda permission")
    except lambda_client.exceptions.ResourceConflictException:
        print("✅ Lambda permission already exists")

def wait_for_agent_ready(bedrock_client, agent_id):
    """Wait for agent to reach PREPARED state"""
    max_attempts = 15
    attempt = 0
    
    while attempt < max_attempts:
        try:
            response = bedrock_client.get_agent(agentId=agent_id)
            status = response['agent']['agentStatus']
            
            print(f"Agent status: {status} (attempt {attempt + 1}/{max_attempts})")
            
            if status == 'PREPARED':
                print("✅ Agent is ready!")
                time.sleep(10)  # Stabilization wait
                return True
            elif status == 'FAILED':
                print("❌ Agent preparation failed")
                return False
            
            time.sleep(20)
            attempt += 1
            
        except Exception as e:
            print(f"ERROR checking status: {e}")
            time.sleep(20)
            attempt += 1
    
    return False

def create_agent_alias(bedrock_client, agent_id):
    """Create agent alias"""
    try:
        response = bedrock_client.create_agent_alias(
            agentId=agent_id,
            aliasName='SecurityMCPToolsAlias',
            description='Alias for Security MCP Tools Agent'
        )
        
        alias_id = response['agentAlias']['agentAliasId']
        print(f"✅ Created agent alias: {alias_id}")
        return alias_id
        
    except Exception as e:
        print(f"ERROR creating alias: {e}")
        # Try to get existing alias
        try:
            aliases = bedrock_client.list_agent_aliases(agentId=agent_id)
            for alias in aliases.get('agentAliasSummaries', []):
                if alias['aliasName'] == 'SecurityMCPToolsAlias':
                    print(f"✅ Using existing alias: {alias['agentAliasId']}")
                    return alias['agentAliasId']
        except:
            pass
        raise

def test_agent(bedrock_client, agent_id, alias_id):
    """Test agent"""
    try:
        bedrock_runtime = boto3.client('bedrock-agent-runtime', region_name='us-east-1')
        
        response = bedrock_runtime.invoke_agent(
            agentId=agent_id,
            agentAliasId=alias_id,
            sessionId='test-session-1',
            inputText="List AWS services in us-east-1"
        )
        
        result_text = ""
        for event in response['completion']:
            if 'chunk' in event:
                chunk = event['chunk']
                if 'bytes' in chunk:
                    result_text += chunk['bytes'].decode('utf-8')
        
        print(f"✅ Agent test successful")
        print(f"Response preview: {result_text[:200]}...")
        return True
        
    except Exception as e:
        print(f"ERROR testing agent: {e}")
        return False

if __name__ == "__main__":
    success = continue_agent_setup()
    sys.exit(0 if success else 1)
