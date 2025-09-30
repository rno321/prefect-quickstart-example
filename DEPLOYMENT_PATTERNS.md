# Prefect Deployment Patterns Explained

## The Confusion You Spotted 🎯

You're absolutely right to question this! The relationship between **BUILD/PUSH** and **PULL** sections can be confusing.

## Two Main Patterns

### Pattern 1: Code Baked into Docker Image ✅ (Current Config)

**What happens:**

```
BUILD → Creates Docker image WITH your code inside
PUSH  → Pushes image to Azure Container Registry
PULL  → Just sets working directory (code already in image!)
RUN   → Starts container, code is already there
```

**Flow:**

```
Your Code
    ↓
[BUILD] → Docker Image (includes code)
    ↓
[PUSH] → Azure Container Registry
    ↓
[DEPLOY] → Register with Prefect
    ↓
[WORKER PULLS IMAGE] → Image has everything
    ↓
[RUN] → Execute flow
```

**Pros:**

- ✅ Faster execution (no git clone at runtime)
- ✅ More reproducible (exact code version in image)
- ✅ No git authentication needed at runtime
- ✅ Works offline/in restricted networks

**Cons:**

- ❌ Must rebuild image for code changes
- ❌ Larger image size
- ❌ Slower build times

**When to use:**

- Production deployments
- When you want immutability
- Azure Container Instances
- Docker/Kubernetes environments

---

### Pattern 2: Separate Code and Environment

**What happens:**

```
BUILD → Creates Docker image WITHOUT your code (just Python + deps)
PUSH  → Pushes base image to registry
PULL  → Clones code from Git at runtime
RUN   → Starts container, then pulls code, then executes
```

**Flow:**

```
Python Dependencies
    ↓
[BUILD] → Base Docker Image (no code)
    ↓
[PUSH] → Azure Container Registry
    ↓
[DEPLOY] → Register with Prefect
    ↓
[WORKER PULLS IMAGE] → Gets base image
    ↓
[PULL] → Git clone your code
    ↓
[RUN] → Execute flow
```

**Pros:**

- ✅ No rebuild for code changes
- ✅ Smaller base image
- ✅ Faster iterations during development
- ✅ Can use different code versions without rebuilding

**Cons:**

- ❌ Slower startup (git clone at runtime)
- ❌ Needs git authentication at runtime
- ❌ Network dependency
- ❌ Less reproducible (git branch can change)

**When to use:**

- Development/testing
- Rapid iteration
- When dependencies change rarely but code changes often
- CI/CD pipelines where you want to test code without rebuilding

---

## Current Configuration (Pattern 1)

Your `prefect.yaml` is configured for **Pattern 1**:

```yaml
# BUILD: Code goes INTO the image
build:
  - prefect_docker.deployments.steps.build_docker_image:
      dockerfile: auto # ← This copies your code into the image!

# PUSH: Push the complete image
push:
  - prefect_docker.deployments.steps.push_docker_image:
      # Pushes image with code inside

# PULL: Minimal - just set working directory
pull:
  - prefect.deployments.steps.set_working_directory:
      directory: /opt/prefect/flows # Code already there!
```

---

## How to Switch to Pattern 2

If you want to use **Pattern 2** (separate code), modify your `prefect.yaml`:

```yaml
# BUILD: Base image only (custom Dockerfile)
build:
  - prefect_docker.deployments.steps.build_docker_image:
      dockerfile: Dockerfile # ← Custom Dockerfile WITHOUT code
      # Don't use "auto" - it copies code

# PUSH: Push base image
push:
  - prefect_docker.deployments.steps.push_docker_image:
      # Push base image only

# PULL: Clone code at runtime
pull:
  - prefect.deployments.steps.git_clone:
      repository: https://github.com/rno321/prefect-quickstart-example.git
      branch: main
      # Code pulled fresh each run
```

And create a custom `Dockerfile`:

```dockerfile
FROM prefecthq/prefect:3-python3.11

# Install your dependencies
COPY requirements.txt .
RUN pip install -r requirements.txt

# DON'T copy code - it will be pulled at runtime
# No COPY . /opt/prefect/flows

WORKDIR /opt/prefect/flows
```

---

## Quick Comparison

| Aspect                    | Pattern 1 (Baked)   | Pattern 2 (Runtime) |
| ------------------------- | ------------------- | ------------------- |
| Code location             | Inside Docker image | Pulled from git     |
| `dockerfile`              | `auto`              | Custom Dockerfile   |
| Rebuild for code changes? | Yes                 | No                  |
| Runtime speed             | Faster              | Slower (git clone)  |
| Reproducibility           | High                | Medium              |
| Best for                  | Production          | Development         |
| Azure fit                 | Container Instances | App Services        |

---

## Hybrid Pattern (Advanced)

You can also do a **hybrid approach**:

```yaml
build:
  - prefect_docker.deployments.steps.build_docker_image:
      dockerfile: auto # Bake code in

push:
  - prefect_docker.deployments.steps.push_docker_image: # Push image
  - prefect_azure.deployments.steps.push_to_azure_blob_storage: # ALSO push code

pull:
  - prefect_azure.deployments.steps.pull_from_azure_blob_storage:
      # Pull from blob storage (faster than git, more flexible than baked)
```

This gives you:

- Image as fallback
- Ability to update code via Blob Storage
- No git dependency at runtime

---

## Recommendation for Azure

For **Azure Container Instances (ACI)**:

- Use **Pattern 1** (current config) ✅
- Simpler, faster, more reliable
- Rebuild is quick with `prefect deploy`

For **Azure Kubernetes (AKS)**:

- Use **Pattern 1** for production
- Use **Pattern 2** for development/staging

For **Azure App Services / Functions**:

- Consider **Hybrid** with Blob Storage
- Good balance of flexibility and speed

---

## The Bottom Line

Your observation was spot-on! The original config I provided was confusing because it:

1. Built an image with code inside
2. Then tried to clone code again

The **fixed version** now:

1. Builds image with code inside (`dockerfile: auto`)
2. Just sets working directory (code already there!)

This is the **recommended pattern for Azure** - simpler and more reliable! 🎯
