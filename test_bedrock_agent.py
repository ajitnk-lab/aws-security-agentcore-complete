#!/usr/bin/env python3
"""Test the Bedrock Agent with updated Security Lambda"""

import boto3
import json
import time

def test_bedrock_agent():
    """Test the Bedrock Agent end-to-end"""
    
    # Agent details from conversation summary
    agent_id = "G0XCQGFBOA"
    agent_alias_id = "G9CPSC8W3W"
    
    try:
        # Initialize Bedrock Agent Runtime client
        bedrock_agent_runtime = boto3.client('bedrock-agent-runtime', region_name='us-east-1')
        
        # Test cases
        test_cases = [
            {
                'name': 'Check Security Services',
                'input': 'Check the security services status in us-east-1'
            },
            {
                'name': 'Get Security Findings',
                'input': 'Get security findings from GuardDuty with high severity'
            },
            {
                'name': 'Check Storage Encryption',
                'input': 'Check storage encryption for S3 and EBS services'
            }
        ]
        
        for i, test_case in enumerate(test_cases, 1):
            print(f"\n{'='*80}")
            print(f"TEST {i}: {test_case['name']}")
            print(f"{'='*80}")
            print(f"Input: {test_case['input']}")
            
            try:
                # Create session
                session_id = f"test-session-{int(time.time())}"
                
                # Invoke agent
                print(f"\nInvoking agent {agent_id} with alias {agent_alias_id}...")
                
                response = bedrock_agent_runtime.invoke_agent(
                    agentId=agent_id,
                    agentAliasId=agent_alias_id,
                    sessionId=session_id,
                    inputText=test_case['input']
                )
                
                print("✅ Agent invoked successfully")
                
                # Process response stream
                response_text = ""
                for event in response['completion']:
                    if 'chunk' in event:
                        chunk = event['chunk']
                        if 'bytes' in chunk:
                            response_text += chunk['bytes'].decode('utf-8')
                
                print(f"\n📋 RESPONSE:")
                print("-" * 80)
                print(response_text)
                print("-" * 80)
                
                # Check if response contains action group results
                if "security" in response_text.lower() or "guardduty" in response_text.lower() or "findings" in response_text.lower():
                    print("✅ Response contains security-related content - likely successful!")
                else:
                    print("⚠️  Response seems generic - may not have called action group")
                
            except Exception as e:
                print(f"❌ Test failed: {e}")
                import traceback
                traceback.print_exc()
            
            print(f"\nWaiting 5 seconds before next test...")
            time.sleep(5)
        
        print(f"\n{'='*80}")
        print("🎉 TESTING COMPLETE")
        print("Check the responses above to see if the agent is calling the action groups correctly.")
        print("If responses are generic, the agent may not be using the action groups.")
        print("If responses contain specific security data, the end-to-end flow is working!")
        print(f"{'='*80}")
        
    except Exception as e:
        print(f"❌ Failed to test Bedrock Agent: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_bedrock_agent()
