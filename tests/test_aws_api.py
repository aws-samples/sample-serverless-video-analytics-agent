#!/usr/bin/env python3
"""
Test script for deployed AWS API
Tests video upload and analysis
"""

import os
import requests
import json
import time
from pathlib import Path

# API Configuration
API_ENDPOINT = os.environ.get("API_ENDPOINT", "https://<api-id>.execute-api.<region>.amazonaws.com").rstrip("/") + "/api/v1"

# Load API key
with open('API_KEY.txt', 'r') as f:
    API_KEY = f.read().strip()

headers = {
    'x-api-key': API_KEY
}

def test_health_check():
    """Test health check endpoint"""
    print("\n" + "="*60)
    print("TEST 1: Health Check")
    print("="*60)
    
    try:
        response = requests.get(f"{API_ENDPOINT}/health", headers=headers, timeout=30)
        print(f"Status Code: {response.status_code}")
        print(f"Response: {json.dumps(response.json(), indent=2)}")
        return response.status_code == 200
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

def test_api_info():
    """Test API info endpoint"""
    print("\n" + "="*60)
    print("TEST 2: API Info")
    print("="*60)
    
    try:
        response = requests.get(f"{API_ENDPOINT}/info", headers=headers, timeout=30)
        print(f"Status Code: {response.status_code}")
        print(f"Response: {json.dumps(response.json(), indent=2)}")
        return response.status_code == 200
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

def test_video_analysis(video_path):
    """Test video analysis endpoint"""
    print("\n" + "="*60)
    print(f"TEST 3: Video Analysis - {video_path}")
    print("="*60)
    
    try:
        # Check if video exists
        if not Path(video_path).exists():
            print(f"❌ Video file not found: {video_path}")
            return False
        
        # Get file size
        file_size = Path(video_path).stat().st_size
        print(f"Video size: {file_size / 1024 / 1024:.2f} MB")
        
        # Upload video
        print("Uploading video...")
        start_time = time.time()
        
        with open(video_path, 'rb') as video_file:
            files = {'video': video_file}
            response = requests.post(
                f"{API_ENDPOINT}/analyze",
                headers=headers,
                files=files,
                timeout=120  # 2 minute timeout
            )
        
        elapsed_time = time.time() - start_time
        print(f"Upload + Analysis time: {elapsed_time:.2f} seconds")
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            print("\n✅ Analysis Results:")
            print(json.dumps(result, indent=2))
            
            # Extract key metrics
            if 'analysis' in result:
                analysis = result['analysis']
                
                print("\n" + "-"*60)
                print("KEY METRICS:")
                print("-"*60)
                
                if 'heart_rate' in analysis:
                    hr = analysis['heart_rate']
                    print(f"Heart Rate: {hr.get('value')} {hr.get('unit')} - {hr.get('status')}")
                
                if 'hrv' in analysis:
                    hrv = analysis['hrv']
                    print(f"HRV RMSSD: {hrv.get('rmssd')} {hrv.get('unit')}")
                    print(f"HRV SDNN: {hrv.get('sdnn')} {hrv.get('unit')}")
                
                if 'respiratory_rate' in analysis:
                    rr = analysis['respiratory_rate']
                    print(f"Respiratory Rate: {rr.get('value')} {rr.get('unit')} - {rr.get('status')}")
                
                if 'health_score' in analysis:
                    hs = analysis['health_score']
                    print(f"\nHealth Score: {hs.get('total_score')}/100 - {hs.get('grade')}")
                
                if 'data_quality' in analysis:
                    dq = analysis['data_quality']
                    print(f"Data Quality: {dq.get('percentage')}% - {dq.get('classification')}")
            
            return True
        else:
            print(f"❌ Error Response: {response.text}")
            return False
            
    except requests.exceptions.Timeout:
        print("❌ Request timed out (>120 seconds)")
        return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

def test_unauthorized_access():
    """Test API without authentication"""
    print("\n" + "="*60)
    print("TEST 4: Unauthorized Access (should fail)")
    print("="*60)
    
    try:
        response = requests.get(f"{API_ENDPOINT}/health", timeout=30)  # No API key
        print(f"Status Code: {response.status_code}")
        print(f"Response: {response.text}")
        
        if response.status_code == 401:
            print("✅ Correctly rejected unauthorized request")
            return True
        else:
            print("❌ Should have returned 401")
            return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

def main():
    """Run all tests"""
    print("\n" + "="*60)
    print("AWS API DEPLOYMENT TEST")
    print("="*60)
    print(f"API Endpoint: {API_ENDPOINT}")
    print(f"API Key: {API_KEY[:20]}...")
    
    results = []
    
    # Test 1: Health Check
    results.append(("Health Check", test_health_check()))
    
    # Test 2: API Info
    results.append(("API Info", test_api_info()))
    
    # Test 3: Unauthorized Access
    results.append(("Unauthorized Access", test_unauthorized_access()))
    
    # Test 4: Video Analysis
    test_video = "data/test-video.mp4"
    results.append(("Video Analysis", test_video_analysis(test_video)))
    
    # Summary
    print("\n" + "="*60)
    print("TEST SUMMARY")
    print("="*60)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status} - {test_name}")
    
    print(f"\nTotal: {passed}/{total} tests passed ({passed/total*100:.1f}%)")
    
    if passed == total:
        print("\n🎉 All tests passed! API is working correctly.")
    else:
        print(f"\n⚠️  {total - passed} test(s) failed.")

if __name__ == "__main__":
    main()
