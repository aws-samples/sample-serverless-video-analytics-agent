"""
API Configuration
Backend API specific settings
"""

import os

# API Settings
API_VERSION = "1.1.0"
DEBUG = False  # SECURITY: Never enable debug in production - allows arbitrary code execution

# Server Settings - Bind to localhost only for security
HOST = '127.0.0.1'  # Changed from 0.0.0.0 to localhost only
PORT = 8000

# File Upload Settings
MAX_UPLOAD_SIZE = 100 * 1024 * 1024  # 100MB
ALLOWED_EXTENSIONS = ['mp4', 'avi', 'mov', 'mkv']

# Capture Settings
MIN_CAPTURE_DURATION = 10
MAX_CAPTURE_DURATION = 60
DEFAULT_CAPTURE_DURATION = 15

# Video Quality
CAPTURE_WIDTH = 640
CAPTURE_HEIGHT = 480
CAPTURE_FPS = 30
VIDEO_CODEC = 'mp4v'

# Camera Settings
CAMERA_INDEX = 0
CAMERA_FALLBACK_INDICES = [1, -1]

# Paths (relative to api folder)
UPLOADS_DIR = 'uploads'
REPORTS_DIR = 'reports'
DATA_DIR = 'data'

# Processing Settings
MIN_SAMPLES_REQUIRED = 30
OPTIMAL_SAMPLES = 200

# Analysis Parameters
HEART_RATE_RANGE = (45, 210)  # BPM
RESPIRATORY_RATE_RANGE = (6, 30)  # breaths/min
MIN_FACE_DETECTION_RATE = 50  # percentage
