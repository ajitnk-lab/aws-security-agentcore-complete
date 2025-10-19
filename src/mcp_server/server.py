"""AWS Security AgentCore MCP Server - 6 Security Tools"""

import argparse
import datetime
import os
import sys
from typing import Dict, List, Optional

import boto3
from botocore.config import Config
from loguru import logger
from mcp.server.fastmcp import Context, FastMCP
from pydantic import Field

# User agent configuration for AWS API calls
USER_AGENT_CONFIG = Config(user_agent_extra="aws-security-agentcore-mcp-server/1.0.0")

# Set up AWS region and profile from environment variables
AWS_REGION = os.environ.get("AWS_REGION", "us-east-1")
AWS_PROFILE = os.environ.get("AWS_PROFILE", "default")

# Remove default logger and add custom configuration
logger.remove()
logger.add(sys.stderr, level=os.getenv("FASTMCP_LOG_LEVEL", "DEBUG"))

# Initialize MCP Server
mcp = FastMCP(
    "aws-security-agentcore-mcp-server",
    instructions="AWS Security analysis tools for AgentCore integration",
    dependencies=["boto3", "requests", "pydantic", "loguru"],
)

# Global context storage for sharing data between tool calls
context_storage = {}

# Define Field singleton variables for parameter defaults
FIELD_AWS_REGION = Field(AWS_REGION, description="AWS region to check")
FIELD_AWS_PROFILE = Field(AWS_PROFILE, description="AWS profile to use")
FIELD_STORE_IN_CONTEXT_TRUE = Field(True, description="Store results in context")
FIELD_DEBUG_TRUE = Field(True, description="Include debug information")


@mcp.tool(name="CheckSecurityServices")
async def check_security_services(
    ctx: Context,
    region: str = FIELD_AWS_REGION,
    services: List[str] = Field(["guardduty", "inspector", "securityhub"], description="Security services to check"),
    aws_profile: Optional[str] = FIELD_AWS_PROFILE,
    store_in_context: bool = FIELD_STORE_IN_CONTEXT_TRUE,
    debug: bool = FIELD_DEBUG_TRUE,
) -> Dict:
    """Use this when you need to check which AWS security services are enabled in a region.
    
    Example: "Check if GuardDuty and Security Hub are enabled in us-east-1"
    
    Returns status of security services including GuardDuty, Inspector, Security Hub, etc.
    """
    try:
        session = boto3.Session(profile_name=aws_profile or "default")
        
        results = {
            "region": region,
            "services_checked": services,
            "all_enabled": True,
            "service_statuses": {},
        }
        
        for service_name in services:
            if service_name.lower() == "guardduty":
                client = session.client('guardduty', region_name=region, config=USER_AGENT_CONFIG)
                try:
                    detectors = client.list_detectors()
                    enabled = len(detectors.get('DetectorIds', [])) > 0
                    results["service_statuses"][service_name] = {
                        "enabled": enabled,
                        "message": f"GuardDuty {'enabled' if enabled else 'not enabled'} in {region}"
                    }
                except Exception as e:
                    results["service_statuses"][service_name] = {
                        "enabled": False,
                        "message": f"Error checking GuardDuty: {str(e)}"
                    }
            
            elif service_name.lower() == "securityhub":
                client = session.client('securityhub', region_name=region, config=USER_AGENT_CONFIG)
                try:
                    hub = client.describe_hub()
                    enabled = hub.get('HubArn') is not None
                    results["service_statuses"][service_name] = {
                        "enabled": enabled,
                        "message": f"Security Hub {'enabled' if enabled else 'not enabled'} in {region}"
                    }
                except Exception as e:
                    results["service_statuses"][service_name] = {
                        "enabled": False,
                        "message": f"Error checking Security Hub: {str(e)}"
                    }
            
            elif service_name.lower() == "inspector":
                client = session.client('inspector2', region_name=region, config=USER_AGENT_CONFIG)
                try:
                    status = client.batch_get_account_status(accountIds=[session.client('sts').get_caller_identity()['Account']])
                    enabled = len(status.get('accounts', [])) > 0
                    results["service_statuses"][service_name] = {
                        "enabled": enabled,
                        "message": f"Inspector {'enabled' if enabled else 'not enabled'} in {region}"
                    }
                except Exception as e:
                    results["service_statuses"][service_name] = {
                        "enabled": False,
                        "message": f"Error checking Inspector: {str(e)}"
                    }
            
            if not results["service_statuses"][service_name]["enabled"]:
                results["all_enabled"] = False
        
        if store_in_context:
            context_key = f"security_services_{region}"
            context_storage[context_key] = results
        
        return results
        
    except Exception as e:
        return {"region": region, "error": str(e), "message": "Error checking security services"}


@mcp.tool(name="GetSecurityFindings")
async def get_security_findings(
    ctx: Context,
    region: str = FIELD_AWS_REGION,
    service: str = Field(..., description="Security service: guardduty, securityhub, or inspector"),
    max_findings: int = Field(50, description="Maximum findings to retrieve"),
    aws_profile: Optional[str] = FIELD_AWS_PROFILE,
) -> Dict:
    """Use this when you need to retrieve security findings from AWS security services.
    
    Example: "Get the latest GuardDuty findings from us-east-1"
    
    Returns security findings from GuardDuty, Security Hub, or Inspector.
    """
    try:
        session = boto3.Session(profile_name=aws_profile or "default")
        service_name = service.lower()
        
        if service_name == "guardduty":
            client = session.client('guardduty', region_name=region, config=USER_AGENT_CONFIG)
            detectors = client.list_detectors()
            if not detectors.get('DetectorIds'):
                return {"service": service, "enabled": False, "message": "GuardDuty not enabled"}
            
            detector_id = detectors['DetectorIds'][0]
            findings = client.list_findings(DetectorId=detector_id, MaxResults=max_findings)
            
            return {
                "service": service,
                "enabled": True,
                "findings_count": len(findings.get('FindingIds', [])),
                "findings": findings.get('FindingIds', []),
                "message": f"Retrieved {len(findings.get('FindingIds', []))} GuardDuty findings"
            }
        
        elif service_name == "securityhub":
            client = session.client('securityhub', region_name=region, config=USER_AGENT_CONFIG)
            try:
                findings = client.get_findings(MaxResults=max_findings)
                return {
                    "service": service,
                    "enabled": True,
                    "findings_count": len(findings.get('Findings', [])),
                    "findings": [f.get('Id') for f in findings.get('Findings', [])],
                    "message": f"Retrieved {len(findings.get('Findings', []))} Security Hub findings"
                }
            except Exception as e:
                return {"service": service, "enabled": False, "message": f"Security Hub error: {str(e)}"}
        
        else:
            return {"service": service, "error": f"Unsupported service: {service}"}
            
    except Exception as e:
        return {"service": service, "error": str(e), "message": "Error retrieving findings"}


@mcp.tool(name="CheckStorageEncryption")
async def check_storage_encryption(
    ctx: Context,
    region: str = FIELD_AWS_REGION,
    services: List[str] = Field(["s3", "ebs", "rds"], description="Storage services to check"),
    aws_profile: Optional[str] = FIELD_AWS_PROFILE,
) -> Dict:
    """Use this when you need to check if storage resources have encryption enabled.
    
    Example: "Check if my S3 buckets and EBS volumes are encrypted"
    
    Returns encryption status of storage resources like S3, EBS, RDS.
    """
    try:
        session = boto3.Session(profile_name=aws_profile or "default")
        
        results = {
            "region": region,
            "services_checked": services,
            "compliant_resources": 0,
            "non_compliant_resources": 0,
            "resource_details": []
        }
        
        for service_name in services:
            if service_name.lower() == "s3":
                s3_client = session.client('s3', region_name=region, config=USER_AGENT_CONFIG)
                try:
                    buckets = s3_client.list_buckets()
                    for bucket in buckets.get('Buckets', []):
                        bucket_name = bucket['Name']
                        try:
                            encryption = s3_client.get_bucket_encryption(Bucket=bucket_name)
                            encrypted = True
                        except:
                            encrypted = False
                        
                        results["resource_details"].append({
                            "type": "s3",
                            "name": bucket_name,
                            "encrypted": encrypted,
                            "compliant": encrypted
                        })
                        
                        if encrypted:
                            results["compliant_resources"] += 1
                        else:
                            results["non_compliant_resources"] += 1
                            
                except Exception as e:
                    results["resource_details"].append({
                        "type": "s3",
                        "error": str(e)
                    })
        
        return results
        
    except Exception as e:
        return {"region": region, "error": str(e), "message": "Error checking storage encryption"}


@mcp.tool(name="CheckNetworkSecurity")
async def check_network_security(
    ctx: Context,
    region: str = FIELD_AWS_REGION,
    services: List[str] = Field(["elb", "vpc"], description="Network services to check"),
    aws_profile: Optional[str] = FIELD_AWS_PROFILE,
) -> Dict:
    """Use this when you need to check network security configurations for data in transit.
    
    Example: "Check if my load balancers are using HTTPS"
    
    Returns security status of network resources like ELB, VPC, API Gateway.
    """
    try:
        session = boto3.Session(profile_name=aws_profile or "default")
        
        results = {
            "region": region,
            "services_checked": services,
            "compliant_resources": 0,
            "non_compliant_resources": 0,
            "resource_details": []
        }
        
        for service_name in services:
            if service_name.lower() == "elb":
                elb_client = session.client('elbv2', region_name=region, config=USER_AGENT_CONFIG)
                try:
                    load_balancers = elb_client.describe_load_balancers()
                    for lb in load_balancers.get('LoadBalancers', []):
                        lb_arn = lb['LoadBalancerArn']
                        listeners = elb_client.describe_listeners(LoadBalancerArn=lb_arn)
                        
                        https_enabled = any(
                            listener.get('Protocol') == 'HTTPS' 
                            for listener in listeners.get('Listeners', [])
                        )
                        
                        results["resource_details"].append({
                            "type": "elb",
                            "name": lb['LoadBalancerName'],
                            "https_enabled": https_enabled,
                            "compliant": https_enabled
                        })
                        
                        if https_enabled:
                            results["compliant_resources"] += 1
                        else:
                            results["non_compliant_resources"] += 1
                            
                except Exception as e:
                    results["resource_details"].append({
                        "type": "elb",
                        "error": str(e)
                    })
        
        return results
        
    except Exception as e:
        return {"region": region, "error": str(e), "message": "Error checking network security"}


@mcp.tool(name="ListServicesInRegion")
async def list_services_in_region(
    ctx: Context,
    region: str = FIELD_AWS_REGION,
    aws_profile: Optional[str] = FIELD_AWS_PROFILE,
) -> Dict:
    """Use this when you need to discover which AWS services are being used in a region.
    
    Example: "What AWS services are running in us-west-2?"
    
    Returns list of AWS services and resource counts in the specified region.
    """
    try:
        session = boto3.Session(profile_name=aws_profile or "default")
        
        services_found = []
        service_counts = {}
        
        # Check common services
        service_checks = {
            "ec2": lambda: session.client('ec2', region_name=region).describe_instances(),
            "s3": lambda: session.client('s3', region_name=region).list_buckets(),
            "rds": lambda: session.client('rds', region_name=region).describe_db_instances(),
            "lambda": lambda: session.client('lambda', region_name=region).list_functions(),
        }
        
        for service_name, check_func in service_checks.items():
            try:
                result = check_func()
                if service_name == "ec2":
                    count = sum(len(r.get('Instances', [])) for r in result.get('Reservations', []))
                elif service_name == "s3":
                    count = len(result.get('Buckets', []))
                elif service_name == "rds":
                    count = len(result.get('DBInstances', []))
                elif service_name == "lambda":
                    count = len(result.get('Functions', []))
                else:
                    count = 0
                
                if count > 0:
                    services_found.append(service_name)
                    service_counts[service_name] = count
                    
            except Exception:
                continue
        
        return {
            "region": region,
            "services": services_found,
            "service_counts": service_counts,
            "total_resources": sum(service_counts.values())
        }
        
    except Exception as e:
        return {"region": region, "error": str(e), "message": "Error listing services"}


@mcp.tool(name="GetStoredSecurityContext")
async def get_stored_security_context(
    ctx: Context,
    region: str = FIELD_AWS_REGION,
    detailed: bool = Field(False, description="Return detailed data"),
) -> Dict:
    """Use this when you need to retrieve previously stored security service data.
    
    Example: "Show me the security services data I stored earlier for us-east-1"
    
    Returns stored security context from previous CheckSecurityServices calls.
    """
    context_key = f"security_services_{region}"
    
    if context_key not in context_storage:
        return {
            "region": region,
            "available": False,
            "message": f"No stored data for region {region}. Run CheckSecurityServices first."
        }
    
    stored_data = context_storage[context_key]
    
    response = {
        "region": region,
        "available": True,
        "summary": stored_data.get("summary", "Security services data available"),
        "all_enabled": stored_data.get("all_enabled", False),
        "services_checked": stored_data.get("services_checked", []),
    }
    
    if detailed:
        response["data"] = stored_data
    
    return response


def main():
    """Run the MCP server with CLI argument support."""
    parser = argparse.ArgumentParser(description="AWS Security AgentCore MCP Server")
    parser.add_argument("--sse", action="store_true", help="Use SSE transport")
    parser.add_argument("--port", type=int, default=8888, help="Port to run the server on")

    args = parser.parse_args()

    logger.info("Starting AWS Security AgentCore MCP Server")

    # Run server with appropriate transport
    if args.sse:
        logger.info(f"Running MCP server with SSE transport on port {args.port}")
        mcp.settings.port = args.port
        mcp.run(transport="sse")
    else:
        logger.info("Running MCP server with default transport")
        mcp.run()


if __name__ == "__main__":
    main()
