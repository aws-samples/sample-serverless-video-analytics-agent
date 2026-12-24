#!/usr/bin/env python3
"""
Real-time Face Detection Demo
Shows live camera feed with face and forehead ROI detection
Press 'q' to quit, 'c' to capture and analyze
"""

import cv2
import sys
import time
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from face_detector import FaceDetector
from config import CAPTURE_WIDTH, CAPTURE_HEIGHT, CAPTURE_FPS, CAMERA_INDEX

def main():
    print("=" * 60)
    print("FaceToHealth - Real-time Face Detection Demo")
    print("=" * 60)
    print("Controls:")
    print("  'q' - Quit")
    print("  'c' - Capture 15s video and analyze")
    print("  'space' - Pause/Resume")
    print("=" * 60)
    print()
    
    # Initialize face detector
    face_detector = FaceDetector()
    
    # Open webcam
    cap = cv2.VideoCapture(CAMERA_INDEX)
    
    if not cap.isOpened():
        print("Error: Could not open webcam")
        return
    
    # Set camera properties
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, CAPTURE_WIDTH)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, CAPTURE_HEIGHT)
    cap.set(cv2.CAP_PROP_FPS, CAPTURE_FPS)
    
    # Get actual properties
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = int(cap.get(cv2.CAP_PROP_FPS)) or CAPTURE_FPS
    
    print(f"Camera initialized: {width}x{height} @ {fps} FPS")
    print()
    
    # Stats
    frame_count = 0
    face_detected_count = 0
    start_time = time.time()
    paused = False
    
    while True:
        if not paused:
            ret, frame = cap.read()
            
            if not ret:
                print("Error: Failed to read frame")
                break
            
            frame_count += 1
            
            # Detect face
            face_rect = face_detector.detect_face(frame)
            
            # Get forehead ROI
            forehead_roi, forehead_coords = face_detector.get_forehead_roi(frame, face_rect)
            
            # Draw detections
            frame = face_detector.draw_detections(frame, face_rect, forehead_coords)
            
            # Update stats
            if face_rect is not None:
                face_detected_count += 1
            
            # Calculate detection rate
            detection_rate = (face_detected_count / frame_count * 100) if frame_count > 0 else 0
            
            # Calculate FPS
            elapsed = time.time() - start_time
            current_fps = frame_count / elapsed if elapsed > 0 else 0
            
            # Draw stats on frame
            stats_y = 30
            cv2.putText(frame, f"FPS: {current_fps:.1f}", (10, stats_y),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
            
            stats_y += 30
            cv2.putText(frame, f"Frames: {frame_count}", (10, stats_y),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
            
            stats_y += 30
            status_color = (0, 255, 0) if face_rect is not None else (0, 0, 255)
            status_text = "Face Detected" if face_rect is not None else "No Face"
            cv2.putText(frame, status_text, (10, stats_y),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, status_color, 2)
            
            stats_y += 30
            cv2.putText(frame, f"Detection Rate: {detection_rate:.1f}%", (10, stats_y),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
            
            # Draw instructions at bottom
            instructions_y = height - 60
            cv2.putText(frame, "Press 'q' to quit, 'c' to capture & analyze, 'space' to pause",
                       (10, instructions_y), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 0), 1)
            
            # Show forehead ROI mean color if available
            if forehead_roi is not None and forehead_roi.size > 0:
                mean_color = cv2.mean(forehead_roi)[:3]
                instructions_y += 25
                cv2.putText(frame, f"Forehead RGB: ({mean_color[2]:.0f}, {mean_color[1]:.0f}, {mean_color[0]:.0f})",
                           (10, instructions_y), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)
        
        # Display frame
        cv2.imshow('FaceToHealth - Real-time Demo', frame)
        
        # Handle key presses
        key = cv2.waitKey(1) & 0xFF
        
        if key == ord('q'):
            print("\nQuitting...")
            break
        elif key == ord(' '):
            paused = not paused
            print(f"\n{'Paused' if paused else 'Resumed'}")
        elif key == ord('c'):
            print("\nCapturing 15 seconds of video...")
            print("Please stay still and look at the camera...")
            
            # Import requests here to avoid dependency if not used
            import requests
            
            try:
                # Capture video via API
                response = requests.post(
                    'http://localhost:8000/api/v1/capture',
                    json={'duration': 15},
                    timeout=30
                )
                
                if response.status_code == 200:
                    data = response.json()
                    filename = data['file']['filename']
                    print(f"✓ Video captured: {filename}")
                    print(f"  Size: {data['file']['size_mb']} MB")
                    print(f"  Frames: {data['file']['frames_captured']}")
                    
                    # Analyze video
                    print("\nAnalyzing video...")
                    video_path = Path(__file__).parent.parent / 'data' / filename
                    
                    with open(video_path, 'rb') as f:
                        files = {'video': f}
                        analyze_response = requests.post(
                            'http://localhost:8000/api/v1/analyze',
                            files=files,
                            timeout=120
                        )
                    
                    if analyze_response.status_code == 200:
                        result = analyze_response.json()
                        analysis = result['analysis']
                        
                        print("\n" + "=" * 60)
                        print("ANALYSIS RESULTS")
                        print("=" * 60)
                        print(f"Health Score: {analysis['health_score']['total_score']}/100 ({analysis['health_score']['grade']})")
                        print(f"Heart Rate: {analysis['heart_rate']['value']} {analysis['heart_rate']['unit']} ({analysis['heart_rate']['classification']})")
                        print(f"HRV SDNN: {analysis['hrv']['sdnn']} {analysis['hrv']['unit']} ({analysis['hrv']['classification']})")
                        print(f"Respiratory Rate: {analysis['respiratory_rate']['value']} {analysis['respiratory_rate']['unit']} ({analysis['respiratory_rate']['classification']})")
                        print(f"Data Quality: {analysis['data_quality']['percentage']:.1f}% ({analysis['data_quality']['classification']})")
                        print("=" * 60)
                        print(f"\nReports saved:")
                        print(f"  - {result['reports']['text_filename']}")
                        print(f"  - {result['reports']['json_filename']}")
                        print()
                    else:
                        print(f"✗ Analysis failed: {analyze_response.status_code}")
                else:
                    print(f"✗ Capture failed: {response.status_code}")
            
            except requests.exceptions.ConnectionError:
                print("✗ Error: Could not connect to API")
                print("  Make sure the API is running: ./util/run_api.sh")
            except Exception as e:
                print(f"✗ Error: {e}")
            
            print("\nResuming live feed...")
            # Reset timing to avoid FPS spike
            start_time = time.time()
            frame_count = 0
            face_detected_count = 0
        
        # Display frame
        cv2.imshow('FaceToHealth - Real-time Demo', frame)
        
        # Handle key presses
        key = cv2.waitKey(1) & 0xFF

    # Cleanup
    cap.release()
    cv2.destroyAllWindows()
    
    # Print final stats
    elapsed = time.time() - start_time
    print("\n" + "=" * 60)
    print("SESSION SUMMARY")
    print("=" * 60)
    print(f"Total frames: {frame_count}")
    print(f"Face detected: {face_detected_count} frames")
    print(f"Detection rate: {detection_rate:.1f}%")
    print(f"Duration: {elapsed:.1f} seconds")
    print(f"Average FPS: {frame_count / elapsed:.1f}")
    print("=" * 60)


if __name__ == '__main__':
    main()
