#!/usr/bin/env python3
"""
Test script for FaceToHealth API deployed on AWS Lambda
Tests all endpoints to validate deployment
"""

import os
import requests
import json
import sys
from pathlib import Path

# API Configuration
API_BASE_URL = os.environ.get("API_ENDPOINT", "https://<api-id>.execute-api.<region>.amazonaws.com").rstrip("/")
API_VERSION = "v1"
API_ENDPOINT = f"{API_BASE_URL}/api/{API_VERSION}"

# Load API key from file
API_KEY_FILE = Path(__file__).parent.parent / "API_KEY.txt"
API_KEY = None
if API_KEY_FILE.exists():
    API_KEY = API_KEY_FILE.read_text().strip()
    print(f"✓ Using API key from {API_KEY_FILE}")
else:
    print(f"⚠ Warning: API_KEY.txt not found. Tests may fail if authentication is required.")

# Headers with API key
HEADERS = {}
if API_KEY:
    HEADERS['x-api-key'] = API_KEY

# Colors for output
GREEN = '\033[92m'
RED = '\033[91m'
YELLOW = '\033[93m'
BLUE = '\033[94m'
RESET = '\033[0m'


def print_test(name):
    """Print test name"""
    print(f"\n{BLUE}{'='*60}{RESET}")
    print(f"{BLUE}TEST: {name}{RESET}")
    print(f"{BLUE}{'='*60}{RESET}")


def print_success(message):
    """Print success message"""
    print(f"{GREEN}✓ {message}{RESET}")


def print_error(message):
    """Print error message"""
    print(f"{RED}✗ {message}{RESET}")


def print_info(message):
    """Print info message"""
    print(f"{YELLOW}ℹ {message}{RESET}")


def test_health_check():
    """Test health check endpoint"""
    print_test("Health Check Endpoint")
    
    try:
        url = f"{API_ENDPOINT}/health"
        print_info(f"GET {url}")
        
        response = requests.get(url, headers=HEADERS, timeout=10)
        
        print(f"Status Code: {response.status_code}")
        print(f"Response: {json.dumps(response.json(), indent=2)}")
        
        if response.status_code == 200:
            data = response.json()
            if data.get('status') == 'healthy':
                print_success("Health check passed")
                return True
            else:
                print_error("Health check returned unexpected status")
                return False
        else:
            print_error(f"Health check failed with status {response.status_code}")
            return False
    
    except Exception as e:
        print_error(f"Health check failed: {str(e)}")
        return False


def test_api_info():
    """Test API info endpoint"""
    print_test("API Info Endpoint")
    
    try:
        url = f"{API_ENDPOINT}/info"
        print_info(f"GET {url}")
        
        response = requests.get(url, headers=HEADERS, timeout=10)
        
        print(f"Status Code: {response.status_code}")
        print(f"Response: {json.dumps(response.json(), indent=2)}")
        
        if response.status_code == 200:
            data = response.json()
            required_fields = ['service', 'version', 'endpoints', 'supported_formats']
            
            if all(field in data for field in required_fields):
                print_success("API info endpoint passed")
                print_info(f"Service: {data['service']}")
                print_info(f"Version: {data['version']}")
                print_info(f"Supported formats: {', '.join(data['supported_formats'])}")
                return True
            else:
                print_error("API info missing required fields")
                return False
        else:
            print_error(f"API info failed with status {response.status_code}")
            return False
    
    except Exception as e:
        print_error(f"API info failed: {str(e)}")
        return False


def test_analyze_video():
    """Test video analysis endpoint"""
    print_test("Video Analysis Endpoint")
    
    # Check if test video exists
    test_video_path = Path(__file__).parent.parent / "data" / "test-video.mp4"
    
    if not test_video_path.exists():
        print_info(f"Test video not found at {test_video_path}")
        print_info("Skipping video analysis test")
        print_info("To test video analysis:")
        print_info("  1. Place a test video at: data/test-video.mp4")
        print_info("  2. Run this script again")
        return None
    
    try:
        url = f"{API_ENDPOINT}/analyze"
        print_info(f"POST {url}")
        print_info(f"Uploading: {test_video_path.name} ({test_video_path.stat().st_size / 1024 / 1024:.2f} MB)")
        
        with open(test_video_path, 'rb') as video_file:
            files = {'video': (test_video_path.name, video_file, 'video/mp4')}
            
            print_info("Processing video... (this may take 30-60 seconds)")
            response = requests.post(url, files=files, headers=HEADERS, timeout=120)
        
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print(f"Response: {json.dumps(data, indent=2)}")
            
            if data.get('success'):
                print_success("Video analysis passed")
                
                analysis = data.get('analysis', {})
                print_info(f"Health Score: {analysis.get('health_score', 'N/A')}")
                print_info(f"Heart Rate: {analysis.get('heart_rate', {}).get('value', 'N/A')} BPM")
                print_info(f"HRV SDNN: {analysis.get('hrv', {}).get('sdnn', 'N/A')} ms")
                print_info(f"Respiratory Rate: {analysis.get('respiratory_rate', {}).get('value', 'N/A')} breaths/min")
                
                return True
            else:
                print_error("Video analysis returned success=false")
                return False
        else:
            print_error(f"Video analysis failed with status {response.status_code}")
            print(f"Response: {response.text}")
            return False
    
    except Exception as e:
        print_error(f"Video analysis failed: {str(e)}")
        return False


def test_invalid_endpoint():
    """Test invalid endpoint returns 404"""
    print_test("Invalid Endpoint (404 Test)")
    
    try:
        url = f"{API_ENDPOINT}/invalid-endpoint"
        print_info(f"GET {url}")
        
        response = requests.get(url, headers=HEADERS, timeout=10)
        
        print(f"Status Code: {response.status_code}")
        print(f"Response: {json.dumps(response.json(), indent=2)}")
        
        if response.status_code == 404:
            print_success("404 handling works correctly")
            return True
        else:
            print_error(f"Expected 404, got {response.status_code}")
            return False
    
    except Exception as e:
        print_error(f"404 test failed: {str(e)}")
        return False


def main():
    """Run all tests"""
    print(f"\n{BLUE}{'='*60}{RESET}")
    print(f"{BLUE}FaceToHealth API - Deployment Test Suite{RESET}")
    print(f"{BLUE}{'='*60}{RESET}")
    print(f"API Endpoint: {API_ENDPOINT}")
    print(f"Region: us-east-1")
    print(f"Account: {YOUR_ACCOUNT_ID}")
    
    results = {
        'Health Check': test_health_check(),
        'API Info': test_api_info(),
        'Invalid Endpoint (404)': test_invalid_endpoint(),
        'Video Analysis': test_analyze_video()
    }
    
    # Summary
    print(f"\n{BLUE}{'='*60}{RESET}")
    print(f"{BLUE}TEST SUMMARY{RESET}")
    print(f"{BLUE}{'='*60}{RESET}")
    
    passed = sum(1 for v in results.values() if v is True)
    failed = sum(1 for v in results.values() if v is False)
    skipped = sum(1 for v in results.values() if v is None)
    total = len(results)
    
    for test_name, result in results.items():
        if result is True:
            print(f"{GREEN}✓ {test_name}{RESET}")
        elif result is False:
            print(f"{RED}✗ {test_name}{RESET}")
        else:
            print(f"{YELLOW}⊘ {test_name} (skipped){RESET}")
    
    print(f"\n{BLUE}Results: {passed} passed, {failed} failed, {skipped} skipped out of {total} tests{RESET}")
    
    if failed > 0:
        print(f"\n{RED}Some tests failed!{RESET}")
        sys.exit(1)
    else:
        print(f"\n{GREEN}All tests passed!{RESET}")
        sys.exit(0)


if __name__ == '__main__':
    main()
