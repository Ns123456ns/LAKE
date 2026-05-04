# Lake AI Concierge - Quick Reference

## Key Resources

| Resource | Value |
|----------|-------|
| **Region** | us-east-1 |
| **VPC CIDR** | 10.142.16.0/20 |
| **ECS Cluster** | lake-poc-cluster |
| **ECS Service** | lake-poc-frontend-service |
| **Model** | us.anthropic.claude-haiku-4-5-20251001-v1:0 |
| **MCP Server** | https://mcp.lake.com/mcp |

## Quick Commands

### Check Frontend Status
```bash
aws ecs describe-services \
  --cluster lake-poc-cluster \
  --services lake-poc-frontend-service \
  --region us-east-1 \
  --query 'services[0].{Status:status,Running:runningCount,Desired:desiredCount}'
```

### View Logs
```bash
# Frontend
aws logs tail /ecs/lake-poc-frontend --since 10m --region us-east-1 --follow

# Backend
aws logs tail /aws/agentcore/lake-poc-backend --since 10m --region us-east-1 --follow
```

### Test ALB
```bash
curl http://<ALB_DNS>/health
```

### Restart Frontend
```bash
aws ecs update-service \
  --cluster lake-poc-cluster \
  --service lake-poc-frontend-service \
  --force-new-deployment \
  --region us-east-1
```

## Docker Build & Deploy

### Frontend
```bash
cd ui-frontend
BUILD_ID=$(git rev-parse --short HEAD)-$(date +%Y%m%d%H%M%S)
docker buildx build --platform linux/arm64 -t <ECR_URI>:${BUILD_ID} .
docker push <ECR_URI>:${BUILD_ID}
aws ecs update-service --cluster lake-poc-cluster \
  --service lake-poc-frontend-service --force-new-deployment --region us-east-1
```

### Backend (ARM64 required)
```bash
cd agentcore-be
BUILD_ID=$(git rev-parse --short HEAD)-$(date +%Y%m%d%H%M%S)
docker buildx build --platform linux/arm64 -t <ECR_URI>:${BUILD_ID} .
docker push <ECR_URI>:${BUILD_ID}
# AgentCore auto-pulls on next invocation
```

## Log Groups
- Frontend: `/ecs/lake-poc-frontend`
- Backend: `/aws/agentcore/lake-poc-backend`

## Important Notes
1. **ARM64 Required:** Backend MUST be built with `--platform linux/arm64`
2. **boto3 Service Name:** Use `bedrock-agentcore` (not `bedrock-agentcore-runtime`)
3. **Image Tags:** Always use `{commit_hash}-{timestamp}` (never `latest`)
4. **MCP Data:** All property data comes from the external MCP server, not S3/RDS

## Documentation
- [README.md](./README.md) - Project overview
- [DEPLOYMENT.md](./DEPLOYMENT.md) - Full deployment guide
- [AGENTCORE_README.md](./AGENTCORE_README.md) - AgentCore implementation
- [AGENTCORE_API_REFERENCE.md](./AGENTCORE_API_REFERENCE.md) - API reference
- [AWS-NAMING-CONVENTION.md](./AWS-NAMING-CONVENTION.md) - Naming standards
