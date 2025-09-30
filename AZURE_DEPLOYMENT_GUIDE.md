# Azure Deployment Guide for Prefect

This guide explains how to use the Azure-targeted `prefect.yaml` configuration file.

## Overview

The elaborated `prefect.yaml` file demonstrates a comprehensive Azure deployment setup with:

- **Build**: Docker images for Azure Container Registry (ACR)
- **Push**: Images to ACR and code to Azure Blob Storage
- **Pull**: Code from Azure DevOps/GitHub or Azure Blob Storage
- **Multiple Deployments**: Production, staging, on-demand, and business-hours schedules

## Architecture Components

### 1. Build Section (Lines 9-20)
Builds Docker images and pushes to **Azure Container Registry (ACR)**:

```yaml
build:
  - prefect_docker.deployments.steps.build_docker_image:
      image_name: "{{ $AZURE_REGISTRY_URL }}/quickstart"
      tag: "{{ $IMAGE_TAG or 'latest' }}"
      platform: "linux/amd64"  # For Azure Container Instances
```

**Required Environment Variables:**
- `AZURE_REGISTRY_URL`: Your ACR URL (e.g., `myregistry.azurecr.io`)
- `IMAGE_TAG`: Docker image tag (defaults to `latest`)

### 2. Push Section (Lines 25-41)
Pushes artifacts to Azure:

1. **Docker Image to ACR** - Authenticates and pushes
2. **Code to Azure Blob Storage** (Optional) - For serverless deployments

**Required Environment Variables:**
- `AZURE_ACR_USERNAME`: ACR service principal username
- `AZURE_ACR_PASSWORD`: ACR service principal password

### 3. Pull Section (Lines 46-58)
Pulls code in Azure execution environments with two options:

**Option 1: Git Clone** (Default)
- Clones from Azure DevOps or GitHub
- Supports private repos with `AZURE_DEVOPS_PAT`

**Option 2: Azure Blob Storage** (Commented out)
- Pulls code directly from Azure Blob Storage
- Better for serverless scenarios

### 4. Shared Configuration (Lines 63-110)
Uses YAML anchors for reusability:

**Schedules:**
- `daily_morning`: 8 AM daily
- `every_hour`: Hourly runs
- `business_hours`: 9 AM - 5 PM, weekdays only

**Work Pools:**
- `azure_container_instance`: Azure Container Instances (ACI)
- `azure_kubernetes`: Azure Kubernetes Service (AKS)

**Concurrency Limits:**
- `standard`: 5 concurrent runs, enqueue on limit
- `high_priority`: 10 concurrent runs, cancel new on limit

### 5. Deployments (Lines 115-168)
Four pre-configured deployments:

| Deployment | Schedule | Work Pool | Use Case |
|------------|----------|-----------|----------|
| production-deployment | Daily 8 AM | ACI | Production daily batch |
| staging-deployment | Hourly | AKS | Testing/validation |
| on-demand-deployment | Manual | ACI | Ad-hoc processing |
| business-hours-deployment | Business hours | ACI | Weekday processing |

## Setup Instructions

### Prerequisites

1. **Install Required Packages:**
```bash
pip install prefect prefect-docker prefect-azure
```

2. **Azure Resources:**
   - Azure Container Registry (ACR)
   - Azure Container Instances or AKS cluster
   - Azure Blob Storage (optional)
   - Azure DevOps or GitHub repository

### Step 1: Create Azure Container Registry

```bash
# Create resource group
az group create --name prefect-rg --location eastus

# Create ACR
az acr create --resource-group prefect-rg \
  --name myprefectregistry --sku Basic

# Get ACR credentials
az acr credential show --name myprefectregistry
```

### Step 2: Create Prefect Blocks (for Azure Blob Storage)

```python
from prefect_azure import AzureBlobStorageCredentials

# Create credentials block
azure_creds = AzureBlobStorageCredentials(
    connection_string="DefaultEndpointsProtocol=https;AccountName=...;AccountKey=..."
)
azure_creds.save("azure-creds", overwrite=True)
```

### Step 3: Create Work Pools

```bash
# For Azure Container Instances
prefect work-pool create azure-aci-pool \
  --type azure-container-instance

# For Azure Kubernetes Service
prefect work-pool create azure-aks-pool \
  --type kubernetes
```

### Step 4: Set Environment Variables

Create a `.env` file:

```bash
# Azure Container Registry
export AZURE_REGISTRY_URL=myprefectregistry.azurecr.io
export AZURE_ACR_USERNAME=myprefectregistry
export AZURE_ACR_PASSWORD=<password-from-step-1>

# Image configuration
export IMAGE_TAG=v1.0.0
export ENVIRONMENT=production

# Azure Storage
export AZURE_STORAGE_CONNECTION_STRING="DefaultEndpointsProtocol=https;..."

# Git (if using private repos)
export GIT_BRANCH=main
export AZURE_DEVOPS_PAT=<your-personal-access-token>
```

### Step 5: Deploy

```bash
# Load environment variables
source .env

# Deploy all deployments
prefect deploy --all

# Or deploy specific deployment
prefect deploy --name production-deployment
```

## Advanced Features

### Templating Variables

The configuration uses Prefect's templating system:

- `{{ $VARIABLE }}`: Environment variable
- `{{ build-image.image }}`: Output from build step
- `{{ prefect.blocks.type.name }}`: Prefect block reference

### Overriding at Deploy Time

```bash
# Override schedule
prefect deploy --name production-deployment \
  --cron "0 10 * * *"

# Override work pool
prefect deploy --name production-deployment \
  --pool different-pool

# Override parameters
prefect deploy --name production-deployment \
  --param environment=testing
```

### Multiple Deployment Files

You can have deployment-specific YAML files:

```bash
# Use custom file
prefect deploy --prefect-file prefect.azure-prod.yaml

# Different file in subdirectory
prefect deploy --prefect-file azure/prefect.yaml
```

## Azure-Specific Considerations

### 1. Azure Container Instances (ACI)
- **Best for**: Serverless, event-driven workloads
- **Pros**: No cluster management, pay-per-second billing
- **Cons**: Slower cold starts than AKS

### 2. Azure Kubernetes Service (AKS)
- **Best for**: High-volume, always-on workloads
- **Pros**: Fast execution, advanced orchestration
- **Cons**: Higher cost, requires cluster management

### 3. Azure Blob Storage vs Git
- **Blob Storage**: Better for generated/built artifacts
- **Git**: Better for version-controlled source code

### 4. Cost Optimization
```yaml
# Use smaller resources for staging
work_pool:
  job_variables:
    cpu: 0.5
    memory: 1.0
```

## Monitoring & Troubleshooting

### View Deployment Status
```bash
prefect deployment ls
prefect deployment inspect production-deployment
```

### Monitor Flow Runs
```bash
prefect flow-run ls --deployment production-deployment
```

### Check Work Pool
```bash
prefect work-pool inspect azure-aci-pool
```

### Common Issues

1. **ACR Authentication Failed**
   - Verify `AZURE_ACR_USERNAME` and `AZURE_ACR_PASSWORD`
   - Check ACR admin user is enabled

2. **Work Pool Not Found**
   - Create work pool: `prefect work-pool create <name> --type <type>`

3. **Image Pull Errors**
   - Ensure ACR allows image pulls from ACI/AKS
   - Check image exists: `az acr repository show-tags --name myprefectregistry --repository quickstart`

## References

- [Prefect YAML Documentation](https://docs.prefect.io/v3/how-to-guides/deployments/prefect-yaml)
- [Prefect Azure Integration](https://prefecthq.github.io/prefect-azure/)
- [Azure Container Registry](https://docs.microsoft.com/en-us/azure/container-registry/)
- [Azure Container Instances](https://docs.microsoft.com/en-us/azure/container-instances/)

## Next Steps

1. Customize work pool configurations for your Azure environment
2. Add triggers for event-driven deployments
3. Implement CI/CD with Azure DevOps Pipelines
4. Set up monitoring with Azure Application Insights
5. Configure secrets using Azure Key Vault with Prefect blocks
