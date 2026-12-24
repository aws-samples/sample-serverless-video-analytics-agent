"""
Offline tests for deployment/lambda_handler.py (no AWS calls, no video processing).
Run: python -m pytest tests/test_lambda_handler.py
"""
import json
import os
import sys
import types
from unittest.mock import MagicMock

import pytest

# Stub the CV pipeline so the tests do not need OpenCV
stub = types.ModuleType('video_processor')
stub.VideoProcessor = MagicMock()
sys.modules['video_processor'] = stub
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'deployment'))

os.environ.setdefault('AWS_DEFAULT_REGION', 'us-east-1')
os.environ.setdefault('AWS_ACCESS_KEY_ID', 'test')
os.environ.setdefault('AWS_SECRET_ACCESS_KEY', 'test')

import lambda_handler as lh  # noqa: E402


class Ctx:
    """Mimics the Lambda context passed by an AgentCore Gateway."""
    def __init__(self, tool=None):
        self.client_context = types.SimpleNamespace(
            custom={'bedrockAgentCoreToolName': tool} if tool else {})


def http_event(method, path, body=None, content_type='application/json'):
    return {
        'requestContext': {'http': {'method': method}},
        'rawPath': path,
        'headers': {'content-type': content_type},
        'body': json.dumps(body) if body is not None else '',
        'isBase64Encoded': False,
    }


def test_health():
    r = lh.handler(http_event('GET', '/api/v1/health'), Ctx())
    assert r['statusCode'] == 200


def test_unknown_route():
    assert lh.handler(http_event('GET', '/nope'), Ctx())['statusCode'] == 404


def test_upload_url_http():
    r = lh.handler(http_event('POST', '/api/v1/upload-url', {'filename': 'a.mp4'}), Ctx())
    body = json.loads(r['body'])
    assert r['statusCode'] == 200
    assert body['s3_key'].startswith('uploads/')
    assert 'url' in body['upload'] and 'fields' in body['upload']


def test_upload_url_rejects_bad_extension():
    r = lh.handler(http_event('POST', '/api/v1/upload-url', {'filename': 'a.exe'}), Ctx())
    assert r['statusCode'] == 400


@pytest.mark.parametrize('key', ['', '../etc/passwd', 'reports/a.mp4', 'uploads/../x.mp4',
                                 'uploads/a.txt', 'uploads/a/b.mp4'])
def test_analyze_rejects_bad_s3_key(key):
    r = lh.handler(http_event('POST', '/api/v1/analyze', {'s3_key': key}), Ctx())
    assert r['statusCode'] == 400


def test_agentcore_upload_tool_strips_target_prefix():
    result = lh.handler({'filename': 'face.mp4'}, Ctx('FaceToHealth___get_upload_url'))
    assert result['success'] is True and result['s3_key'].startswith('uploads/')


def test_agentcore_unknown_tool():
    result = lh.handler({}, Ctx('FaceToHealth___other'))
    assert 'error' in result


def test_agentcore_analyze_invalid_key():
    result = lh.handler({'s3_key': 'bad'}, Ctx('FaceToHealth___analyze_video'))
    assert result['error'] == 'Invalid s3_key'


def test_analyze_deletes_uploaded_video(monkeypatch):
    s3 = MagicMock()
    monkeypatch.setattr(lh, 's3_client', s3)
    monkeypatch.setattr(lh, 'run_analysis', lambda path, work_dir: {'success': True})
    status, body = lh.analyze_s3_video('uploads/abc_face.mp4')
    assert status == 200 and body['success']
    s3.delete_object.assert_called_once_with(Bucket=lh.S3_BUCKET, Key='uploads/abc_face.mp4')


def test_run_analysis_uploads_reports_by_filename(monkeypatch, tmp_path):
    """ReportGenerator returns full paths and base names; S3 keys must use base names."""
    reports_dir = tmp_path / 'reports'

    def fake_process(self_or_path, *args, **kwargs):
        (reports_dir / 'health_report_1.txt').write_text('t')
        (reports_dir / 'health_report_1.json').write_text('{}')
        return {
            'signal_data': {'total_frames': 10, 'face_detected_frames': 9},
            'analysis': {},
            'reports': {
                'text_report': str(reports_dir / 'health_report_1.txt'),
                'json_report': str(reports_dir / 'health_report_1.json'),
                'text_filename': 'health_report_1.txt',
                'json_filename': 'health_report_1.json',
            },
        }

    processor = MagicMock()
    processor.return_value.process_and_analyze.side_effect = fake_process
    monkeypatch.setattr(lh, 'VideoProcessor', processor)
    s3 = MagicMock()
    s3.generate_presigned_url.return_value = 'https://example.com/signed'
    monkeypatch.setattr(lh, 's3_client', s3)

    body = lh.run_analysis(str(tmp_path / 'v.mp4'), str(tmp_path))
    keys = sorted(call.args[2] for call in s3.upload_file.call_args_list)
    assert keys == ['reports/health_report_1.json', 'reports/health_report_1.txt']
    assert body['reports'] == {'text_filename': 'health_report_1.txt', 'json_filename': 'health_report_1.json'}
    assert set(body['report_urls']) == {'text_filename', 'json_filename'}

