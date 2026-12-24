"""
Lambda authorizer for API Gateway HTTP API (payload format 2.0, simple responses).

Validates the x-api-key header against a secret in AWS Secrets Manager using a
constant-time comparison. The key is never stored in an environment variable.
Rotate it by writing a new secret version; the cache refreshes within 5 minutes.
"""
import hmac
import os
import time

import boto3

_secrets = boto3.client('secretsmanager')
_CACHE_TTL_SECONDS = 300
_cache = {'value': None, 'expires': 0.0}


def _get_api_key():
    now = time.time()
    if _cache['value'] is None or now >= _cache['expires']:
        secret_id = os.environ['API_KEY_SECRET_ARN']
        _cache['value'] = _secrets.get_secret_value(SecretId=secret_id)['SecretString']
        _cache['expires'] = now + _CACHE_TTL_SECONDS
    return _cache['value']


def handler(event, context):
    # Do not log the event: it contains the caller's API key
    try:
        valid_api_key = _get_api_key()
    except Exception:
        print("ERROR: could not read the API key secret")
        return {'isAuthorized': False}

    headers = event.get('headers') or {}
    provided = headers.get('x-api-key') or headers.get('X-Api-Key')
    if provided and hmac.compare_digest(provided.encode(), valid_api_key.encode()):
        return {'isAuthorized': True}
    return {'isAuthorized': False}
