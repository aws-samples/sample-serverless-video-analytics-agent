#!/usr/bin/env python3
"""
Smoke test for the AgentCore Gateway (Path B).

Lists the gateway tools, then calls get_upload_url. Requests are SigV4-signed
for the bedrock-agentcore service (the gateway uses AWS_IAM inbound auth).

Usage:
    export GATEWAY_URL=https://<gateway-id>.gateway.bedrock-agentcore.<region>.amazonaws.com/mcp
    python tests/test_agentcore_gateway.py
"""
import json
import os
import sys
import urllib.request

import boto3
from botocore.auth import SigV4Auth
from botocore.awsrequest import AWSRequest

GATEWAY_URL = os.environ.get('GATEWAY_URL')
REGION = os.environ.get('AWS_REGION', 'us-east-1')
TARGET_NAME = os.environ.get('TARGET_NAME', 'FaceToHealth')


def mcp_call(method, params=None, request_id=1):
    payload = json.dumps({'jsonrpc': '2.0', 'id': request_id, 'method': method,
                          'params': params or {}})
    request = AWSRequest(method='POST', url=GATEWAY_URL, data=payload,
                         headers={'Content-Type': 'application/json'})
    SigV4Auth(boto3.Session().get_credentials(), 'bedrock-agentcore', REGION).add_auth(request)
    http_request = urllib.request.Request(GATEWAY_URL, data=payload.encode(),
                                          headers=dict(request.headers), method='POST')
    with urllib.request.urlopen(http_request, timeout=60) as resp:  # nosec B310 - https enforced in main()
        return json.loads(resp.read())


def main():
    if not GATEWAY_URL:
        sys.exit('Set GATEWAY_URL to the MCP URL printed by step11_create_agentcore_gateway.sh')
    if not GATEWAY_URL.startswith('https://'):
        sys.exit('GATEWAY_URL must start with https://')

    tools = mcp_call('tools/list')['result']['tools']
    names = sorted(t['name'] for t in tools)
    print('Tools:', names)
    expected = {f'{TARGET_NAME}___{n}' for n in ('get_upload_url', 'analyze_video', 'get_report_url')}
    if not expected <= set(names):
        sys.exit(f'Missing tools: {expected - set(names)}')

    result = mcp_call('tools/call', {'name': f'{TARGET_NAME}___get_upload_url',
                                     'arguments': {'filename': 'face.mp4'}}, request_id=2)
    print(json.dumps(result, indent=2)[:800])
    if 'error' in result:
        sys.exit(f"Tool call failed: {result['error']}")
    print('OK')


if __name__ == '__main__':
    main()
