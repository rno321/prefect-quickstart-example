# Work Pools Explained

## What is a Work Pool?

A **Work Pool** is Prefect's infrastructure abstraction that defines **WHERE and HOW** your flows execute. Think of it as a "compute pool" that workers pull from.

```
┌─────────────────┐
│  Prefect Cloud  │
│   or Server     │
└────────┬────────┘
         │
         │ Deployment created with work_pool config
         ↓
┌─────────────────┐
│   Work Pool     │ ← Configuration lives here
│  (azure-aci)    │    (CPU, memory, image, etc.)
└────────┬────────┘
         │
         │ Worker polls for flow runs
         ↓
┌─────────────────┐
│     Worker      │ ← Executes flow runs
│  (on Azure ACI) │    using work pool config
└─────────────────┘
```

---

## Work Pool Structure in Your Config

Your `prefect.yaml` defines work pools as **reusable YAML anchors**:

```yaml
definitions:
  work_pools:
    azure_container_instance: &aci_pool # ← Anchor name
      name: azure-aci-pool # ← Work pool name in Prefect
      work_queue_name: default # ← Queue within the pool
      job_variables: # ← Infrastructure config
        image: "{{ build-image.image }}" # ← Docker image to run
        cpu: 1.0 # ← CPU allocation
        memory: 2.0 # ← Memory in GB
        env: # ← Environment variables
          AZURE_STORAGE_CONNECTION_STRING: "..."
          EXECUTION_ENVIRONMENT: "production"
```

Then deployments reference the anchor:

```yaml
deployments:
  - name: production-deployment
    work_pool: *aci_pool    # ← Uses the anchor
```

---

## Breaking Down the Work Pool Configuration

### 1. Work Pool Name

```yaml
name: azure-aci-pool
```

**What it is:** The name of the work pool that must exist in Prefect.

**How to create it:**

```bash
prefect work-pool create azure-aci-pool \
  --type azure-container-instance
```

**Work pool types:**

- `azure-container-instance` - Azure Container Instances
- `kubernetes` - Kubernetes clusters (AKS)
- `docker` - Docker containers
- `process` - Local processes
- `ecs` - AWS ECS
- `cloud-run` - Google Cloud Run

---

### 2. Work Queue Name

```yaml
work_queue_name: default
```

**What it is:** A sub-division within a work pool for organizing work.

**Why use it:**

- **Priority routing** - Different queues can have different priorities
- **Resource segregation** - Separate queues for different types of work
- **Worker specialization** - Some workers can serve specific queues

**Example:**

```yaml
work_queue_name: high-priority # Workers can target specific queues
```

Workers can target specific queues:

```bash
prefect worker start --pool azure-aci-pool --work-queue high-priority
```

---

### 3. Job Variables

```yaml
job_variables:
  image: "{{ build-image.image }}"
  cpu: 1.0
  memory: 2.0
  env:
    KEY: value
```

**What it is:** Infrastructure-specific configuration that overrides the work pool's base job template.

According to [Prefect docs](https://docs.prefect.io/v3/how-to-guides/deployments/prefect-yaml#work-pool-fields):

> "Values used to override the default values in the specified work pool's base job template. Maps directly to a created deployment's infra_overrides attribute."

**Think of it as:** The specific "job spec" for running your container.

---

## Your Two Work Pool Configurations

### Configuration 1: Azure Container Instances (ACI)

```yaml
azure_container_instance: &aci_pool
  name: azure-aci-pool
  work_queue_name: default
  job_variables:
    image: "{{ build-image.image }}" # Docker image from build step
    cpu: 1.0 # 1 CPU core
    memory: 2.0 # 2 GB RAM
    env:
      AZURE_STORAGE_CONNECTION_STRING: "..." # Connection string
      EXECUTION_ENVIRONMENT: "production" # Custom env var
```

**What this does:**

1. Uses the work pool named `azure-aci-pool`
2. Sends jobs to the `default` queue
3. Runs containers with:
   - The Docker image you built (`{{ build-image.image }}`)
   - 1 CPU core
   - 2 GB of memory
   - Environment variables for Azure storage access

**Azure Container Instances characteristics:**

- ✅ Serverless (no cluster management)
- ✅ Pay-per-second billing
- ✅ Fast startup (compared to provisioning VMs)
- ✅ Good for: event-driven workloads, batch jobs
- ❌ Slower than Kubernetes for high-frequency runs
- ❌ Less control over infrastructure

---

### Configuration 2: Azure Kubernetes Service (AKS)

```yaml
azure_kubernetes: &aks_pool
  name: azure-aks-pool
  work_queue_name: default
  job_variables:
    image: "{{ build-image.image }}"
    namespace: prefect # Kubernetes namespace
    resources:
      requests: # Minimum guaranteed resources
        memory: "512Mi"
        cpu: "500m" # 0.5 CPU cores
      limits: # Maximum allowed resources
        memory: "2Gi"
        cpu: "2000m" # 2 CPU cores
```

**What this does:**

1. Uses the work pool named `azure-aks-pool`
2. Deploys to the `prefect` Kubernetes namespace
3. Kubernetes resource configuration:
   - **Requests** (guaranteed minimum):
     - 512 MB memory
     - 0.5 CPU cores (500 millicores)
   - **Limits** (maximum allowed):
     - 2 GB memory
     - 2 CPU cores

**Kubernetes characteristics:**

- ✅ High performance and scalability
- ✅ Advanced orchestration features
- ✅ Better resource utilization
- ✅ Good for: high-volume, always-on workloads
- ❌ Requires cluster management
- ❌ Higher complexity
- ❌ Always-on costs (cluster must run)

---

## How Work Pools Are Used in Deployments

### Example 1: Production uses ACI

```yaml
- name: production-deployment
  entrypoint: 01_getting_started.py:customer_flow
  work_pool: *aci_pool    # ← References Azure Container Instances config
  schedule:
    cron: "0 8 * * *"     # Daily at 8 AM
```

**What happens:**

1. At 8 AM daily, Prefect creates a flow run
2. Flow run is queued in `azure-aci-pool` work pool
3. Worker pulls the flow run
4. Worker starts Azure Container Instance with:
   - Image: The one you built
   - CPU: 1.0
   - Memory: 2.0 GB
   - Environment variables configured
5. Container runs the flow
6. Container shuts down when complete

---

### Example 2: Staging uses AKS

```yaml
- name: staging-deployment
  entrypoint: 01_getting_started.py:customer_flow
  work_pool: *aks_pool    # ← References Kubernetes config
  schedule:
    interval: 3600        # Hourly
```

**What happens:**

1. Every hour, Prefect creates a flow run
2. Flow run is queued in `azure-aks-pool` work pool
3. Worker (running in AKS) pulls the flow run
4. Worker creates Kubernetes Job with:
   - Image: The one you built
   - Namespace: `prefect`
   - Resource requests: 512Mi memory, 0.5 CPU
   - Resource limits: 2Gi memory, 2 CPU
5. Kubernetes schedules and runs the pod
6. Pod completes and is cleaned up

---

## Job Variables Deep Dive

### What gets sent to Azure/Kubernetes

When a worker picks up a flow run, the `job_variables` are used to create the actual infrastructure:

**For Azure Container Instances:**

```json
{
  "image": "myregistry.azurecr.io/quickstart:v1.0.0",
  "cpu": 1.0,
  "memory": 2.0,
  "environmentVariables": {
    "AZURE_STORAGE_CONNECTION_STRING": "...",
    "EXECUTION_ENVIRONMENT": "production"
  }
}
```

This gets translated to Azure API call:

```bash
az container create \
  --image myregistry.azurecr.io/quickstart:v1.0.0 \
  --cpu 1 \
  --memory 2 \
  --environment-variables \
    AZURE_STORAGE_CONNECTION_STRING="..." \
    EXECUTION_ENVIRONMENT="production"
```

**For Kubernetes:**

```yaml
apiVersion: batch/v1
kind: Job
metadata:
  namespace: prefect
spec:
  template:
    spec:
      containers:
        - name: flow
          image: myregistry.azurecr.io/quickstart:v1.0.0
          resources:
            requests:
              memory: "512Mi"
              cpu: "500m"
            limits:
              memory: "2Gi"
              cpu: "2000m"
```

---

## Templating in Job Variables

### Using Build Step Outputs

```yaml
job_variables:
  image: "{{ build-image.image }}" # Full image with tag
```

Resolves to: `myregistry.azurecr.io/quickstart:v1.0.0`

You can also use:

- `{{ build-image.image_name }}` → `myregistry.azurecr.io/quickstart`
- `{{ build-image.tag }}` → `v1.0.0`
- `{{ build-image.image }}` → `myregistry.azurecr.io/quickstart:v1.0.0`

### Using Environment Variables

```yaml
job_variables:
  env:
    AZURE_STORAGE_CONNECTION_STRING: "{{ $AZURE_STORAGE_CONNECTION_STRING }}"
    EXECUTION_ENVIRONMENT: "{{ $ENVIRONMENT or 'production' }}"
```

- `{{ $VAR }}` - Environment variable
- `{{ $VAR or 'default' }}` - With fallback default

---

## Creating Work Pools in Prefect

Work pools must be **created before deploying**. You have two options:

### Option 1: CLI (Recommended)

```bash
# Create Azure Container Instance work pool
prefect work-pool create azure-aci-pool \
  --type azure-container-instance

# Create Kubernetes work pool
prefect work-pool create azure-aks-pool \
  --type kubernetes
```

### Option 2: Prefect UI

1. Go to Work Pools page
2. Click "Create"
3. Select type (e.g., "Azure Container Instance")
4. Name it (e.g., "azure-aci-pool")
5. Configure base job template

---

## Base Job Template vs Job Variables

**Base Job Template** (in the work pool):

- Default configuration for ALL deployments using this pool
- Set once when creating the work pool
- Rarely changed

**Job Variables** (in the deployment):

- Deployment-specific overrides
- Can be different for each deployment
- Merged with base template at runtime

**Example:**

Work pool base template has:

```json
{
  "cpu": 0.5,
  "memory": 1.0,
  "image": "prefecthq/prefect:3-python3.11"
}
```

Deployment job variables:

```yaml
job_variables:
  cpu: 2.0 # ← Overrides base
  memory: 4.0 # ← Overrides base
  image: "{{ build-image.image }}" # ← Overrides base
```

Final config sent to Azure:

```json
{
  "cpu": 2.0,     # From deployment
  "memory": 4.0,  # From deployment
  "image": "myregistry.azurecr.io/quickstart:v1.0.0"  # From deployment
}
```

---

## Common Job Variables by Platform

### Azure Container Instances

```yaml
job_variables:
  image: "{{ build-image.image }}"
  cpu: 1.0
  memory: 2.0
  subnet_ids: [...] # Optional: VNet integration
  dns_name_label: my-container # Optional: DNS name
  env:
    KEY: value
```

### Kubernetes

```yaml
job_variables:
  image: "{{ build-image.image }}"
  namespace: prefect
  service_account_name: prefect-sa
  image_pull_policy: Always
  resources:
    requests:
      memory: "512Mi"
      cpu: "500m"
    limits:
      memory: "2Gi"
      cpu: "2000m"
```

### Docker

```yaml
job_variables:
  image: "{{ build-image.image }}"
  mem_limit: "2g"
  cpu_quota: 100000
  network_mode: bridge
  volumes:
    - /host/path:/container/path
  env:
    KEY: value
```

---

## Worker Commands

Once work pools are created, start workers to execute flow runs:

### Start ACI Worker

```bash
prefect worker start --pool azure-aci-pool
```

### Start AKS Worker (in cluster)

```bash
# Deploy worker to Kubernetes
kubectl create deployment prefect-worker \
  --image=prefecthq/prefect:3-python3.11 \
  -- prefect worker start --pool azure-aks-pool
```

### Start Worker for Specific Queue

```bash
prefect worker start \
  --pool azure-aci-pool \
  --work-queue high-priority
```

---

## Multiple Work Pools Strategy

Your config defines two work pools for different purposes:

| Work Pool        | Type | Use Case              | Cost        | Performance |
| ---------------- | ---- | --------------------- | ----------- | ----------- |
| `azure-aci-pool` | ACI  | Production batch jobs | Pay-per-use | Good        |
| `azure-aks-pool` | AKS  | Staging/testing       | Always-on   | Excellent   |

**Benefits:**

- ✅ **Cost optimization** - ACI for infrequent production, AKS for frequent testing
- ✅ **Environment isolation** - Separate infra for prod vs staging
- ✅ **Resource flexibility** - Different CPU/memory per environment
- ✅ **Risk management** - Test on AKS before promoting to ACI

---

## Summary

**Work Pools are infrastructure blueprints that define:**

1. **WHERE** flows run (Azure ACI, AKS, AWS, etc.)
2. **HOW MUCH** resources they get (CPU, memory)
3. **WHAT** configuration they need (env vars, volumes, etc.)

**In your config:**

- `azure_container_instance` (&aci_pool) → Serverless Azure containers
- `azure_kubernetes` (&aks_pool) → Kubernetes pods

**Key components:**

- `name` - Work pool identifier
- `work_queue_name` - Sub-queue for organization
- `job_variables` - Infrastructure configuration (overrides base template)

**Deployments reference work pools** to determine where and how they execute, making it easy to:

- Reuse infrastructure configs
- Switch between environments
- Manage multiple deployment patterns

🎯 **Think of work pools as "execution profiles" for your flows!**
