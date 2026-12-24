# FaceToHealth Tests

This folder contains all test scripts for the FaceToHealth API.

## Test Files

### Local API Tests
- **test_local_api.py** - Test local API endpoints (from util/)

### AWS Deployment Tests
- **test_deployment_api.py** - Test deployed Lambda API (from deployment/)
- **test_deployment_upload.sh** - Test video upload to deployed API (from deployment/)
- **test_aws_api.py** - AWS API integration tests
- **test_aws_upload.py** - AWS upload functionality tests
- **test_aws_upload.sh** - AWS upload shell script

### Test Data
- **test-payload.json** - Sample payload for testing

## Usage

### Test Local API
```bash
# Activate environment
source .venv/bin/activate

# Start local API
./util/run_api.sh

# Run tests (in another terminal)
python tests/test_local_api.py
```

### Test AWS Deployment
```bash
# Test deployed API
python tests/test_deployment_api.py

# Test video upload
./tests/test_deployment_upload.sh
```

### Test the AgentCore Gateway (Path B)
```bash
export GATEWAY_URL=<MCP URL printed by deployment_scripts/step11_create_agentcore_gateway.sh>
python tests/test_agentcore_gateway.py
```

### Offline unit tests
```bash
python -m pytest tests/test_lambda_handler.py
```

## Requirements

- Active Python virtual environment (.venv)
- API_KEY.txt in root directory and `API_ENDPOINT` set (for AWS tests)
- Running local API (for local tests)
- Deployed Lambda function (for deployment tests)
