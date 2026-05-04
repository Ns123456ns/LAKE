#!/bin/bash
# Manual AgentCore Runtime Deployment Script
# Use this if AWS CLI doesn't have bedrock-agentcore-control yet
#
# Required environment variables:
#   AWS_ACCOUNT_ID       - AWS account ID
#   ECR_IMAGE_TAG        - Image tag to deploy (e.g., abc1234-20260227)
#   AGENTCORE_ROLE_ARN   - IAM role ARN for AgentCore execution
#   SECURITY_GROUP       - Security group ID for AgentCore
#   SUBNET_ID            - Subnet ID (must be in AgentCore-supported AZ: use1-az4, use1-az1, use1-az2)

set -e

# Configuration
AGENT_RUNTIME_NAME="LakePocBackendRuntime"
REGION="${AWS_DEFAULT_REGION:-us-east-1}"

# Validate required env vars
for var in AWS_ACCOUNT_ID ECR_IMAGE_TAG AGENTCORE_ROLE_ARN SECURITY_GROUP SUBNET_ID; do
    if [ -z "${!var}" ]; then
        echo "ERROR: $var is not set"
        exit 1
    fi
done

ECR_IMAGE_URI="${AWS_ACCOUNT_ID}.dkr.ecr.${REGION}.amazonaws.com/lake-backend:${ECR_IMAGE_TAG}"

echo "==================================="
echo "AgentCore Runtime Deployment"
echo "==================================="
echo "Runtime Name: $AGENT_RUNTIME_NAME"
echo "ECR Image: $ECR_IMAGE_URI"
echo "Region: $REGION"
echo ""

# Check if bedrock-agentcore-control is available
if ! aws bedrock-agentcore-control help &>/dev/null; then
    echo "ERROR: bedrock-agentcore-control service is not available in your AWS CLI"
    echo ""
    echo "Please either:"
    echo "  - Update AWS CLI: pip install --upgrade awscli"
    echo "  - Deploy via AWS Console: Amazon Bedrock > AgentCore > Create Runtime"
    echo ""
    exit 1
fi

# Check for existing runtime
echo "Checking for existing AgentCore Runtime..."
EXISTING_RUNTIME=$(aws bedrock-agentcore-control list-agent-runtimes \
    --region $REGION \
    --query "agentRuntimes[?agentRuntimeName=='$AGENT_RUNTIME_NAME'].agentRuntimeId" \
    --output text 2>/dev/null || echo "")

if [ -z "$EXISTING_RUNTIME" ]; then
    echo "Creating new AgentCore Runtime..."
    aws bedrock-agentcore-control create-agent-runtime \
        --agent-runtime-name "$AGENT_RUNTIME_NAME" \
        --agent-runtime-artifact "{\"containerConfiguration\":{\"containerUri\":\"$ECR_IMAGE_URI\"}}" \
        --role-arn "$AGENTCORE_ROLE_ARN" \
        --network-configuration "{\"networkMode\":\"VPC\",\"networkModeConfig\":{\"securityGroups\":[\"$SECURITY_GROUP\"],\"subnets\":[\"$SUBNET_ID\"]}}" \
        --protocol-configuration "{\"serverProtocol\":\"HTTP\"}" \
        --region $REGION \
        --output json

    echo ""
    echo "AgentCore Runtime created successfully!"
else
    echo "Found existing runtime ID: $EXISTING_RUNTIME"
    echo "Updating AgentCore Runtime..."
    aws bedrock-agentcore-control update-agent-runtime \
        --agent-runtime-id "$EXISTING_RUNTIME" \
        --agent-runtime-artifact "{\"containerConfiguration\":{\"containerUri\":\"$ECR_IMAGE_URI\"}}" \
        --role-arn "$AGENTCORE_ROLE_ARN" \
        --network-configuration "{\"networkMode\":\"VPC\",\"networkModeConfig\":{\"securityGroups\":[\"$SECURITY_GROUP\"],\"subnets\":[\"$SUBNET_ID\"]}}" \
        --region $REGION \
        --output json

    echo ""
    echo "AgentCore Runtime updated successfully!"
fi

echo ""
echo "Getting runtime status..."
aws bedrock-agentcore-control list-agent-runtimes \
    --region $REGION \
    --query "agentRuntimes[?agentRuntimeName=='$AGENT_RUNTIME_NAME'].{Name:agentRuntimeName,Status:status,ARN:agentRuntimeArn}" \
    --output table

echo ""
echo "==================================="
echo "Deployment Complete!"
echo "==================================="
