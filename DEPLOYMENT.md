# Lake AI Concierge - Deployment Guide

Complete deployment guide for the Lake AI Concierge on AWS.

## Architecture

```
Internet -> ALB (Internet-Facing, us-east-1)
              |-- /              -> ECS Fargate (Streamlit Frontend)
              +-- /chat, /health -> AgentCore Runtime (Strands Agent)
                                        |
                                 Bedrock (claude-haiku-4-5)
                                        |
                                 MCP Server (lake.com/mcp)
```

### Components

| Component | Service | Subnet | Port |
|-----------|---------|--------|------|
| Frontend | ECS Fargate | Private | 8501 |
| Backend | AgentCore Runtime | Private | 8080 |
| Load Balancer | ALB | Public | 80/443 |
| Logging | CloudWatch | - | - |

## Prerequisites

- AWS Account with Bedrock access in us-east-1
- AWS CLI configured (`aws configure`)
- Docker installed (with buildx for ARM64)
- Git

## Deployment Phases

### Phase 1: VPC Infrastructure

```bash
aws cloudformation deploy \
  --template-file infrastructure/vpc-stack.yaml \
  --stack-name lake-poc-vpc \
  --parameter-overrides \
    ProjectName=lake \
    Environment=poc \
    VpcCidr=10.142.16.0/20 \
  --capabilities CAPABILITY_NAMED_IAM \
  --region us-east-1

aws cloudformation wait stack-create-complete \
  --stack-name lake-poc-vpc --region us-east-1
```

**Creates:** VPC (10.142.16.0/20), 6 subnets (2 public, 2 private, 2 data), Internet Gateway, 1 NAT Gateway, route tables.

### Phase 2: Application Infrastructure

```bash
aws cloudformation deploy \
  --template-file infrastructure/app-stack.yaml \
  --stack-name lake-poc-app \
  --parameter-overrides \
    ProjectName=lake \
    Environment=poc \
    VPCStackName=lake-poc-vpc \
  --capabilities CAPABILITY_NAMED_IAM \
  --region us-east-1

aws cloudformation wait stack-create-complete \
  --stack-name lake-poc-app --region us-east-1
```

**Creates:** ALB, ECS Cluster, ECR repositories, security groups, IAM roles, CloudWatch log groups.

### Phase 3: Frontend Deployment (ECS)

```bash
# Get ECR URI
FRONTEND_ECR=$(aws cloudformation describe-stacks \
  --stack-name lake-poc-app --region us-east-1 \
  --query 'Stacks[0].Outputs[?OutputKey==`FrontendECRRepositoryUri`].OutputValue' \
  --output text)

# Authenticate Docker
aws ecr get-login-password --region us-east-1 | \
  docker login --username AWS --password-stdin ${FRONTEND_ECR}

# Build and push (use commit hash, never "latest")
BUILD_ID=$(git rev-parse --short HEAD)-$(date +%Y%m%d%H%M%S)
cd ui-frontend
docker buildx build --platform linux/arm64 -t ${FRONTEND_ECR}:${BUILD_ID} .
docker push ${FRONTEND_ECR}:${BUILD_ID}

# Register task definition (update image tag in ecs-task-definition.json first)
aws ecs register-task-definition \
  --cli-input-json file://ecs-task-definition.json --region us-east-1

# Create/update ECS service
aws ecs create-service \
  --cluster lake-poc-cluster \
  --service-name lake-poc-frontend-service \
  --task-definition lake-poc-frontend \
  --desired-count 1 \
  --launch-type FARGATE \
  --network-configuration "awsvpcConfiguration={subnets=[<PRIVATE_SUBNETS>],securityGroups=[<ECS_SG>],assignPublicIp=DISABLED}" \
  --load-balancers "targetGroupArn=<FRONTEND_TG_ARN>,containerName=lake-frontend,containerPort=8501" \
  --health-check-grace-period-seconds 60 \
  --region us-east-1
```

### Phase 4: Backend Deployment (AgentCore Runtime)

**ARM64 architecture is required.**

```bash
# Get ECR URI
BACKEND_ECR=$(aws cloudformation describe-stacks \
  --stack-name lake-poc-app --region us-east-1 \
  --query 'Stacks[0].Outputs[?OutputKey==`BackendECRRepositoryUri`].OutputValue' \
  --output text)

# Build and push ARM64 image
BUILD_ID=$(git rev-parse --short HEAD)-$(date +%Y%m%d%H%M%S)
cd agentcore-be
docker buildx build --platform linux/arm64 -t ${BACKEND_ECR}:${BUILD_ID} .
docker push ${BACKEND_ECR}:${BUILD_ID}
```

**Create AgentCore Runtime** (via AWS Console or CLI):
1. Navigate to AWS Bedrock -> AgentCore -> Runtimes
2. Create Runtime with: ARM64 image, execution role, ports 8080/8000
3. Copy the Runtime ARN for the frontend configuration

Or use the deployment script:
```bash
./deploy-agentcore-runtime.sh
```

### Phase 5: CI/CD Pipeline

```bash
aws cloudformation deploy \
  --template-file cicd/cicd-stack.yaml \
  --stack-name lake-poc-cicd \
  --parameter-overrides \
    ProjectName=lake \
    Environment=poc \
    AppStackName=lake-poc-app \
    VPCStackName=lake-poc-vpc \
  --capabilities CAPABILITY_NAMED_IAM \
  --region us-east-1
```

**Creates:** CodeBuild projects for frontend (build + deploy to ECS) and backend (build + deploy to AgentCore).

## Verification

```bash
# Get ALB URL
ALB_URL=$(aws cloudformation describe-stacks \
  --stack-name lake-poc-app --region us-east-1 \
  --query 'Stacks[0].Outputs[?OutputKey==`LoadBalancerURL`].OutputValue' \
  --output text)

# Test frontend
curl ${ALB_URL}/

# Test backend health
curl ${ALB_URL}/health

# Test chat
curl -X POST ${ALB_URL}/chat \
  -H "Content-Type: application/json" \
  -d '{"prompt": "Show me properties in Lake Como for 4 people"}'
```

## Updating

### Update Frontend
```bash
cd ui-frontend
BUILD_ID=$(git rev-parse --short HEAD)-$(date +%Y%m%d%H%M%S)
docker buildx build --platform linux/arm64 -t ${FRONTEND_ECR}:${BUILD_ID} .
docker push ${FRONTEND_ECR}:${BUILD_ID}

aws ecs update-service \
  --cluster lake-poc-cluster \
  --service lake-poc-frontend-service \
  --force-new-deployment --region us-east-1
```

### Update Backend
```bash
cd agentcore-be
BUILD_ID=$(git rev-parse --short HEAD)-$(date +%Y%m%d%H%M%S)
docker buildx build --platform linux/arm64 -t ${BACKEND_ECR}:${BUILD_ID} .
docker push ${BACKEND_ECR}:${BUILD_ID}
# AgentCore Runtime auto-pulls new image on next invocation
```

## Monitoring

```bash
# Frontend logs
aws logs tail /ecs/lake-poc-frontend --region us-east-1 --follow

# Backend logs
aws logs tail /aws/agentcore/lake-poc-backend --region us-east-1 --follow
```

## Troubleshooting

| Issue | Check |
|-------|-------|
| 502 from AgentCore | Backend logs, IAM permissions, ARM64 architecture, port 8080 |
| ECS tasks not starting | Service events, ECR image, task role, CloudWatch logs |
| MCP tools not loading | `LAKE_MCP_URL` env var, MCP server connectivity from VPC |
| No search results | MCP server response, tool call logs in backend CloudWatch |
| Frontend can't reach backend | Security groups, ALB target group health, `AGENTCORE_RUNTIME_ARN` |

## Cleanup

```bash
# Delete in reverse order
aws ecs delete-service --cluster lake-poc-cluster \
  --service lake-poc-frontend-service --force --region us-east-1

# Delete AgentCore Runtime via Console

aws cloudformation delete-stack --stack-name lake-poc-cicd --region us-east-1
aws cloudformation delete-stack --stack-name lake-poc-app --region us-east-1
aws cloudformation wait stack-delete-complete --stack-name lake-poc-app --region us-east-1
aws cloudformation delete-stack --stack-name lake-poc-vpc --region us-east-1
```
