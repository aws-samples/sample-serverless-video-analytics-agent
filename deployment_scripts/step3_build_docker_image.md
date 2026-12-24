# Step 3: Build Docker Image

## Purpose
Build a Docker container image containing the FaceToHealth API application and all its dependencies.

## What This Step Does
1. Builds Docker image from Dockerfile
2. Installs Python dependencies
3. Copies application code
4. Configures Lambda handler
5. Creates image compatible with AWS Lambda

## Why This Step Is Important
- **Containerization**: Packages application with all dependencies
- **Consistency**: Same environment in development and production
- **Lambda Compatibility**: Built for AWS Lambda's container runtime
- **Dependency Management**: Includes OpenCV, NumPy, and other libraries

## Technology: Docker

### What is Docker?
Docker is a platform for developing, shipping, and running applications in containers. Containers package software with everything needed to run it.

### Why Docker for Lambda?
- **Large Dependencies**: OpenCV and ML libraries exceed Lambda's 250MB limit for zip files
- **System Libraries**: Requires specific system packages (libGL, libgomp)
- **Reproducibility**: Exact same environment every time
- **Flexibility**: Full control over runtime environment

## How to Run
```bash
cd facetohealth-api/deployment_scripts
chmod +x step3_build_docker_image.sh
./step3_build_docker_image.sh
```

## Build Configuration

### Platform: linux/amd64
Lambda runs on x86_64 architecture, so we must build for this platform even on Apple Silicon (M1/M2) Macs.

### Build Flags
- `--platform linux/amd64`: Target Lambda's architecture
- `--provenance=false`: Avoid OCI manifest issues with ECR
- `--sbom=false`: Disable software bill of materials

### Base Image
```dockerfile
FROM public.ecr.aws/lambda/python:3.13
```
AWS-provided base image optimized for Lambda with Python 3.13.

## Expected Output
```
==========================================
Step 3: Build Docker Image
==========================================

Configuration:
  Image: facetohealth-api
  Platform: linux/amd64
  Build context: /path/to/facetohealth-api

Building Docker image...
This may take 2-3 minutes...

[+] Building 120.5s (17/17) FINISHED
 => [internal] load build definition
 => [internal] load .dockerignore
 => [internal] load metadata
 => [ 1/12] FROM public.ecr.aws/lambda/python:3.13
 => [ 2/12] RUN dnf install -y mesa-libGL libgomp
 => [ 3/12] COPY requirements.txt /var/task/
 => [ 4/12] RUN pip install --no-cache-dir -r requirements.txt
 => [ 5/12] COPY api.py /var/task/
 => [ 6/12] COPY config.py /var/task/
 => [ 7/12] COPY video_processor.py /var/task/
 => [ 8/12] COPY face_detector.py /var/task/
 => [ 9/12] COPY vitals_analytics.py /var/task/
 => [10/12] COPY report_generator.py /var/task/
 => [11/12] COPY deployment/lambda_handler.py /var/task/
 => exporting to image
 => => naming to docker.io/library/facetohealth-api:latest

==========================================
Step 3 Complete
==========================================

Docker image built: facetohealth-api:latest

Verify image:
  docker images | grep facetohealth-api

Next step: Run step4_push_to_ecr.sh
```

## What Gets Created

### Docker Image
- **Name**: `facetohealth-api:latest`
- **Size**: ~1.2 GB
- **Base**: AWS Lambda Python 3.13
- **Contents**:
  - Python 3.13 runtime
  - OpenCV 4.x
  - NumPy, SciPy
  - Application code
  - Lambda handler

## Verification
```bash
# List Docker images
docker images | grep facetohealth-api

# Inspect image
docker inspect facetohealth-api:latest

# Test image locally (optional)
docker run -p 9000:8080 facetohealth-api:latest
```

## Troubleshooting

### Docker Not Running
**Error**: `Cannot connect to the Docker daemon`

**Solution**:
- Start Docker Desktop
- Wait for Docker to be ready
- Run script again

### Build Fails - Out of Disk Space
**Error**: `no space left on device`

**Solution**:
```bash
# Clean up old images
docker system prune -a

# Remove unused volumes
docker volume prune
```

### Build Fails - Network Issues
**Error**: `failed to fetch metadata`

**Solution**:
- Check internet connection
- Retry the build
- Use Docker Desktop's proxy settings if behind corporate firewall

### Platform Warning on M1/M2 Macs
**Warning**: `The requested image's platform (linux/amd64) does not match`

**Action**: This is expected and correct. Lambda requires linux/amd64.

## Build Time
- **First build**: 2-3 minutes (downloads base image and installs dependencies)
- **Subsequent builds**: 30-60 seconds (uses Docker cache)

## Image Layers
```
Layer 1: AWS Lambda Python 3.13 base (~800 MB)
Layer 2: System dependencies (mesa-libGL, libgomp) (~50 MB)
Layer 3: Python packages (OpenCV, NumPy, etc.) (~300 MB)
Layer 4: Application code (~1 MB)
Layer 5: Lambda handler (~10 KB)
```

## What Happens Next
The built image will be tagged and pushed to ECR in Step 4.

## Architecture Context
```
┌─────────────────────────────────────┐
│   Step 3: Build Docker Image        │
│                                     │
│   ┌─────────────────────────────┐  │
│   │  Docker Build               │  │
│   │  ├─ Base: Lambda Python     │  │
│   │  ├─ System deps             │  │
│   │  ├─ Python packages         │  │
│   │  └─ Application code        │  │
│   └─────────────────────────────┘  │
│                                     │
│   Next: Push to ECR ──────────────> │
└─────────────────────────────────────┘
```

## Related Documentation
- [Docker Build Reference](https://docs.docker.com/engine/reference/commandline/build/)
- [Lambda Container Images](https://docs.aws.amazon.com/lambda/latest/dg/images-create.html)
- [Multi-platform Builds](https://docs.docker.com/build/building/multi-platform/)

## Dependencies
- Step 1: Prerequisites verified
- Step 2: ECR repository created
- Docker running
- Dockerfile in deployment/ folder

## Next Step
→ [Step 4: Push to ECR](step4_push_to_ecr.md)
