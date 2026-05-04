# Lake AI AgentCore POC - Full Deployment Workplan

## 📋 Project Overview

| Item | Value |
|------|-------|
| **Customer** | Lake |
| **Environment** | poc |
| **Region** | us-east-1 |
| **Architecture** | ALB → ECS Frontend (Streamlit) → AgentCore Runtime Backend |

## 🏗️ Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              Internet                                        │
└─────────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                    Application Load Balancer (Internet-facing)               │
│                         lake-poc-alb (Port 80/443)                          │
└─────────────────────────────────────────────────────────────────────────────┘
                                    │
                    ┌───────────────┴───────────────┐
                    │ / (Frontend)                   │
                    ▼                               ▼
┌─────────────────────────────────────┐   ┌─────────────────────────────────┐
│     ECS Fargate - Frontend          │   │   AgentCore Runtime - Backend   │
│     Streamlit App (Port 8501)       │──▶│   Strands Agent (Port 8080)     │
│     lake-poc-frontend               │   │   lake-poc-backend              │
└─────────────────────────────────────┘   └─────────────────────────────────┘
                    │                               │
                    ▼                               ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                           Amazon Bedrock                                     │
│             Model: us.anthropic.claude-haiku-4-5-20251001-v1:0             │
└─────────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                  MCP Server: https://mcp.lake.com/mcp                  │
└─────────────────────────────────────────────────────────────────────────────┘
```

## 🌐 Network Configuration

| Resource | CIDR/Value |
|----------|------------|
| **VPC** | 10.142.16.0/20 |
| **Private Subnet AZ1** | 10.142.16.0/24 (net-dev-private-az1) |
| **Private Subnet AZ2** | 10.142.17.0/24 (net-dev-private-az2) |
| **Public Subnet AZ1** | 10.142.18.0/24 (net-dev-public-az1) |
| **Public Subnet AZ2** | 10.142.19.0/24 (net-dev-public-az2) |
| **Data Subnet AZ1** | 10.142.20.0/24 (net-dev-data-az1) |
| **Data Subnet AZ2** | 10.142.21.0/24 (net-dev-data-az2) |

## ⚠️ Important Constraints

- ❌ **No VPC Peering** required
- ❌ **No RDS Database** 
- ❌ **No S3 LanceDB** - Property data comes from MCP server
- ✅ **Single NAT Gateway** only
- ✅ **Single Private Route Table** for both AZs
- ✅ **ARM64 Architecture** required for AgentCore
- ✅ **Use BUILD_ID** for image tags (NOT "latest")
- ✅ **Bedrock Model**: us.anthropic.claude-haiku-4-5-20251001-v1:0

---

## 📦 Deployment Phases

### ═══════════════════════════════════════════════════════════════
### PHASE 1: VPC & Networking Infrastructure
### ═══════════════════════════════════════════════════════════════

**Status:** ⏳ PENDING APPROVAL

**Stack Name:** `lake-poc-vpc`

**What will be created:**
- VPC (10.142.16.0/20)
- 6 Subnets (2 public, 2 private, 2 data)
- Internet Gateway
- 1 NAT Gateway (single, cost-optimized)
- 1 Private Route Table (shared by both AZs)
- Public Route Table
- VPC Endpoints (S3, ECR, Bedrock, CloudWatch)

**Pre-requisites:**
- [ ] Update vpc-stack.yaml with correct CIDR (10.142.16.0/20)
- [ ] Verify single NAT Gateway configuration
- [ ] Verify single private route table

**Command:**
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
```

**Validation:**
- [ ] VPC created with correct CIDR
- [ ] All 6 subnets created
- [ ] NAT Gateway active
- [ ] Route tables configured correctly

---

### ═══════════════════════════════════════════════════════════════
### PHASE 2: Application Infrastructure (App Stack)
### ═══════════════════════════════════════════════════════════════

**Status:** ⏳ PENDING PHASE 1

**Stack Name:** `lake-poc-app`

**What will be created:**
- ECR Repositories (frontend, backend)
- Application Load Balancer (internet-facing)
- Target Groups
- Security Groups (ALB, ECS, AgentCore)
- IAM Roles (ECS Task, ECS Execution, AgentCore)
- ECS Cluster
- CloudWatch Log Groups
- S3 Bucket for conversations (if needed)

**Pre-requisites:**
- [ ] Phase 1 completed
- [ ] Verify no LanceDB/S3 data bucket references (data comes from MCP server)
- [ ] Verify ALB is internet-facing

**Command:**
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
```

**Validation:**
- [ ] ECR repositories created
- [ ] ALB created and internet-facing
- [ ] Security groups configured
- [ ] IAM roles created with correct permissions

---

### ═══════════════════════════════════════════════════════════════
### PHASE 3: Frontend Deployment (ECS Streamlit)
### ═══════════════════════════════════════════════════════════════

**Status:** ⏳ PENDING PHASE 2

**Component:** ECS Fargate Service

**Location:** `ui-frontend/`

**What will be deployed:**
- Docker image built and pushed to ECR
- ECS Task Definition
- ECS Service running Streamlit app
- CloudWatch Logs: `/ecs/lake-poc-frontend`

**Pre-requisites:**
- [ ] Phase 2 completed
- [ ] Verify Dockerfile is correct
- [ ] Update app.py to use AgentCore SDK
- [ ] Update ecs-task-definition.json with correct values
- [ ] Verify buildspec.yml uses BUILD_ID (not "latest")

**Manual Build & Deploy Commands:**
```bash
# Get ECR login
aws ecr get-login-password --region us-east-1 | docker login --username AWS --password-stdin <ACCOUNT_ID>.dkr.ecr.us-east-1.amazonaws.com

# Build for ARM64
cd ui-frontend
docker buildx build --platform linux/arm64 -t lake-frontend:${BUILD_ID:-latest} .

# Tag and push
docker tag lake-frontend:${BUILD_ID:-latest} <ACCOUNT_ID>.dkr.ecr.us-east-1.amazonaws.com/lake-frontend:${BUILD_ID}
docker push <ACCOUNT_ID>.dkr.ecr.us-east-1.amazonaws.com/lake-frontend:${BUILD_ID}

# Register task definition
aws ecs register-task-definition --cli-input-json file://ecs-task-definition.json --region us-east-1

# Create/Update ECS service
aws ecs create-service \
  --cluster lake-poc-cluster \
  --service-name lake-poc-frontend \
  --task-definition lake-poc-frontend \
  --desired-count 1 \
  --launch-type FARGATE \
  --network-configuration "awsvpcConfiguration={subnets=[<PRIVATE_SUBNET_1>,<PRIVATE_SUBNET_2>],securityGroups=[<ECS_SG>],assignPublicIp=DISABLED}" \
  --load-balancers "targetGroupArn=<FRONTEND_TG_ARN>,containerName=frontend,containerPort=8501" \
  --region us-east-1
```

**Validation:**
- [ ] Docker image pushed to ECR with BUILD_ID tag
- [ ] ECS task running successfully
- [ ] ALB health checks passing
- [ ] Streamlit UI accessible via ALB DNS

---

### ═══════════════════════════════════════════════════════════════
### PHASE 4: Backend Deployment (AgentCore Runtime)
### ═══════════════════════════════════════════════════════════════

**Status:** ⏳ PENDING PHASE 3

**Component:** Amazon Bedrock AgentCore Runtime

**Location:** `agentcore-be/`

**What will be deployed:**
- Docker image built and pushed to ECR (ARM64)
- AgentCore Runtime created via AWS CLI/Console
- CloudWatch Logs: `/aws/agentcore/lake-poc-backend`

**Pre-requisites:**
- [ ] Phase 3 completed
- [ ] Verify Dockerfile builds for ARM64
- [ ] Update agentcore_agent.py with correct model ID
- [ ] Remove hardcoded AWS credentials (use IAM role)
- [ ] Verify buildspec.yml uses BUILD_ID

**Manual Build & Deploy Commands:**
```bash
# Build for ARM64
cd agentcore-be
docker buildx build --platform linux/arm64 -t lake-backend:${BUILD_ID:-latest} .

# Tag and push
docker tag lake-backend:${BUILD_ID:-latest} <ACCOUNT_ID>.dkr.ecr.us-east-1.amazonaws.com/lake-backend:${BUILD_ID}
docker push <ACCOUNT_ID>.dkr.ecr.us-east-1.amazonaws.com/lake-backend:${BUILD_ID}

# Create AgentCore Runtime (via AWS CLI)
aws bedrock-agent create-agent-runtime \
  --agent-runtime-name lake-poc-backend \
  --role-arn <AGENTCORE_ROLE_ARN> \
  --network-configuration subnetIds=<PRIVATE_SUBNET_1>,<PRIVATE_SUBNET_2>,securityGroupIds=<AGENTCORE_SG> \
  --runtime-type CONTAINER \
  --container-configuration imageUri=<ACCOUNT_ID>.dkr.ecr.us-east-1.amazonaws.com/lake-backend:${BUILD_ID} \
  --region us-east-1
```

**Validation:**
- [ ] Docker image pushed to ECR with BUILD_ID tag
- [ ] AgentCore Runtime created and active
- [ ] CloudWatch logs showing activity
- [ ] Agent responding to invocations

---

### ═══════════════════════════════════════════════════════════════
### PHASE 5: CI/CD Pipeline Setup
### ═══════════════════════════════════════════════════════════════

**Status:** ⏳ PENDING PHASE 4

**Stack Name:** `lake-poc-cicd`

**What will be created:**
- CodeCommit Repository: `lake-ai-poc-aws`
- CodeBuild Project: Frontend (builds ui-frontend, deploys to ECS)
- CodeBuild Project: Backend (builds agentcore-be, deploys to AgentCore)
- IAM Roles for CodeBuild
- S3 Bucket for build artifacts

**Pre-requisites:**
- [ ] Phase 4 completed
- [ ] Verify buildspec.yml files use CODEBUILD_BUILD_ID
- [ ] Update cicd-stack.yaml for AgentCore deployment

**Command:**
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

**Post-deployment:**
```bash
# Push code to CodeCommit
git remote add codecommit https://git-codecommit.us-east-1.amazonaws.com/v1/repos/lake-ai-poc-aws
git push codecommit master
```

**Validation:**
- [ ] CodeCommit repository created
- [ ] CodeBuild projects created
- [ ] Code pushed to CodeCommit
- [ ] Frontend build succeeds
- [ ] Backend build succeeds

---

### ═══════════════════════════════════════════════════════════════
### PHASE 6: End-to-End Testing
### ═══════════════════════════════════════════════════════════════

**Status:** ⏳ PENDING PHASE 5

**Test Scenarios:**

1. **ALB Accessibility Test**
   ```bash
   curl http://<ALB_DNS>/
   ```
   Expected: Streamlit UI loads

2. **Chat Endpoint Test**
   ```bash
   curl -X POST http://<ALB_DNS>/chat \
     -H "Content-Type: application/json" \
     -d '{"message": "Hello, what can you help me with?"}'
   ```
   Expected: Response from AgentCore

3. **Health Check Test**
   ```bash
   curl http://<ALB_DNS>/health
   ```
   Expected: `{"status": "healthy"}`

4. **CloudWatch Logs Verification**
   - [ ] Check `/ecs/lake-poc-frontend` for frontend logs
   - [ ] Check `/aws/agentcore/lake-poc-backend` for backend logs

5. **Full Flow Test**
   - [ ] Access Streamlit UI via ALB
   - [ ] Submit a question through the chat interface
   - [ ] Verify response is received from AgentCore
   - [ ] Verify logs appear in CloudWatch

---

## 📝 Files Requiring Updates

### Before Phase 1:
| File | Change Required |
|------|-----------------|
| `infrastructure/vpc-stack.yaml` | Update VPC CIDR to 10.142.16.0/20, single NAT GW, single private RTB |

### Before Phase 2:
| File | Change Required |
|------|-----------------|
| `infrastructure/app-stack.yaml` | Verify no LanceDB/S3 data bucket refs (data from MCP) |

### Before Phase 3:
| File | Change Required |
|------|-----------------|
| `ui-frontend/ecs-task-definition.json` | Update image URI, log group, environment vars |
| `ui-frontend/buildspec.yml` | Ensure BUILD_ID used (not "latest") |
| `ui-frontend/src/app.py` | Update AgentCore endpoint configuration |

### Before Phase 4:
| File | Change Required |
|------|-----------------|
| `agentcore-be/src/agentcore_agent.py` | Remove hardcoded credentials, verify model ID |
| `agentcore-be/buildspec.yml` | Ensure BUILD_ID used (not "latest") |
| `agentcore-be/Dockerfile` | Verify ARM64 build configuration |

### Before Phase 5:
| File | Change Required |
|------|-----------------|
| `cicd/cicd-stack.yaml` | Update for AgentCore deployment instead of Lambda |

---

## 🔐 Security Considerations

1. **ALB Security Group**: Currently open to 0.0.0.0/0 (per instructions)
2. **ECS Security Group**: Only accepts traffic from ALB on port 8501
3. **AgentCore Security Group**: Only accepts traffic from ECS on port 8080
4. **IAM Roles**: Principle of least privilege applied
5. **No hardcoded credentials**: Use IAM roles for AWS service access

---

## 📊 Resource Summary

| Resource Type | Name | Purpose |
|--------------|------|---------|
| VPC | vpc-poc-lake | Network isolation |
| ALB | lake-poc-alb | Internet-facing load balancer |
| ECS Cluster | lake-poc-cluster | Container orchestration |
| ECR (Frontend) | lake-frontend | Frontend Docker images |
| ECR (Backend) | lake-backend | Backend Docker images |
| ECS Service | lake-poc-frontend | Streamlit application |
| AgentCore Runtime | lake-poc-backend | AI agent backend |
| CodeCommit | lake-ai-poc-aws | Source code repository |
| CodeBuild | lake-frontend-build | Frontend CI/CD |
| CodeBuild | lake-backend-build | Backend CI/CD |

---

## ✅ Approval Checkpoints

| Phase | Description | Approval Status |
|-------|-------------|-----------------|
| 1 | VPC & Networking | ⏳ PENDING |
| 2 | Application Infrastructure | ⏳ PENDING |
| 3 | Frontend Deployment | ⏳ PENDING |
| 4 | Backend Deployment (AgentCore) | ⏳ PENDING |
| 5 | CI/CD Pipeline | ⏳ PENDING |
| 6 | End-to-End Testing | ⏳ PENDING |

---

## 🚀 Quick Start Commands

Once all phases are approved, here's the complete deployment sequence:

```bash
# Set variables
export AWS_REGION=us-east-1
export PROJECT_NAME=lake
export ENVIRONMENT=poc

# Phase 1: VPC
aws cloudformation deploy --template-file infrastructure/vpc-stack.yaml --stack-name lake-poc-vpc --parameter-overrides ProjectName=lake Environment=poc VpcCidr=10.142.16.0/20 --capabilities CAPABILITY_NAMED_IAM --region us-east-1

# Wait for Phase 1 completion, then Phase 2: App
aws cloudformation deploy --template-file infrastructure/app-stack.yaml --stack-name lake-poc-app --parameter-overrides ProjectName=lake Environment=poc VPCStackName=lake-poc-vpc --capabilities CAPABILITY_NAMED_IAM --region us-east-1

# Phase 3 & 4: Build and deploy (or use CI/CD)

# Phase 5: CI/CD
aws cloudformation deploy --template-file cicd/cicd-stack.yaml --stack-name lake-poc-cicd --parameter-overrides ProjectName=lake Environment=poc AppStackName=lake-poc-app VPCStackName=lake-poc-vpc --capabilities CAPABILITY_NAMED_IAM --region us-east-1
```

---

**Created:** February 9, 2026
**Author:** Lake AI Team
**Version:** 1.0
