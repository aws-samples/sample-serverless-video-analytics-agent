#!/usr/bin/env python3
"""
End-to-End Test Suite for FaceToHealth API
Tests complete workflow from health check to video analysis
"""

import requests
import json
import time
from pathlib import Path

API_BASE_URL = "http://localhost:8000/api/v1"

class Colors:
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    END = '\033[0m'

def print_step(step_num, description):
    """Print test step header"""
    print(f"\n{Colors.BLUE}{'='*70}")
    print(f"STEP {step_num}: {description}")
    print(f"{'='*70}{Colors.END}")

def print_success(message):
    """Print success message"""
    print(f"{Colors.GREEN}✓ {message}{Colors.END}")

def print_error(message):
    """Print error message"""
    print(f"{Colors.RED}✗ {message}{Colors.END}")

def print_info(message):
    """Print info message"""
    print(f"  {message}")

def check_api_running():
    """Check if API is running"""
    print_step(0, "Pre-flight Check - API Availability")
    try:
        response = requests.get(f"{API_BASE_URL}/health", timeout=2)
        if response.status_code == 200:
            print_success("API is running and accessible")
            return True
        else:
            print_error(f"API returned status code: {response.status_code}")
            return False
    except requests.exceptions.ConnectionError:
        print_error("Cannot connect to API")
        print_info("Please start the API server:")
        print_info("  ./scripts/run_api.sh")
        return False
    except Exception as e:
        print_error(f"Unexpected error: {e}")
        return False

def test_health_check():
    """Step 1: Test health check endpoint"""
    print_step(1, "Health Check Endpoint")
    try:
        response = requests.get(f"{API_BASE_URL}/health", timeout=30)
        data = response.json()
        
        print_info(f"Status Code: {response.status_code}")
        print_info(f"Service: {data.get('service')}")
        print_info(f"Status: {data.get('status')}")
        print_info(f"Version: {data.get('version')}")
        
        if response.status_code == 200 and data.get('status') == 'healthy':
            print_success("Health check passed")
            return True
        else:
            print_error("Health check failed")
            return False
    except Exception as e:
        print_error(f"Health check error: {e}")
        return False

def test_api_info():
    """Step 2: Test API info endpoint"""
    print_step(2, "API Information Endpoint")
    try:
        response = requests.get(f"{API_BASE_URL}/info", timeout=30)
        data = response.json()
        
        print_info(f"Status Code: {response.status_code}")
        print_info(f"Service: {data.get('service')}")
        print_info(f"Version: {data.get('version')}")
        print_info(f"Endpoints: {', '.join(data.get('endpoints', {}).keys())}")
        print_info(f"Supported Formats: {', '.join(data.get('supported_formats', []))}")
        print_info(f"Max File Size: {data.get('max_file_size_mb')} MB")
        
        if response.status_code == 200:
            print_success("API info retrieved successfully")
            return True
        else:
            print_error("Failed to get API info")
            return False
    except Exception as e:
        print_error(f"API info error: {e}")
        return False

def test_video_capture():
    """Step 3: Test video capture from webcam"""
    print_step(3, "Video Capture from Webcam")
    try:
        print_info("Capturing 10-second video from webcam...")
        print_info("(This will take ~10 seconds)")
        
        response = requests.post(
            f"{API_BASE_URL}/capture",
            json={'duration': 10},
            timeout=20
        )
        
        print_info(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            file_info = data.get('file', {})
            
            print_info(f"Filename: {file_info.get('filename')}")
            print_info(f"Duration: {file_info.get('duration_seconds')}s")
            print_info(f"Frames: {file_info.get('frames_captured')}")
            print_info(f"FPS: {file_info.get('fps')}")
            print_info(f"Resolution: {file_info.get('resolution')}")
            print_info(f"Size: {file_info.get('size_mb')} MB")
            
            print_success("Video captured successfully")
            return True, file_info.get('path')
        else:
            error_data = response.json()
            print_error(f"Capture failed: {error_data.get('message', 'Unknown error')}")
            return False, None
    except Exception as e:
        print_error(f"Video capture error: {e}")
        return False, None

def test_video_upload_analysis():
    """Step 4: Test video upload and analysis"""
    print_step(4, "Video Upload and Analysis")
    
    # Check for test video
    test_video = Path("data/test-video.mp4")
    
    if not test_video.exists():
        print_error("Test video not found")
        print_info("Expected location: data/test-video.mp4")
        return False
    
    try:
        print_info(f"Uploading video: {test_video.name}")
        print_info("Analyzing video... (This may take 5-10 seconds)")
        
        with open(test_video, 'rb') as f:
            response = requests.post(
                f"{API_BASE_URL}/analyze",
                files={'video': (test_video.name, f, 'video/mp4')},
                data={'duration': 10},
                timeout=60
            )
        
        print_info(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            analysis = data.get('analysis', {})
            
            # Health Score
            health_score = analysis.get('health_score', {})
            print_info(f"\nHealth Score: {health_score.get('total_score', 'N/A')}/100")
            print_info(f"Grade: {health_score.get('grade', 'N/A')}")
            
            # Heart Rate
            heart_rate = analysis.get('heart_rate', {})
            print_info(f"\nHeart Rate: {heart_rate.get('value', 'N/A')} BPM")
            print_info(f"Classification: {heart_rate.get('classification', 'N/A')}")
            print_info(f"Status: {heart_rate.get('status', 'N/A')}")
            
            # HRV
            hrv = analysis.get('hrv', {})
            print_info(f"\nHRV (RMSSD): {hrv.get('rmssd', 'N/A')} ms")
            print_info(f"Classification: {hrv.get('classification', 'N/A')}")
            
            # Respiratory Rate
            resp = analysis.get('respiratory_rate', {})
            print_info(f"\nRespiratory Rate: {resp.get('value', 'N/A')} breaths/min")
            print_info(f"Classification: {resp.get('classification', 'N/A')}")
            
            # Data Quality
            quality = analysis.get('data_quality', {})
            print_info(f"\nFace Detection: {quality.get('percentage', 'N/A')}%")
            print_info(f"Quality: {quality.get('classification', 'N/A')}")
            
            # Reports
            reports = data.get('reports', {})
            print_info(f"\nReports Generated: {len(reports)} files")
            
            print_success("Video analyzed successfully")
            return True, reports
        else:
            error_data = response.json()
            print_error(f"Analysis failed: {error_data.get('message', 'Unknown error')}")
            return False, None
    except Exception as e:
        print_error(f"Video analysis error: {e}")
        return False, None

def test_report_download(reports):
    """Step 5: Test report download"""
    print_step(5, "Report Download")
    
    if not reports:
        print_error("No reports to download")
        return False
    
    # Check if filenames are available
    text_filename = reports.get('text_filename')
    json_filename = reports.get('json_filename')
    
    if not text_filename or not json_filename:
        print_error("Report filenames not found in response")
        print_info(f"Available keys: {list(reports.keys())}")
        return False
    
    tests_passed = 0
    total_tests = 2
    
    # Test text report download
    print_info(f"\nDownloading text report: {text_filename}")
    try:
        response = requests.get(f"{API_BASE_URL}/reports/{text_filename}", timeout=30)
        if response.status_code == 200:
            print_success(f"Text report downloaded ({len(response.content)} bytes)")
            tests_passed += 1
        else:
            print_error(f"Text report download failed: {response.status_code}")
    except Exception as e:
        print_error(f"Text report download error: {e}")
    
    # Test JSON report download
    print_info(f"\nDownloading JSON report: {json_filename}")
    try:
        response = requests.get(f"{API_BASE_URL}/reports/{json_filename}", timeout=30)
        if response.status_code == 200:
            data = response.json()
            print_success(f"JSON report downloaded and parsed successfully")
            tests_passed += 1
        else:
            print_error(f"JSON report download failed: {response.status_code}")
    except Exception as e:
        print_error(f"JSON report download error: {e}")
    
    print_info(f"\nReport download tests: {tests_passed}/{total_tests} passed")
    return tests_passed == total_tests

def test_error_handling():
    """Step 6: Test error handling"""
    print_step(6, "Error Handling Tests")
    
    tests_passed = 0
    total_tests = 3
    
    # Test 1: Invalid file type
    print_info("\nTest 6.1: Invalid file type")
    try:
        response = requests.post(
            f"{API_BASE_URL}/analyze",
            files={'video': ('test.txt', b'not a video', 'text/plain')}, timeout=30
        )
        if response.status_code == 400:
            print_success("Invalid file type correctly rejected")
            tests_passed += 1
        else:
            print_error("Invalid file type not rejected")
    except Exception as e:
        print_error(f"Error: {e}")
    
    # Test 2: Missing video file
    print_info("\nTest 6.2: Missing video file")
    try:
        response = requests.post(f"{API_BASE_URL}/analyze", timeout=30)
        if response.status_code == 400:
            print_success("Missing video correctly rejected")
            tests_passed += 1
        else:
            print_error("Missing video not rejected")
    except Exception as e:
        print_error(f"Error: {e}")
    
    # Test 3: Invalid duration
    print_info("\nTest 6.3: Invalid capture duration")
    try:
        response = requests.post(
            f"{API_BASE_URL}/capture",
            json={'duration': 100}, timeout=30  # Too long
        )
        if response.status_code == 400:
            print_success("Invalid duration correctly rejected")
            tests_passed += 1
        else:
            print_error("Invalid duration not rejected")
    except Exception as e:
        print_error(f"Error: {e}")
    
    print_info(f"\nError handling tests: {tests_passed}/{total_tests} passed")
    return tests_passed == total_tests

def main():
    """Run all end-to-end tests"""
    print(f"\n{Colors.BLUE}{'='*70}")
    print("FACETOHEALTH API - END-TO-END TEST SUITE")
    print(f"{'='*70}{Colors.END}\n")
    
    # Pre-flight check
    if not check_api_running():
        return
    
    # Track results
    results = []
    
    # Run tests
    results.append(("Health Check", test_health_check()))
    results.append(("API Info", test_api_info()))
    
    # Video capture (optional - requires webcam)
    print_info("\nNote: Video capture test requires webcam access")
    capture_success, captured_path = test_video_capture()
    results.append(("Video Capture", capture_success))
    
    # Video analysis
    analysis_success, reports = test_video_upload_analysis()
    results.append(("Video Analysis", analysis_success))
    
    # Report download
    if analysis_success and reports:
        results.append(("Report Download", test_report_download(reports)))
    else:
        results.append(("Report Download", False))
    
    # Error handling
    results.append(("Error Handling", test_error_handling()))
    
    # Summary
    print(f"\n{Colors.BLUE}{'='*70}")
    print("TEST SUMMARY")
    print(f"{'='*70}{Colors.END}\n")
    
    passed = 0
    failed = 0
    
    for test_name, result in results:
        if result:
            print(f"{Colors.GREEN}✓ PASS{Colors.END} - {test_name}")
            passed += 1
        else:
            print(f"{Colors.RED}✗ FAIL{Colors.END} - {test_name}")
            failed += 1
    
    total = passed + failed
    success_rate = (passed / total * 100) if total > 0 else 0
    
    print(f"\n{Colors.BLUE}{'='*70}")
    print(f"Total: {passed}/{total} passed ({success_rate:.1f}% success rate)")
    print(f"{'='*70}{Colors.END}\n")
    
    if failed == 0:
        print(f"{Colors.GREEN}🎉 ALL TESTS PASSED! API is working perfectly!{Colors.END}\n")
    else:
        print(f"{Colors.YELLOW}⚠️  {failed} test(s) failed. Please review the errors above.{Colors.END}\n")

if __name__ == "__main__":
    main()
