#!/usr/bin/env python3
"""
FaceToHealth - Backend API Server
Standalone REST API for health monitoring analysis
"""

import os
import sys
from datetime import datetime
from pathlib import Path
from flask import Flask, request, jsonify, send_file
from flask_cors import CORS
from werkzeug.utils import secure_filename

# Import local config
try:
    from config import (
        API_VERSION, DEBUG, HOST, PORT,
        MAX_UPLOAD_SIZE, ALLOWED_EXTENSIONS,
        MIN_CAPTURE_DURATION, MAX_CAPTURE_DURATION, DEFAULT_CAPTURE_DURATION,
        CAPTURE_WIDTH, CAPTURE_HEIGHT, CAPTURE_FPS, VIDEO_CODEC,
        CAMERA_INDEX, CAMERA_FALLBACK_INDICES,
        UPLOADS_DIR, REPORTS_DIR, DATA_DIR
    )
except ImportError:
    from api.config import (
        API_VERSION, DEBUG, HOST, PORT,
        MAX_UPLOAD_SIZE, ALLOWED_EXTENSIONS,
        MIN_CAPTURE_DURATION, MAX_CAPTURE_DURATION, DEFAULT_CAPTURE_DURATION,
        CAPTURE_WIDTH, CAPTURE_HEIGHT, CAPTURE_FPS, VIDEO_CODEC,
        CAMERA_INDEX, CAMERA_FALLBACK_INDICES,
        UPLOADS_DIR, REPORTS_DIR, DATA_DIR
    )

# Import VideoProcessor
try:
    from .video_processor import VideoProcessor
except ImportError:
    from video_processor import VideoProcessor

# Import cv2 for video capture
import cv2

# Initialize Flask app
app = Flask(__name__)
CORS(app)

# Configuration
BASE_DIR = Path(__file__).parent.parent  # project root (parent of src)
UPLOAD_FOLDER = BASE_DIR / UPLOADS_DIR
REPORTS_FOLDER = BASE_DIR / REPORTS_DIR
DATA_FOLDER = BASE_DIR / DATA_DIR
UPLOAD_FOLDER.mkdir(exist_ok=True)
REPORTS_FOLDER.mkdir(exist_ok=True)
DATA_FOLDER.mkdir(exist_ok=True)

ALLOWED_EXTENSIONS_SET = set(ALLOWED_EXTENSIONS)

app.config['MAX_CONTENT_LENGTH'] = MAX_UPLOAD_SIZE

# Initialize video processor
video_processor = VideoProcessor(reports_folder=str(REPORTS_FOLDER))


def allowed_file(filename):
    """Check if file extension is allowed"""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS_SET


@app.route('/api/v1/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'service': 'FaceToHealth API',
        'version': API_VERSION,
        'timestamp': datetime.now().isoformat()
    }), 200


@app.route('/api/v1/info', methods=['GET'])
def api_info():
    """API information endpoint"""
    return jsonify({
        'service': 'FaceToHealth Backend API',
        'version': API_VERSION,
        'description': 'REST API for health monitoring analysis using facial video',
        'endpoints': {
            'health': '/api/v1/health',
            'info': '/api/v1/info',
            'analyze': '/api/v1/analyze',
            'capture': '/api/v1/capture',
            'reports': '/api/v1/reports/<filename>'
        },
        'supported_formats': ALLOWED_EXTENSIONS,
        'max_file_size_mb': MAX_UPLOAD_SIZE / (1024 * 1024)
    }), 200


@app.route('/api/v1/analyze', methods=['POST'])
def analyze_video():
    """
    Analyze uploaded video for vital signs
    Supports both file upload and filename reference (for captured videos)
    """
    try:
        # Check if this is a reference to a captured video
        from_capture = request.form.get('from_capture', 'false').lower() == 'true'
        
        if from_capture:
            # Analyze a previously captured video by filename
            filename = request.form.get('filename')
            if not filename:
                return jsonify({
                    'error': 'No filename provided',
                    'message': 'Filename is required when from_capture is true'
                }), 400
            
            # SECURITY: Sanitize filename to prevent path traversal attacks
            filename = secure_filename(filename)
            
            # SECURITY: Validate filename format for captured videos
            import re
            if not re.fullmatch(r'captured_video_\d{8}_\d{6}\.mp4', filename):
                return jsonify({
                    'error': 'Invalid filename format',
                    'message': 'Captured video filename must match: captured_video_YYYYMMDD_HHMMSS.mp4'
                }), 400
            
            # Get video from data folder
            video_path = DATA_FOLDER / filename
            
            if not video_path.exists():
                return jsonify({
                    'error': 'Video not found',
                    'message': f'Captured video {filename} not found'
                }), 404
            
            # Get optional duration parameter
            duration = request.form.get('duration', type=int)
            
            # Process the captured video
            temp_path = video_path
            cleanup_after = False
            
        else:
            # Standard file upload
            # Validate request
            if 'video' not in request.files:
                return jsonify({
                    'error': 'No video file provided',
                    'message': 'Request must include a video file'
                }), 400
            
            video_file = request.files['video']
            
            if video_file.filename == '':
                return jsonify({
                    'error': 'Empty filename',
                    'message': 'Video file has no filename'
                }), 400
            
            if not allowed_file(video_file.filename):
                return jsonify({
                    'error': 'Invalid file type',
                    'message': f'Allowed formats: {", ".join(ALLOWED_EXTENSIONS)}'
                }), 400
            
            # Get optional duration parameter
            duration = request.form.get('duration', type=int)
            if duration:
                if duration < MIN_CAPTURE_DURATION or duration > MAX_CAPTURE_DURATION:
                    return jsonify({
                        'error': 'Invalid duration',
                        'message': f'Duration must be between {MIN_CAPTURE_DURATION} and {MAX_CAPTURE_DURATION} seconds'
                    }), 400
            
            # Save uploaded file temporarily
            filename = secure_filename(video_file.filename)
            temp_path = UPLOAD_FOLDER / f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{filename}"
            video_file.save(str(temp_path))
            cleanup_after = True
        
        try:
            # Process video using VideoProcessor
            result = video_processor.process_and_analyze(temp_path, duration)
            
            signal_data = result['signal_data']
            analysis = result['analysis']
            reports = result['reports']
            
            # Extract nested values from analysis
            hr_data = analysis.get('heart_rate', {})
            hrv_data = analysis.get('hrv', {})
            resp_data = analysis.get('respiratory', {})
            health_assessment = analysis.get('health_assessment', {})
            classifications = analysis.get('classifications', {})
            capture_info = analysis.get('capture_info', {})
            
            # Helper function to get classification label
            def get_classification_label(classification_dict):
                if not classification_dict:
                    return 'Unknown'
                return classification_dict.get('label', 'Unknown')
            
            # Helper function to get status from classification
            def get_status(classification_dict):
                if not classification_dict:
                    return 'Unknown'
                return 'Normal' if classification_dict.get('in_normal_range', False) else 'Abnormal'
            
            # Prepare API response
            response_data = {
                'success': True,
                'timestamp': datetime.now().isoformat(),
                'analysis': {
                    'health_score': analysis.get('health_score', 0),
                    'grade': health_assessment.get('grade', 'N/A'),
                    'grade_description': health_assessment.get('grade_description', ''),
                    'heart_rate': {
                        'value': hr_data.get('heart_rate_bpm', 0),
                        'unit': 'BPM',
                        'classification': get_classification_label(classifications.get('heart_rate', {})),
                        'range': classifications.get('heart_rate', {}).get('range', ''),
                        'status': get_status(classifications.get('heart_rate', {}))
                    },
                    'hrv': {
                        'sdnn': hrv_data.get('hrv_sdnn', 0),
                        'rmssd': hrv_data.get('hrv_rmssd', 0),
                        'unit': 'ms',
                        'classification': get_classification_label(classifications.get('hrv', {})),
                        'range': classifications.get('hrv', {}).get('range', ''),
                        'status': get_status(classifications.get('hrv', {}))
                    },
                    'respiratory_rate': {
                        'value': resp_data.get('respiratory_rate_bpm', 0),
                        'unit': 'breaths/min',
                        'classification': get_classification_label(classifications.get('respiratory_rate', {})),
                        'range': classifications.get('respiratory_rate', {}).get('range', ''),
                        'status': get_status(classifications.get('respiratory_rate', {}))
                    },
                    'data_quality': {
                        'percentage': capture_info.get('face_detection_rate', 0),
                        'classification': 'Good' if capture_info.get('face_detection_rate', 0) > 80 else 'Fair' if capture_info.get('face_detection_rate', 0) > 50 else 'Poor',
                        'total_frames': signal_data['total_frames'],
                        'face_detected_frames': signal_data['face_detected_frames']
                    }
                },
                'conditions': analysis.get('potential_conditions', []),
                'recommendations': health_assessment.get('recommendations', ''),
                'reports': reports
            }
            
            return jsonify(response_data), 200
            
        finally:
            # Clean up uploaded file (but not captured videos)
            if cleanup_after and temp_path.exists():
                temp_path.unlink()
    
    except ValueError as e:
        return jsonify({
            'error': 'Processing error',
            'message': str(e)
        }), 400
    
    except Exception as e:
        return jsonify({
            'error': 'Internal server error',
            'message': str(e)
        }), 500


@app.route('/api/v1/reports/<filename>', methods=['GET'])
def download_report(filename):
    """Download generated report file - with SSRF protection"""
    try:
        # Security: Sanitize filename to prevent path traversal
        filename = secure_filename(filename)
        
        # Security: Validate filename format to prevent SSRF
        import re
        if not re.fullmatch(r'health_report_\d{8}_\d{6}\.(json|txt)', filename):
            return jsonify({
                'error': 'Invalid filename',
                'message': 'Report filename must match format: health_report_YYYYMMDD_HHMMSS.(json|txt)'
            }), 400
        
        file_path = REPORTS_FOLDER / filename
        
        if not file_path.exists():
            return jsonify({
                'error': 'File not found',
                'message': f'Report file {filename} does not exist'
            }), 404
        
        # Determine mimetype
        mimetype = 'application/json' if filename.endswith('.json') else 'text/plain'
        
        return send_file(
            str(file_path),
            mimetype=mimetype,
            as_attachment=True,
            download_name=filename
        )
    
    except Exception as e:
        return jsonify({
            'error': 'Download error',
            'message': str(e)
        }), 500


@app.route('/api/v1/capture', methods=['POST'])
def capture_video():
    """
    Capture video from webcam for specified duration and save to data folder
    
    Request body (JSON):
        duration: int (optional, default from config, range from config)
        filename: str (optional, auto-generated if not provided)
    
    Returns:
        JSON with capture status and saved file path
    """
    try:
        # Get parameters from request
        data = request.get_json() or {}
        duration = data.get('duration', DEFAULT_CAPTURE_DURATION)
        custom_filename = data.get('filename', None)
        
        # Validate duration
        if duration < MIN_CAPTURE_DURATION or duration > MAX_CAPTURE_DURATION:
            return jsonify({
                'error': 'Invalid duration',
                'message': f'Duration must be between {MIN_CAPTURE_DURATION} and {MAX_CAPTURE_DURATION} seconds'
            }), 400
        
        # Generate filename
        if custom_filename:
            filename = secure_filename(custom_filename)
            if not filename.endswith('.mp4'):
                filename += '.mp4'
        else:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f'captured_video_{timestamp}.mp4'
        
        output_path = DATA_FOLDER / filename
        
        # Check if file already exists
        if output_path.exists():
            return jsonify({
                'error': 'File exists',
                'message': f'File {filename} already exists in data folder'
            }), 409
        
        # Open webcam
        cap = cv2.VideoCapture(CAMERA_INDEX)
        
        if not cap.isOpened():
            # Try fallback camera indices
            for idx in CAMERA_FALLBACK_INDICES:
                cap = cv2.VideoCapture(idx)
                if cap.isOpened():
                    break
        
        if not cap.isOpened():
            return jsonify({
                'error': 'Camera not available',
                'message': 'Could not open webcam. Make sure camera is connected and not in use.'
            }), 500
        
        # Set camera properties from config
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, CAPTURE_WIDTH)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, CAPTURE_HEIGHT)
        cap.set(cv2.CAP_PROP_FPS, CAPTURE_FPS)
        
        # Get actual properties
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        fps = int(cap.get(cv2.CAP_PROP_FPS)) or CAPTURE_FPS
        
        # Define codec and create VideoWriter
        fourcc = cv2.VideoWriter_fourcc(*VIDEO_CODEC)
        out = cv2.VideoWriter(str(output_path), fourcc, fps, (width, height))
        
        if not out.isOpened():
            cap.release()
            return jsonify({
                'error': 'Video writer error',
                'message': 'Could not create video file'
            }), 500
        
        # Capture video
        import time
        start_time = time.time()
        frame_count = 0
        
        try:
            while True:
                elapsed = time.time() - start_time
                
                # Check if duration reached
                if elapsed >= duration:
                    break
                
                ret, frame = cap.read()
                if not ret:
                    break
                
                # Write frame to video file
                out.write(frame)
                frame_count += 1
        
        finally:
            # Release resources
            cap.release()
            out.release()
        
        # Validate capture if enabled
        if not output_path.exists():
            return jsonify({
                'error': 'Capture failed',
                'message': 'Video file was not created'
            }), 500
        
        file_size = output_path.stat().st_size
        
        if file_size < 1024:  # Less than 1KB
            output_path.unlink()  # Delete invalid file
            return jsonify({
                'error': 'Capture failed',
                'message': 'Video file is too small or empty'
            }), 500
        
        # Get file info
        file_size = output_path.stat().st_size
        
        return jsonify({
            'success': True,
            'message': 'Video captured successfully',
            'file': {
                'filename': filename,
                'path': f'data/{filename}',
                'size_bytes': file_size,
                'size_mb': round(file_size / (1024 * 1024), 2),
                'duration_seconds': duration,
                'frames_captured': frame_count,
                'fps': fps,
                'resolution': f'{width}x{height}'
            },
            'timestamp': datetime.now().isoformat()
        }), 200
    
    except Exception as e:
        return jsonify({
            'error': 'Capture error',
            'message': str(e)
        }), 500


@app.errorhandler(413)
def request_entity_too_large(error):
    """Handle file too large error"""
    return jsonify({
        'error': 'File too large',
        'message': f'Maximum file size is {MAX_UPLOAD_SIZE / (1024 * 1024):.0f}MB'
    }), 413


@app.errorhandler(404)
def not_found(error):
    """Handle 404 errors"""
    return jsonify({
        'error': 'Not found',
        'message': 'The requested endpoint does not exist'
    }), 404


@app.errorhandler(500)
def internal_error(error):
    """Handle 500 errors"""
    return jsonify({
        'error': 'Internal server error',
        'message': 'An unexpected error occurred'
    }), 500


if __name__ == '__main__':
    print("=" * 60)
    print("FaceToHealth - Backend API Server")
    print("=" * 60)
    print(f"Version: {API_VERSION}")
    print(f"Starting server on http://{HOST}:{PORT}")
    print(f"API Documentation: http://{HOST}:{PORT}/api/v1/info")
    print("=" * 60)
    print()
    print("SECURITY: Server bound to localhost only (127.0.0.1)")
    print("          Debug mode: DISABLED (required for security)")
    print("=" * 60)
    print()
    
    # Get debug flag from environment, default to False
    debug_mode = os.environ.get("FLASK_DEBUG", "false").lower() == "true"
    if debug_mode:
        print("⚠️  WARNING: Debug mode enabled via FLASK_DEBUG environment variable")
        print("⚠️  This allows arbitrary code execution - USE ONLY IN ISOLATED DEV ENVIRONMENT")
        print("=" * 60)
    
    app.run(
        host=HOST,
        port=PORT,
        debug=debug_mode  # Use environment variable, not hardcoded
    )
