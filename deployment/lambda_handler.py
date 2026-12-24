"""
AWS Lambda Handler for FaceToHealth API

One function serves two interfaces:
  Path A - Amazon API Gateway HTTP API (payload format 2.0)
  Path B - Amazon Bedrock AgentCore Gateway Lambda target (MCP tools)

Large videos do not travel through either interface. Callers request a
pre-signed S3 upload (get_upload_url), upload the video directly to S3, and
then call analyze with the S3 key.
"""
import json
import os
import re
import shutil
import sys
import base64
import logging
import tempfile
import uuid
from datetime import datetime

# Add parent directory to path to import from main project
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import boto3
from botocore.config import Config

# Import from main project
from video_processor import VideoProcessor
from werkzeug.utils import secure_filename

logger = logging.getLogger()
logger.setLevel(os.environ.get('LOG_LEVEL', 'INFO'))

# SigV4 is required for pre-signed URLs in all Regions
s3_client = boto3.client('s3', config=Config(signature_version='s3v4'))
S3_BUCKET = os.environ.get('S3_BUCKET', 'facetohealth-storage')
ALLOWED_EXTENSIONS = {'mp4', 'avi', 'mov', 'mkv'}

UPLOAD_PREFIX = 'uploads/'
REPORT_PREFIX = 'reports/'
MAX_UPLOAD_BYTES = 100 * 1024 * 1024        # enforced by the pre-signed POST policy
UPLOAD_URL_EXPIRY = 900                      # 15 minutes
REPORT_URL_EXPIRY = 3600                     # 1 hour
UPLOAD_KEY_PATTERN = re.compile(r'^uploads/[A-Za-z0-9._-]{1,200}$')

def allowed_file(filename):
    """Check if file extension is allowed"""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def handler(event, context):
    """Entry point. Routes AgentCore Gateway tool calls and API Gateway requests."""
    try:
        tool_name = _agentcore_tool_name(context)
        if tool_name:
            return handle_agentcore_tool(tool_name, event)
        return handle_http(event)
    except Exception:
        # Log details server side only; never return internals to the caller
        logger.exception("Unhandled error")
        return response(500, {'error': 'Internal server error'})


# ---------------------------------------------------------------------------
# Path B: Amazon Bedrock AgentCore Gateway (Lambda target)
# ---------------------------------------------------------------------------
def _agentcore_tool_name(context):
    """Return the tool name for an AgentCore Gateway call, or None for other callers."""
    client_context = getattr(context, 'client_context', None)
    custom = getattr(client_context, 'custom', None) or {}
    full_name = custom.get('bedrockAgentCoreToolName')
    if not full_name:
        return None
    # The gateway names tools "<target_name>___<tool_name>"
    return full_name.split('___', 1)[-1]


def handle_agentcore_tool(tool_name, args):
    """Tool results are plain JSON objects. The gateway returns them to the agent."""
    logger.info("AgentCore tool call: %s", tool_name)
    if tool_name == 'get_upload_url':
        return create_upload(args.get('filename', ''))
    if tool_name == 'analyze_video':
        return analyze_s3_video(args.get('s3_key', ''))[1]
    if tool_name == 'get_report_url':
        return create_report_url(args.get('filename', ''))[1]
    return {'error': f'Unknown tool: {tool_name}'}


# ---------------------------------------------------------------------------
# Path A: Amazon API Gateway HTTP API (payload format 2.0)
# ---------------------------------------------------------------------------
def handle_http(event):
    request_context = event.get('requestContext', {})
    if 'http' in request_context:
        http_method = request_context['http']['method']
        path = event.get('rawPath', '/')
    else:
        http_method = event.get('httpMethod', 'GET')
        path = event.get('path', '/')

    # Never log the request body: it can contain video bytes or user data
    logger.info("HTTP request: %s %s", http_method, path)

    headers = event.get('headers', {})
    body = event.get('body', '')
    if event.get('isBase64Encoded', False) and body:
        body = base64.b64decode(body)

    if path == '/api/v1/health' and http_method == 'GET':
        return health_check()
    if path == '/api/v1/info' and http_method == 'GET':
        return api_info()
    if path == '/api/v1/upload-url' and http_method == 'POST':
        payload = _json_body(body)
        if payload is None:
            return response(400, {'error': 'Body must be JSON'})
        result = create_upload(payload.get('filename', ''))
        return response(400 if 'error' in result else 200, result)
    if path == '/api/v1/analyze' and http_method == 'POST':
        return analyze_video(body, headers)
    if path.startswith('/api/v1/reports/') and http_method == 'GET':
        status, result = create_report_url(path.split('/')[-1])
        return response(status, result)
    return response(404, {'error': 'Not found'})


def _json_body(body):
    try:
        if isinstance(body, bytes):
            body = body.decode('utf-8')
        return json.loads(body) if body else {}
    except (ValueError, UnicodeDecodeError):
        return None


def response(status_code, body_dict):
    """Helper to create API Gateway response"""
    # SECURITY: set ALLOWED_ORIGIN to your UI domain (security/step3_restrict_cors.sh)
    allowed_origin = os.environ.get('ALLOWED_ORIGIN', '*')
    return {
        'statusCode': status_code,
        'headers': {
            'Content-Type': 'application/json',
            'Access-Control-Allow-Origin': allowed_origin,
            'Access-Control-Allow-Methods': 'GET, POST, OPTIONS',
            'Access-Control-Allow-Headers': 'Content-Type, x-api-key'
        },
        'body': json.dumps(body_dict)
    }


def health_check():
    """Health check endpoint"""
    return response(200, {
        'status': 'healthy',
        'service': 'FaceToHealth API',
        'version': '1.2.0',
        'environment': 'AWS Lambda',
        'timestamp': datetime.now().isoformat()
    })


def api_info():
    """API information endpoint"""
    return response(200, {
        'service': 'FaceToHealth Backend API',
        'version': '1.2.0',
        'description': 'REST API for health monitoring analysis using facial video',
        'environment': 'AWS Lambda',
        'endpoints': {
            'health': '/api/v1/health',
            'info': '/api/v1/info',
            'upload_url': '/api/v1/upload-url',
            'analyze': '/api/v1/analyze',
            'reports': '/api/v1/reports/<filename>'
        },
        'supported_formats': sorted(ALLOWED_EXTENSIONS),
        'max_file_size_mb': MAX_UPLOAD_BYTES // (1024 * 1024),
        'direct_upload_limit_mb': 4,
        'storage': 'S3',
        'note': 'Videos over about 4 MB must use /upload-url and then /analyze with s3_key'
    })


# ---------------------------------------------------------------------------
# Shared operations (used by both paths)
# ---------------------------------------------------------------------------
def create_upload(filename):
    """Return a pre-signed S3 POST that lets the caller upload one video directly."""
    filename = secure_filename(filename or '')
    if not filename or not allowed_file(filename):
        return {'error': 'Invalid filename',
                'message': f'Allowed extensions: {", ".join(sorted(ALLOWED_EXTENSIONS))}'}
    key = f"{UPLOAD_PREFIX}{uuid.uuid4().hex}_{filename}"
    post = s3_client.generate_presigned_post(
        Bucket=S3_BUCKET,
        Key=key,
        Conditions=[['content-length-range', 1, MAX_UPLOAD_BYTES]],
        ExpiresIn=UPLOAD_URL_EXPIRY
    )
    return {
        'success': True,
        's3_key': key,
        'upload': post,   # {'url': ..., 'fields': {...}}: send as multipart/form-data
        'expires_in': UPLOAD_URL_EXPIRY,
        'max_size_bytes': MAX_UPLOAD_BYTES,
        'next_step': 'Upload the file with the returned fields, then call analyze with s3_key'
    }


def create_report_url(filename):
    """Return (status, body) with a pre-signed GET URL for one report."""
    filename = secure_filename(filename or '')
    key = f"{REPORT_PREFIX}{filename}"
    try:
        s3_client.head_object(Bucket=S3_BUCKET, Key=key)
    except Exception:
        return 404, {'error': 'File not found'}
    url = s3_client.generate_presigned_url(
        'get_object', Params={'Bucket': S3_BUCKET, 'Key': key}, ExpiresIn=REPORT_URL_EXPIRY)
    return 200, {'success': True, 'download_url': url, 'filename': filename,
                 'expires_in': REPORT_URL_EXPIRY}


def analyze_s3_video(s3_key):
    """Download an uploaded video, analyze it, and delete it. Returns (status, body)."""
    if not UPLOAD_KEY_PATTERN.match(s3_key or '') or not allowed_file(s3_key):
        return 400, {'error': 'Invalid s3_key', 'message': 'Use the s3_key returned by upload-url'}
    work_dir = tempfile.mkdtemp(prefix='analyze-')   # private (0700), unique per call
    local_path = os.path.join(work_dir, os.path.basename(s3_key))
    try:
        try:
            s3_client.download_file(S3_BUCKET, s3_key, local_path)
        except Exception:
            return 404, {'error': 'Video not found', 'message': 'Upload the video before calling analyze'}
        return 200, run_analysis(local_path, work_dir)
    except Exception:
        logger.exception("Processing error")
        return 500, {'error': 'Processing error'}
    finally:
        shutil.rmtree(work_dir, ignore_errors=True)
        # Videos are deleted after processing. The bucket lifecycle rule is the backstop.
        try:
            s3_client.delete_object(Bucket=S3_BUCKET, Key=s3_key)
        except Exception:
            logger.warning("Could not delete uploaded video %s", s3_key)


def analyze_video(body, headers):
    """
    POST /api/v1/analyze
    - application/json {"s3_key": "uploads/..."}: any video size up to the upload limit
    - multipart/form-data: small videos only (API Gateway/Lambda 6 MB request limit)
    """
    content_type = headers.get('content-type', headers.get('Content-Type', ''))

    if 'application/json' in content_type:
        payload = _json_body(body)
        if payload is None:
            return response(400, {'error': 'Body must be JSON'})
        status, result = analyze_s3_video(payload.get('s3_key', ''))
        return response(status, result)

    if 'multipart/form-data' not in content_type:
        return response(400, {
            'error': 'Invalid content type',
            'message': 'Use application/json with s3_key, or multipart/form-data for small videos'
        })

    work_dir = tempfile.mkdtemp(prefix='analyze-')
    local_path = os.path.join(work_dir, 'upload.mp4')
    try:
        boundary = content_type.split('boundary=')[-1]
        if isinstance(body, str):
            body = body.encode('latin-1')
        video_data = None
        for part in body.split(f'--{boundary}'.encode()):
            if b'filename=' in part and b'\r\n\r\n' in part:
                video_data = part.split(b'\r\n\r\n', 1)[1].split(b'\r\n--')[0]
                break
        if not video_data:
            return response(400, {'error': 'No video data found'})
        with open(local_path, 'wb') as f:
            f.write(video_data)
        return response(200, run_analysis(local_path, work_dir))
    except Exception:
        logger.exception("Processing error")
        return response(500, {'error': 'Processing error'})
    finally:
        shutil.rmtree(work_dir, ignore_errors=True)


def run_analysis(video_path, work_dir):
    """Run the CV/PPG pipeline, store reports in S3, and return the result body."""
    reports_dir = os.path.join(work_dir, 'reports')
    os.makedirs(reports_dir, mode=0o700, exist_ok=True)
    result = VideoProcessor(reports_folder=reports_dir).process_and_analyze(video_path)

    signal_data = result['signal_data']
    analysis = result['analysis']

    reports, report_urls = {}, {}
    # ReportGenerator returns full paths (text_report, json_report) and base names
    # (text_filename, json_filename). Upload by base name only.
    for report_type in ('text_filename', 'json_filename'):
        report_file = os.path.basename(result['reports'].get(report_type) or '')
        local_path = os.path.join(reports_dir, report_file)
        if report_file and os.path.isfile(local_path):
            key = f"{REPORT_PREFIX}{report_file}"
            s3_client.upload_file(local_path, S3_BUCKET, key)
            reports[report_type] = report_file
            report_urls[report_type] = s3_client.generate_presigned_url(
                'get_object', Params={'Bucket': S3_BUCKET, 'Key': key}, ExpiresIn=REPORT_URL_EXPIRY)

    hr_data = analysis.get('heart_rate', {})
    hrv_data = analysis.get('hrv', {})
    resp_data = analysis.get('respiratory', {})
    health_assessment = analysis.get('health_assessment', {})
    classifications = analysis.get('classifications', {})
    capture_info = analysis.get('capture_info', {})
    health_score = analysis.get('health_score', {})

    def label(c):
        return (c or {}).get('label', 'Unknown')

    def status(c):
        if not c:
            return 'Unknown'
        return 'Normal' if c.get('in_normal_range', False) else 'Abnormal'

    rate = capture_info.get('face_detection_rate', 0)
    return {
        'success': True,
        'timestamp': datetime.now().isoformat(),
        'disclaimer': 'Estimates for demonstration only. Not clinically validated.',
        'analysis': {
            'health_score': health_score.get('total_score', 0),
            'grade': health_score.get('grade', 'N/A'),
            'heart_rate': {
                'value': hr_data.get('heart_rate_bpm', 0),
                'unit': 'BPM',
                'classification': label(classifications.get('heart_rate')),
                'range': classifications.get('heart_rate', {}).get('range', ''),
                'status': status(classifications.get('heart_rate'))
            },
            'hrv': {
                'sdnn': hrv_data.get('hrv_sdnn', 0),
                'rmssd': hrv_data.get('hrv_rmssd', 0),
                'unit': 'ms',
                'classification': label(classifications.get('hrv')),
                'range': classifications.get('hrv', {}).get('range', ''),
                'status': status(classifications.get('hrv'))
            },
            'respiratory_rate': {
                'value': resp_data.get('respiratory_rate_bpm', 0),
                'unit': 'breaths/min',
                'classification': label(classifications.get('respiratory_rate')),
                'range': classifications.get('respiratory_rate', {}).get('range', ''),
                'status': status(classifications.get('respiratory_rate'))
            },
            'data_quality': {
                'percentage': rate,
                'classification': 'Good' if rate > 80 else 'Fair' if rate > 50 else 'Poor',
                'total_frames': signal_data['total_frames'],
                'face_detected_frames': signal_data['face_detected_frames']
            }
        },
        'conditions': analysis.get('potential_conditions', []),
        'recommendations': health_assessment.get('recommendation', ''),
        'reports': reports,
        'report_urls': report_urls,
        'report_url_expires_in': REPORT_URL_EXPIRY
    }


def _remove(path):
    try:
        if path and os.path.exists(path):
            os.remove(path)
    except OSError:
        pass
