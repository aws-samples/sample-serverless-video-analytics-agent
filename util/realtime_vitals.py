#!/usr/bin/env python3
"""
Real-time Vitals Monitoring
Shows live camera feed with continuous vital signs calculation
"""

import cv2
import sys
import time
import numpy as np
from pathlib import Path
from collections import deque
from scipy import signal as scipy_signal

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from face_detector import FaceDetector
from vitals_analytics import VitalsAnalytics
from config import CAPTURE_WIDTH, CAPTURE_HEIGHT, CAPTURE_FPS, CAMERA_INDEX


class RealtimeVitalsMonitor:
    def __init__(self, window_seconds=10, min_frames=150):
        """
        Initialize real-time vitals monitor
        
        Args:
            window_seconds: Rolling window size in seconds
            min_frames: Minimum frames needed for analysis
        """
        self.face_detector = FaceDetector()
        self.vitals_analyzer = VitalsAnalytics()
        
        # Set FPS for vitals analyzer
        self.vitals_analyzer.fps = 30  # Will be updated with actual FPS
        
        self.window_seconds = window_seconds
        self.min_frames = min_frames
        
        # Rolling buffers
        self.rgb_buffer = deque(maxlen=window_seconds * 30)  # Assume 30 FPS
        self.timestamps = deque(maxlen=window_seconds * 30)
        
        # Signal processing buffers for visualization
        self.raw_signal = deque(maxlen=300)  # Last 10 seconds at 30 FPS
        self.filtered_signal = deque(maxlen=300)
        self.peaks = []  # Store peak indices
        
        # Signal quality metrics
        self.signal_quality = 0.0  # 0-100%
        self.confidence_score = 0.0  # 0-100%
        
        # Current vitals
        self.heart_rate = None
        self.hrv_sdnn = None
        self.respiratory_rate = None
        self.last_update = None
        self.update_interval = 2.0  # Update vitals every 2 seconds
        
        # Stats
        self.total_frames = 0
        self.face_detected_frames = 0
        
    def add_frame(self, frame, timestamp):
        """Add frame to rolling buffer and extract RGB signal"""
        face_rect = self.face_detector.detect_face(frame)
        
        self.total_frames += 1
        
        if face_rect is not None:
            self.face_detected_frames += 1
            
            # Get forehead ROI
            forehead_roi, forehead_coords = self.face_detector.get_forehead_roi(frame, face_rect)
            
            if forehead_roi is not None and forehead_roi.size > 0:
                # Calculate mean RGB
                mean_rgb = cv2.mean(forehead_roi)[:3]
                
                # Add to buffer
                self.rgb_buffer.append(mean_rgb)
                self.timestamps.append(timestamp)
            
            return face_rect, forehead_coords
        
        return None, None
    
    def should_update(self):
        """Check if enough time has passed to update vitals"""
        if self.last_update is None:
            return len(self.rgb_buffer) >= self.min_frames
        
        return (time.time() - self.last_update) >= self.update_interval and \
               len(self.rgb_buffer) >= self.min_frames
    
    def calculate_vitals(self, fps):
        """Calculate vitals from current buffer"""
        if len(self.rgb_buffer) < self.min_frames:
            return False
        
        try:
            # Update FPS in analyzer
            self.vitals_analyzer.fps = fps
            
            # Convert buffer to numpy array
            rgb_signals = np.array(list(self.rgb_buffer))
            
            # Extract channels
            red_signal = rgb_signals[:, 2]
            green_signal = rgb_signals[:, 1]
            blue_signal = rgb_signals[:, 0]
            
            # Store raw signal for visualization
            self.raw_signal = deque(green_signal, maxlen=300)
            
            # Apply filtering (same as in vitals_analytics)
            from scipy import signal as scipy_signal
            
            # Detrend
            detrended = scipy_signal.detrend(green_signal)
            
            # Bandpass filter (0.7-4 Hz for heart rate)
            nyquist = fps / 2
            low = 0.7 / nyquist
            high = 4.0 / nyquist
            b, a = scipy_signal.butter(3, [low, high], btype='band')
            filtered = scipy_signal.filtfilt(b, a, detrended)
            
            # Store filtered signal for visualization
            self.filtered_signal = deque(filtered, maxlen=300)
            
            # Find peaks for visualization
            peaks, properties = scipy_signal.find_peaks(filtered, distance=fps*0.5, prominence=0.1)
            self.peaks = peaks.tolist()
            
            # Calculate signal quality and confidence
            self.calculate_signal_quality(filtered, peaks, fps)
            
            # Calculate vitals (methods only take signal, not fps)
            hr_result = self.vitals_analyzer.calculate_heart_rate(green_signal)
            hrv_result = self.vitals_analyzer.calculate_hrv(green_signal)
            resp_result = self.vitals_analyzer.calculate_respiratory_rate(green_signal)
            
            # Update current values
            self.heart_rate = hr_result.get('heart_rate_bpm')
            self.hrv_sdnn = hrv_result.get('hrv_sdnn')
            self.respiratory_rate = resp_result.get('respiratory_rate_bpm')
            self.last_update = time.time()
            
            return True
        
        except Exception as e:
            print(f"Error calculating vitals: {e}")
            return False
    
    def calculate_signal_quality(self, filtered_signal, peaks, fps):
        """Calculate signal quality and confidence score"""
        try:
            # 1. SNR (Signal-to-Noise Ratio)
            signal_power = np.var(filtered_signal)
            noise_estimate = np.var(np.diff(filtered_signal))
            snr = 10 * np.log10(signal_power / (noise_estimate + 1e-10)) if noise_estimate > 0 else 0
            snr_score = min(100, max(0, (snr + 10) * 5))  # Normalize to 0-100
            
            # 2. Peak regularity (HRV consistency)
            if len(peaks) > 2:
                peak_intervals = np.diff(peaks)
                interval_std = np.std(peak_intervals)
                interval_mean = np.mean(peak_intervals)
                regularity = 1 - min(1, interval_std / (interval_mean + 1e-10))
                regularity_score = regularity * 100
            else:
                regularity_score = 0
            
            # 3. Detection rate
            detection_rate = self.get_detection_rate()
            
            # 4. Peak count (should have reasonable number of peaks)
            expected_peaks = len(filtered_signal) / fps * 1.5  # ~1.5 Hz average
            peak_count_score = min(100, (len(peaks) / expected_peaks) * 100) if expected_peaks > 0 else 0
            
            # Combined signal quality (weighted average)
            self.signal_quality = (
                snr_score * 0.3 +
                regularity_score * 0.3 +
                detection_rate * 0.2 +
                peak_count_score * 0.2
            )
            
            # Confidence score (how confident we are in the vitals)
            if self.signal_quality > 80:
                self.confidence_score = 95 + (self.signal_quality - 80) * 0.25
            elif self.signal_quality > 60:
                self.confidence_score = 75 + (self.signal_quality - 60)
            elif self.signal_quality > 40:
                self.confidence_score = 50 + (self.signal_quality - 40) * 1.25
            else:
                self.confidence_score = self.signal_quality * 1.25
            
            self.confidence_score = min(100, max(0, self.confidence_score))
            
        except Exception as e:
            self.signal_quality = 0
            self.confidence_score = 0
    
    def get_detection_rate(self):
        """Get face detection rate"""
        if self.total_frames == 0:
            return 0.0
        return (self.face_detected_frames / self.total_frames) * 100


def draw_signal_plot(frame, monitor):
    """Draw real-time signal plots at the bottom"""
    if len(monitor.raw_signal) < 10:
        return frame
    
    height, width = frame.shape[:2]
    
    # Bottom panel dimensions
    panel_height = 120
    panel_y = height - panel_height - 5
    panel_x = 5
    panel_width = width - 10
    
    # Create semi-transparent background
    overlay = frame.copy()
    cv2.rectangle(overlay, (panel_x, panel_y), (panel_x + panel_width, panel_y + panel_height), (0, 0, 0), -1)
    cv2.addWeighted(overlay, 0.75, frame, 0.25, 0, frame)
    
    # Draw border
    cv2.rectangle(frame, (panel_x, panel_y), (panel_x + panel_width, panel_y + panel_height), (100, 100, 100), 1)
    
    # Title
    cv2.putText(frame, "PPG SIGNAL", (panel_x + 8, panel_y + 15),
               cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 255), 1)
    
    # Convert signals to numpy arrays
    raw = np.array(list(monitor.raw_signal))
    filtered = np.array(list(monitor.filtered_signal)) if len(monitor.filtered_signal) > 0 else raw
    
    # Plot dimensions
    plot_x = panel_x + 8
    plot_y = panel_y + 25
    plot_width = panel_width - 200  # Leave space for quality bars on right
    plot_height = 70
    
    # Normalize raw signal
    raw_normalized = raw - np.min(raw)
    if np.max(raw_normalized) > 0:
        raw_normalized = raw_normalized / np.max(raw_normalized)
    raw_y = plot_y + plot_height // 2 - (raw_normalized * (plot_height // 3)).astype(int)
    
    # Normalize filtered signal
    filtered_normalized = filtered - np.min(filtered)
    if np.max(filtered_normalized) > 0:
        filtered_normalized = filtered_normalized / np.max(filtered_normalized)
    filtered_y = plot_y + plot_height // 2 + 10 - (filtered_normalized * (plot_height // 3)).astype(int)
    
    # X coordinates
    x_coords = np.linspace(plot_x, plot_x + plot_width, len(raw)).astype(int)
    
    # Draw grid lines
    for i in range(4):
        y = plot_y + i * (plot_height // 3)
        cv2.line(frame, (plot_x, y), (plot_x + plot_width, y), (50, 50, 50), 1)
    
    # Draw raw signal (gray)
    for i in range(len(raw) - 1):
        cv2.line(frame, (x_coords[i], raw_y[i]), (x_coords[i+1], raw_y[i+1]), (150, 150, 150), 1)
    
    # Draw filtered signal (green)
    for i in range(len(filtered) - 1):
        cv2.line(frame, (x_coords[i], filtered_y[i]), (x_coords[i+1], filtered_y[i+1]), (0, 255, 0), 2)
    
    # Draw peaks (red circles)
    for peak_idx in monitor.peaks:
        if peak_idx < len(x_coords):
            cv2.circle(frame, (x_coords[peak_idx], filtered_y[peak_idx]), 3, (0, 0, 255), -1)
    
    # Legend at bottom of plot
    legend_y = plot_y + plot_height + 8
    cv2.line(frame, (plot_x, legend_y), (plot_x + 20, legend_y), (150, 150, 150), 1)
    cv2.putText(frame, "Raw", (plot_x + 24, legend_y + 4),
               cv2.FONT_HERSHEY_SIMPLEX, 0.3, (150, 150, 150), 1)
    
    cv2.line(frame, (plot_x + 60, legend_y), (plot_x + 80, legend_y), (0, 255, 0), 2)
    cv2.putText(frame, "Filtered", (plot_x + 84, legend_y + 4),
               cv2.FONT_HERSHEY_SIMPLEX, 0.3, (0, 255, 0), 1)
    
    cv2.circle(frame, (plot_x + 140, legend_y), 2, (0, 0, 255), -1)
    cv2.putText(frame, "Beats", (plot_x + 148, legend_y + 4),
               cv2.FONT_HERSHEY_SIMPLEX, 0.3, (0, 0, 255), 1)
    
    # Quality and Confidence bars on the right side of signal
    bars_x = plot_x + plot_width + 15
    bars_width = 150
    
    # Signal Quality
    quality_y = plot_y + 10
    cv2.putText(frame, "SIGNAL QUALITY", (bars_x, quality_y),
               cv2.FONT_HERSHEY_SIMPLEX, 0.35, (255, 255, 255), 1)
    
    quality_y += 12
    quality_pct = monitor.signal_quality
    quality_color = (0, 255, 0) if quality_pct > 70 else (0, 165, 255) if quality_pct > 40 else (0, 0, 255)
    
    # Thin quality bar
    bar_width = int(bars_width * quality_pct / 100)
    cv2.rectangle(frame, (bars_x, quality_y), (bars_x + bars_width, quality_y + 8), (50, 50, 50), -1)
    cv2.rectangle(frame, (bars_x, quality_y), (bars_x + bar_width, quality_y + 8), quality_color, -1)
    cv2.putText(frame, f"{quality_pct:.0f}%", (bars_x + bars_width + 5, quality_y + 7),
               cv2.FONT_HERSHEY_SIMPLEX, 0.3, (255, 255, 255), 1)
    
    # Confidence Score
    conf_y = quality_y + 20
    cv2.putText(frame, "CONFIDENCE", (bars_x, conf_y),
               cv2.FONT_HERSHEY_SIMPLEX, 0.35, (255, 255, 255), 1)
    
    conf_y += 12
    confidence_pct = monitor.confidence_score
    confidence_color = (0, 255, 0) if confidence_pct > 80 else (0, 165, 255) if confidence_pct > 60 else (0, 0, 255)
    
    # Thin confidence bar
    bar_width = int(bars_width * confidence_pct / 100)
    cv2.rectangle(frame, (bars_x, conf_y), (bars_x + bars_width, conf_y + 8), (50, 50, 50), -1)
    cv2.rectangle(frame, (bars_x, conf_y), (bars_x + bar_width, conf_y + 8), confidence_color, -1)
    cv2.putText(frame, f"{confidence_pct:.0f}%", (bars_x + bars_width + 5, conf_y + 7),
               cv2.FONT_HERSHEY_SIMPLEX, 0.3, (255, 255, 255), 1)
    
    # Status remark
    conf_y += 15
    if confidence_pct > 80:
        remark = "Excellent"
        remark_color = (0, 255, 0)
    elif confidence_pct > 60:
        remark = "Good"
        remark_color = (0, 255, 0)
    elif confidence_pct > 40:
        remark = "Fair"
        remark_color = (0, 165, 255)
    else:
        remark = "Poor"
        remark_color = (0, 0, 255)
    
    cv2.putText(frame, f"Status: {remark}", (bars_x, conf_y),
               cv2.FONT_HERSHEY_SIMPLEX, 0.3, remark_color, 1)
    
    return frame


def draw_vitals_panel(frame, monitor, fps, paused=False):
    """Draw vitals information panel on frame"""
    height, width = frame.shape[:2]
    
    # Create semi-transparent overlay for panel
    overlay = frame.copy()
    panel_height = 200
    cv2.rectangle(overlay, (0, 0), (width, panel_height), (0, 0, 0), -1)
    cv2.addWeighted(overlay, 0.6, frame, 0.4, 0, frame)
    
    # Title
    cv2.putText(frame, "REAL-TIME VITALS", (10, 20),
               cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
    
    # Status
    status_text = "PAUSED" if paused else "LIVE"
    status_color = (0, 165, 255) if paused else (0, 255, 0)
    cv2.putText(frame, status_text, (width - 380, 20),
               cv2.FONT_HERSHEY_SIMPLEX, 0.4, status_color, 1)
    
    # Vitals display
    y_pos = 40
    
    # Heart Rate with healthy range
    hr_healthy = "60-100 BPM"
    if monitor.heart_rate is not None:
        hr_text = f"HR: {monitor.heart_rate:.1f} BPM"
        hr_in_range = 60 <= monitor.heart_rate <= 100
        hr_color = (0, 255, 0) if hr_in_range else (0, 165, 255)
        hr_remark = "Normal" if hr_in_range else "Abnormal"
        cv2.putText(frame, hr_text, (10, y_pos),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.45, hr_color, 1)
        cv2.putText(frame, f"Range: {hr_healthy} | {hr_remark}", (10, y_pos + 14),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.32, (200, 200, 200), 1)
    else:
        cv2.putText(frame, "HR: Calculating...", (10, y_pos),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.45, (128, 128, 128), 1)
    
    y_pos += 36
    
    # HRV with healthy range
    hrv_healthy = ">50 ms"
    if monitor.hrv_sdnn is not None:
        hrv_text = f"HRV: {monitor.hrv_sdnn:.1f} ms"
        hrv_in_range = monitor.hrv_sdnn > 50
        hrv_color = (0, 255, 0) if hrv_in_range else (0, 165, 255)
        hrv_remark = "Good" if hrv_in_range else "Low"
        cv2.putText(frame, hrv_text, (10, y_pos),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.45, hrv_color, 1)
        cv2.putText(frame, f"Healthy: {hrv_healthy} | {hrv_remark}", (10, y_pos + 14),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.32, (200, 200, 200), 1)
    else:
        cv2.putText(frame, "HRV: Calculating...", (10, y_pos),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.45, (128, 128, 128), 1)
    
    y_pos += 36
    
    # Respiratory Rate with healthy range
    rr_healthy = "12-20 /min"
    if monitor.respiratory_rate is not None:
        rr_text = f"RR: {monitor.respiratory_rate:.1f} /min"
        rr_in_range = 12 <= monitor.respiratory_rate <= 20
        rr_color = (0, 255, 0) if rr_in_range else (0, 165, 255)
        rr_remark = "Normal" if rr_in_range else "Abnormal"
        cv2.putText(frame, rr_text, (10, y_pos),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.45, rr_color, 1)
        cv2.putText(frame, f"Range: {rr_healthy} | {rr_remark}", (10, y_pos + 14),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.32, (200, 200, 200), 1)
    else:
        cv2.putText(frame, "RR: Calculating...", (10, y_pos),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.45, (128, 128, 128), 1)
    
    y_pos += 36
    
    # Confidence Score
    cv2.putText(frame, f"Confidence: {monitor.confidence_score:.0f}%", (10, y_pos),
               cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1)
    
    # Confidence bar
    bar_width = int(200 * monitor.confidence_score / 100)
    confidence_color = (0, 255, 0) if monitor.confidence_score > 80 else (0, 165, 255) if monitor.confidence_score > 60 else (0, 0, 255)
    cv2.rectangle(frame, (10, y_pos + 10), (210, y_pos + 25), (50, 50, 50), -1)
    cv2.rectangle(frame, (10, y_pos + 10), (10 + bar_width, y_pos + 25), confidence_color, -1)
    
    # Confidence remark
    if monitor.confidence_score > 80:
        conf_remark = "Excellent"
    elif monitor.confidence_score > 60:
        conf_remark = "Good"
    elif monitor.confidence_score > 40:
        conf_remark = "Fair"
    else:
        conf_remark = "Poor"
    cv2.putText(frame, conf_remark, (220, y_pos + 22),
               cv2.FONT_HERSHEY_SIMPLEX, 0.5, confidence_color, 2)
    
    y_pos += 35
    
    # Buffer status
    buffer_pct = (len(monitor.rgb_buffer) / monitor.rgb_buffer.maxlen) * 100
    buffer_text = f"Buffer: {len(monitor.rgb_buffer)}/{monitor.rgb_buffer.maxlen} frames ({buffer_pct:.0f}%)"
    cv2.putText(frame, buffer_text, (10, y_pos),
               cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
    
    # Detection rate
    detection_rate = monitor.get_detection_rate()
    detection_text = f"Detection: {detection_rate:.1f}%"
    detection_color = (0, 255, 0) if detection_rate > 80 else (0, 165, 255) if detection_rate > 50 else (0, 0, 255)
    cv2.putText(frame, detection_text, (width - 200, y_pos),
               cv2.FONT_HERSHEY_SIMPLEX, 0.6, detection_color, 1)
    
    # FPS
    fps_text = f"FPS: {fps:.1f}"
    cv2.putText(frame, fps_text, (width - 200, y_pos + 25),
               cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
    
    # Instructions at bottom
    instructions_y = height - 40
    cv2.putText(frame, "Controls: 'q' = Quit  |  'space' = Pause/Resume  |  'r' = Reset Buffer",
               (10, instructions_y), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 0), 1)
    
    return frame


def main():
    print("=" * 70)
    print("FaceToHealth - Real-time Vitals Monitor")
    print("=" * 70)
    print("This demo continuously calculates vitals from a rolling window")
    print(f"Window size: 10 seconds")
    print(f"Update interval: 2 seconds")
    print()
    print("Controls:")
    print("  'q' - Quit")
    print("  'space' - Pause/Resume")
    print("  'r' - Reset buffer")
    print("=" * 70)
    print()
    
    # Initialize monitor
    monitor = RealtimeVitalsMonitor(window_seconds=10, min_frames=150)
    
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
    print("Collecting initial frames...")
    print()
    
    # Timing
    start_time = time.time()
    frame_count = 0
    fps_update_time = start_time
    current_fps = fps
    paused = False
    
    while True:
        if not paused:
            ret, frame = cap.read()
            
            if not ret:
                print("Error: Failed to read frame")
                break
            
            frame_count += 1
            current_time = time.time()
            
            # Add frame to monitor
            face_rect, forehead_coords = monitor.add_frame(frame, current_time)
            
            # Draw face detection
            frame = monitor.face_detector.draw_detections(frame, face_rect, forehead_coords)
            
            # Check if we should update vitals
            if monitor.should_update():
                print(f"Updating vitals... (buffer: {len(monitor.rgb_buffer)} frames)")
                if monitor.calculate_vitals(fps):
                    print(f"  HR: {monitor.heart_rate:.1f} BPM | "
                          f"HRV: {monitor.hrv_sdnn:.1f} ms | "
                          f"RR: {monitor.respiratory_rate:.1f} breaths/min")
            
            # Calculate FPS
            if current_time - fps_update_time >= 1.0:
                current_fps = frame_count / (current_time - start_time)
                fps_update_time = current_time
        
        # Draw vitals panel
        frame = draw_vitals_panel(frame, monitor, current_fps, paused)
        
        # Draw signal plot
        frame = draw_signal_plot(frame, monitor)
        
        # Display frame
        cv2.imshow('FaceToHealth - Real-time Vitals Monitor', frame)
        
        # Handle key presses
        key = cv2.waitKey(1) & 0xFF
        
        if key == ord('q'):
            print("\nQuitting...")
            break
        elif key == ord(' '):
            paused = not paused
            print(f"\n{'Paused' if paused else 'Resumed'}")
        elif key == ord('r'):
            print("\nResetting buffer...")
            monitor.rgb_buffer.clear()
            monitor.timestamps.clear()
            monitor.heart_rate = None
            monitor.hrv_sdnn = None
            monitor.respiratory_rate = None
            monitor.last_update = None
            print("Buffer reset complete")
    
    # Cleanup
    cap.release()
    cv2.destroyAllWindows()
    
    # Print final stats
    elapsed = time.time() - start_time
    print("\n" + "=" * 70)
    print("SESSION SUMMARY")
    print("=" * 70)
    print(f"Duration: {elapsed:.1f} seconds")
    print(f"Total frames: {monitor.total_frames}")
    print(f"Face detected: {monitor.face_detected_frames} frames")
    print(f"Detection rate: {monitor.get_detection_rate():.1f}%")
    print(f"Average FPS: {frame_count / elapsed:.1f}")
    print()
    if monitor.heart_rate is not None:
        print("Final Vitals:")
        print(f"  Heart Rate: {monitor.heart_rate:.1f} BPM")
        print(f"  HRV (SDNN): {monitor.hrv_sdnn:.1f} ms")
        print(f"  Respiratory Rate: {monitor.respiratory_rate:.1f} breaths/min")
    print("=" * 70)


if __name__ == '__main__':
    main()
