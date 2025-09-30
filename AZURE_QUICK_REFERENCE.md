# Azure Prefect Deployment - Quick Reference

## 🚀 Quick Start Commands

```bash
# 1. Install dependencies
pip install prefect prefect-docker prefect-azure

# 2. Set up Azure blocks
python setup_azure_blocks.py

# 3. Create work pools
prefect work-pool create azure-aci-pool --type azure-container-instance

# 4. Deploy all deployments
export AZURE_REGISTRY_URL=myregistry.azurecr.io
export AZURE_ACR_USERNAME=myregistry
export AZURE_ACR_PASSWORD=<your-password>
prefect deploy --all

# 5. Start a worker
prefect worker start --pool azure-aci-pool
```

## 📋 Key Environment Variables

| Variable | Example | Purpose |
|----------|---------|---------|
| `AZURE_REGISTRY_URL` | `myregistry.azurecr.io` | ACR registry URL |
| `AZURE_ACR_USERNAME` | `myregistry` | ACR username |
| `AZURE_ACR_PASSWORD` | `xxx` | ACR password |
| `IMAGE_TAG` | `v1.0.0` or `latest` | Docker image tag |
| `ENVIRONMENT` | `production` or `staging` | Deployment environment |
| `AZURE_STORAGE_CONNECTION_STRING` | `DefaultEndpoints...` | Blob storage connection |

## 🎯 Deployment Commands

### Deploy All Deployments
```bash
prefect deploy --all
```

### Deploy Specific Deployment
```bash
prefect deploy --name production-deployment
```

### Deploy with Overrides
```bash
# Override schedule
prefect deploy --name production-deployment --cron "0 10 * * *"

# Override pool
prefect deploy --name production-deployment --pool different-pool

# Override tag
prefect deploy --name production-deployment --tag v2.0.0
```

### Use Custom YAML File
```bash
prefect deploy --prefect-file path/to/custom.yaml
```

## 🏗️ Azure Infrastructure Setup

### Create Azure Container Registry
```bash
az acr create --resource-group prefect-rg \
  --name myprefectregistry --sku Basic

# Enable admin user
az acr update --name myprefectregistry --admin-enabled true

# Get credentials
az acr credential show --name myprefectregistry
```

### Create Azure Container Instance Work Pool
```bash
prefect work-pool create azure-aci-pool \
  --type azure-container-instance

# Configure the pool
prefect work-pool set-concurrency-limit azure-aci-pool 5
```

### Create Azure Kubernetes Work Pool
```bash
prefect work-pool create azure-aks-pool \
  --type kubernetes
```

## 🔍 Monitoring Commands

### List Deployments
```bash
prefect deployment ls
prefect deployment ls --pool azure-aci-pool
```

### Inspect Deployment
```bash
prefect deployment inspect production-deployment
```

### View Flow Runs
```bash
# All runs
prefect flow-run ls

# For specific deployment
prefect flow-run ls --deployment production-deployment

# Recent runs
prefect flow-run ls --limit 10
```

### Monitor Work Pool
```bash
prefect work-pool inspect azure-aci-pool
prefect work-pool preview azure-aci-pool
```

## 🎮 Triggering Runs

### Manual Trigger
```bash
# Trigger a deployment run
prefect deployment run production-deployment

# With parameters
prefect deployment run production-deployment \
  --param environment=testing
```

### Schedule Management
```bash
# Pause schedule
prefect deployment pause production-deployment

# Resume schedule
prefect deployment resume production-deployment
```

## 🔧 Work Pool Management

### Create Work Pool
```bash
prefect work-pool create <name> --type <type>
```

**Common types:**
- `azure-container-instance` - Azure Container Instances
- `kubernetes` - Kubernetes (AKS)
- `docker` - Docker
- `process` - Local processes

### Inspect Work Pool
```bash
prefect work-pool inspect azure-aci-pool
```

### Update Work Pool
```bash
prefect work-pool update azure-aci-pool \
  --concurrency-limit 10
```

### Delete Work Pool
```bash
prefect work-pool delete azure-aci-pool
```

## 🏃 Worker Commands

### Start Worker
```bash
# Basic start
prefect worker start --pool azure-aci-pool

# With custom name
prefect worker start --pool azure-aci-pool \
  --name my-worker-1

# Limit concurrent runs
prefect worker start --pool azure-aci-pool \
  --limit 5
```

### Run Worker in Background (Linux/Mac)
```bash
nohup prefect worker start --pool azure-aci-pool > worker.log 2>&1 &
```

### Daemonize Worker (systemd)
Create `/etc/systemd/system/prefect-worker.service`:
```ini
[Unit]
Description=Prefect Worker
After=network.target

[Service]
Type=simple
User=prefect
WorkingDirectory=/home/prefect
Environment="PREFECT_API_URL=https://api.prefect.cloud/..."
Environment="PREFECT_API_KEY=your-key"
ExecStart=/usr/local/bin/prefect worker start --pool azure-aci-pool
Restart=always

[Install]
WantedBy=multi-user.target
```

## 🔐 Azure Authentication

### Service Principal (Recommended for Production)
```bash
# Create service principal
az ad sp create-for-rbac --name prefect-sp \
  --role contributor \
  --scopes /subscriptions/{subscription-id}

# Use in environment
export AZURE_CLIENT_ID=<appId>
export AZURE_CLIENT_SECRET=<password>
export AZURE_TENANT_ID=<tenant>
```

### ACR Login (for local testing)
```bash
az acr login --name myprefectregistry

# Or with docker
docker login myprefectregistry.azurecr.io \
  -u $AZURE_ACR_USERNAME \
  -p $AZURE_ACR_PASSWORD
```

## 📊 Prefect YAML Structure

```yaml
# Metadata
name: project-name
version: "1.0.0"

# Build images
build:
  - prefect_docker.deployments.steps.build_docker_image:
      image_name: "{{ $AZURE_REGISTRY_URL }}/image"
      tag: "{{ $IMAGE_TAG }}"

# Push to registry
push:
  - prefect_docker.deployments.steps.push_docker_image:
      image_name: "{{ build-image.image_name }}"
      tag: "{{ build-image.tag }}"

# Pull code in execution environment
pull:
  - prefect.deployments.steps.git_clone:
      repository: https://github.com/user/repo.git

# Deployment definitions
deployments:
  - name: my-deployment
    entrypoint: flow.py:my_flow
    work_pool:
      name: azure-aci-pool
    schedule:
      cron: "0 8 * * *"
```

## 🎨 YAML Templating

| Template | Description | Example |
|----------|-------------|---------|
| `{{ $VAR }}` | Environment variable | `{{ $AZURE_REGISTRY_URL }}` |
| `{{ step-id.output }}` | Step output | `{{ build-image.tag }}` |
| `{{ prefect.blocks.type.name }}` | Block reference | `{{ prefect.blocks.secret.api-key }}` |

## 🐛 Troubleshooting

### Debug Build
```bash
PREFECT_LOGGING_LEVEL=DEBUG prefect deploy --name production-deployment
```

### Check Deployment YAML
```bash
prefect deployment inspect production-deployment --yaml
```

### View Worker Logs
```bash
prefect worker start --pool azure-aci-pool --log-level DEBUG
```

### Common Issues

**Image Pull Errors:**
```bash
# Verify image exists
az acr repository show-tags --name myprefectregistry --repository quickstart

# Test ACR access
docker pull myprefectregistry.azurecr.io/quickstart:latest
```

**Work Pool Not Found:**
```bash
prefect work-pool ls  # List all pools
prefect work-pool create <name> --type <type>  # Create missing pool
```

**Authentication Errors:**
```bash
# Verify Prefect connection
prefect cloud login

# Check API key
echo $PREFECT_API_KEY
```

## 📚 Additional Resources

- [Prefect Docs](https://docs.prefect.io/)
- [Prefect Azure Integration](https://prefecthq.github.io/prefect-azure/)
- [Azure Container Registry](https://docs.microsoft.com/en-us/azure/container-registry/)
- [Azure Container Instances](https://docs.microsoft.com/en-us/azure/container-instances/)
