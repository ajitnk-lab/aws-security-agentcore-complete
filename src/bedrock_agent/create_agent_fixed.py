#!/usr/bin/env python3
"""Create Bedrock Agent with proper wait logic"""

import boto3
import json
import sys
import time

def create_bedrock_agent():
    """Create complete Bedrock Agent setup with proper wait logic"""
    try:
        # Initialize clients
        bedrock_client = boto3.client('bedrock-agent', region_name='us-east-1')
        iam_client = boto3.client('iam', region_name='us-east-1')
        lambda_client = boto3.client('lambda', region_name='us-east-1')
        
        # Step 1: Create IAM role for Bedrock Agent
        print("Creating IAM role for Bedrock Agent...")
        role_arn = create_bedrock_agent_role(iam_client)
        
        # Step 2: Create Bedrock Agent
        print("Creating Bedrock Agent...")
        agent_id = create_agent(bedrock_client, role_arn)
        
        # Step 2.5: Wait for agent to be ready for action group creation
        print("Waiting for agent to be ready for action group creation...")
        wait_for_agent_not_creating(bedrock_client, agent_id)
        
        # Step 3: Create action group with Function Details
        print("Creating action group with Function Details...")
        action_group_id = create_action_group(bedrock_client, agent_id)
        
        # Step 4: Add Lambda resource-based policy
        print("Adding Lambda resource-based policy...")
        add_lambda_permission(lambda_client, agent_id)
        
        # Step 5: Prepare agent
        print("Preparing agent...")
        prepare_agent(bedrock_client, agent_id)
        
        # Step 6: Wait for agent to be ready
        print("Waiting for agent to reach PREPARED state...")
        wait_for_agent_ready(bedrock_client, agent_id)
        
        # Step 7: Create agent alias
        print("Creating agent alias...")
        alias_id = create_agent_alias(bedrock_client, agent_id)
        
        # Step 8: Test agent
        print("Testing agent...")
        test_agent(bedrock_client, agent_id, alias_id)
        
        # Save agent config
        agent_config = {
            "agent_id": agent_id,
            "agent_name": "SecurityMCPToolsAgent",
            "alias_id": alias_id,
            "role_arn": role_arn,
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

def wait_for_agent_not_creating(bedrock_client, agent_id):
    """Wait for agent to exit CREATING state"""
    max_attempts = 10
    attempt = 0
    
    while attempt < max_attempts:
        try:
            response = bedrock_client.get_agent(agentId=agent_id)
            status = response['agent']['agentStatus']
            
            print(f"Agent status: {status} (attempt {attempt + 1}/{max_attempts})")
            
            if status != 'CREATING':
                print("✅ Agent ready for action group creation!")
                return True
            
            time.sleep(15)  # Wait 15 seconds between checks
            attempt += 1
            
        except Exception as e:
            print(f"ERROR checking agent status: {e}")
            time.sleep(15)
            attempt += 1
    
    print("❌ Timeout waiting for agent to exit CREATING state")
    return False

def create_bedrock_agent_role(iam_client):
    """Create IAM role for Bedrock Agent"""
    role_name = "BedrockAgentSecurityMCPRole"
    
    trust_policy = {
        "Version": "2012-10-17",
        "Statement": [
            {
                "Effect": "Allow",
                "Principal": {"Service": "bedrock.amazonaws.com"},
                "Action": "sts:AssumeRole"
            }
        ]
    }
    
    try:
        role_response = iam_client.create_role(
            RoleName=role_name,
            AssumeRolePolicyDocument=json.dumps(trust_policy),
            Description="Role for Bedrock Agent to invoke Security MCP Tools"
        )
        role_arn = role_response['Role']['Arn']
    except iam_client.exceptions.EntityAlreadyExistsException:
        role_response = iam_client.get_role(RoleName=role_name)
        role_arn = role_response['Role']['Arn']
    
    # Attach bedrock:InvokeModel permission
    policy_document = {
        "Version": "2012-10-17",
        "Statement": [
            {
                "Effect": "Allow",
                "Action": [
                    "bedrock:InvokeModel",
                    "bedrock:InvokeModelWithResponseStream"
                ],
                "Resource": "*"
            },
            {
                "Effect": "Allow",
                "Action": [
                    "lambda:InvokeFunction"
                ],
                "Resource": "*"
            }
        ]
    }
    
    policy_name = "BedrockAgentSecurityMCPPolicy"
    try:
        iam_client.create_role_policy(
            RoleName=role_name,
            PolicyName=policy_name,
            PolicyDocument=json.dumps(policy_document)
        )
    except:
        pass  # Policy might already exist
    
    print(f"✅ Created/updated IAM role: {role_arn}")
    return role_arn

def create_agent(bedrock_client, role_arn):
    """Create Bedrock Agent"""
    agent_name = "SecurityMCPToolsAgent"
    
    try:
        response = bedrock_client.create_agent(
            agentName=agent_name,
            description="AWS security analysis agent using MCP tools via AgentCore",
            foundationModel="anthropic.claude-3-sonnet-20240229-v1:0",
            instruction="""You are an AWS security analysis assistant. You have access to 6 security tools:

1. CheckSecurityServices - Check which AWS security services are enabled
2. GetSecurityFindings - Retrieve security findings from services
3. CheckStorageEncryption - Check encryption status of storage resources
4. CheckNetworkSecurity - Check network security configurations
5. ListServicesInRegion - List AWS services in a region
6. GetStoredSecurityContext - Retrieve stored security context

Always provide clear, actionable security recommendations based on the analysis results.""",
            agentResourceRoleArn=role_arn,
            idleSessionTTLInSeconds=1800
        )
        
        agent_id = response['agent']['agentId']
        print(f"✅ Created Bedrock Agent: {agent_id}")
        return agent_id
        
    except Exception as e:
        print(f"ERROR creating agent: {e}")
        raise

def create_action_group(bedrock_client, agent_id):
    """Create action group with Function Details for all 6 tools"""
    
    # Load Lambda config to get ARN
    try:
        with open("../security_lambda/lambda-config.json", "r") as f:
            lambda_config = json.load(f)
        lambda_arn = lambda_config["function_arn"]
    except:
        lambda_arn = "arn:aws:lambda:us-east-1:039920874011:function:SecurityMCPToolsLambda"
    
    # Define function details for all 6 tools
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
                        "description": "List of security services to check: guardduty, inspector, securityhub, accessanalyzer, trustedadvisor, macie",
                        "required": False,
                        "type": "array"
                    }
                }
            },
            {
                "name": "get_security_findings",
                "description": "Use this when you need to retrieve security findings from AWS security services. Example: 'Get the latest GuardDuty findings from us-east-1'",
                "parameters": {
                    "region": {
                        "description": "AWS region to check",
                        "required": True,
                        "type": "string"
                    },
                    "service": {
                        "description": "Security service: guardduty, securityhub, or inspector",
                        "required": True,
                        "type": "string"
                    },
                    "max_findings": {
                        "description": "Maximum number of findings to retrieve",
                        "required": False,
                        "type": "number"
                    },
                    "severity": {
                        "description": "Filter by severity: LOW, MEDIUM, HIGH, CRITICAL",
                        "required": False,
                        "type": "string"
                    }
                }
            },
            {
                "name": "check_storage_encryption",
                "description": "Use this when you need to check if storage resources have encryption enabled. Example: 'Check if my S3 buckets and EBS volumes are encrypted'",
                "parameters": {
                    "region": {
                        "description": "AWS region to check",
                        "required": True,
                        "type": "string"
                    },
                    "services": {
                        "description": "Storage services to check: s3, ebs, rds, dynamodb, efs, elasticache",
                        "required": False,
                        "type": "array"
                    }
                }
            },
            {
                "name": "check_network_security",
                "description": "Use this when you need to check network security configurations for data in transit. Example: 'Check if my load balancers are using HTTPS'",
                "parameters": {
                    "region": {
                        "description": "AWS region to check",
                        "required": True,
                        "type": "string"
                    },
                    "services": {
                        "description": "Network services to check: elb, vpc, apigateway, cloudfront",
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
            },
            {
                "name": "get_stored_security_context",
                "description": "Use this when you need to retrieve previously stored security service data. Example: 'Show me the security services data I stored earlier for us-east-1'",
                "parameters": {
                    "region": {
                        "description": "AWS region to retrieve data for",
                        "required": True,
                        "type": "string"
                    },
                    "detailed": {
                        "description": "Return detailed data",
                        "required": False,
                        "type": "boolean"
                    }
                }
            }
        ]
    }
    
    try:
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
        
    except Exception as e:
        print(f"ERROR creating action group: {e}")
        raise

def add_lambda_permission(lambda_client, agent_id):
    """Add Lambda resource-based policy to allow bedrock.amazonaws.com"""
    try:
        function_name = "SecurityMCPToolsLambda"
        
        lambda_client.add_permission(
            FunctionName=function_name,
            StatementId=f'bedrock-agent-{agent_id}',
            Action='lambda:InvokeFunction',
            Principal='bedrock.amazonaws.com',
            SourceArn=f'arn:aws:bedrock:us-east-1:*:agent/{agent_id}'
        )
        print("✅ Added Lambda permission for Bedrock Agent")
        
    except lambda_client.exceptions.ResourceConflictException:
        print("✅ Lambda permission already exists")
    except Exception as e:
        print(f"WARNING: Could not add Lambda permission: {e}")

def prepare_agent(bedrock_client, agent_id):
    """Prepare agent"""
    try:
        response = bedrock_client.prepare_agent(agentId=agent_id)
        print(f"✅ Agent preparation initiated: {response['agentStatus']}")
        
    except Exception as e:
        print(f"ERROR preparing agent: {e}")
        raise

def wait_for_agent_ready(bedrock_client, agent_id):
    """Wait for agent to reach PREPARED state"""
    max_attempts = 20
    attempt = 0
    
    while attempt < max_attempts:
        try:
            response = bedrock_client.get_agent(agentId=agent_id)
            status = response['agent']['agentStatus']
            
            print(f"Agent status: {status} (attempt {attempt + 1}/{max_attempts})")
            
            if status == 'PREPARED':
                print("✅ Agent is ready!")
                # Additional stabilization wait
                print("Waiting additional 15s for stabilization...")
                time.sleep(15)
                return True
            elif status == 'FAILED':
                print("❌ Agent preparation failed")
                return False
            
            time.sleep(30)  # Wait 30 seconds between checks
            attempt += 1
            
        except Exception as e:
            print(f"ERROR checking agent status: {e}")
            time.sleep(30)
            attempt += 1
    
    print("❌ Timeout waiting for agent to be ready")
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
        raise

def test_agent(bedrock_client, agent_id, alias_id):
    """Test agent with invoke-agent API"""
    try:
        bedrock_runtime = boto3.client('bedrock-agent-runtime', region_name='us-east-1')
        
        test_query = "Check which security services are enabled in us-east-1"
        
        response = bedrock_runtime.invoke_agent(
            agentId=agent_id,
            agentAliasId=alias_id,
            sessionId='test-session-1',
            inputText=test_query
        )
        
        # Process streaming response
        result_text = ""
        for event in response['completion']:
            if 'chunk' in event:
                chunk = event['chunk']
                if 'bytes' in chunk:
                    result_text += chunk['bytes'].decode('utf-8')
        
        print(f"✅ Agent test successful")
        print(f"Query: {test_query}")
        print(f"Response: {result_text[:500]}...")  # First 500 chars
        
        return True
        
    except Exception as e:
        print(f"ERROR testing agent: {e}")
        return False

if __name__ == "__main__":
    success = create_bedrock_agent()
    sys.exit(0 if success else 1)
