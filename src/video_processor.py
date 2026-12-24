"""
Video Processing Module for API
Handles video file processing using local modules
"""

from datetime import datetime
from pathlib import Path

# Handle both direct run and package import
try:
    from .face_detector import FaceDetector
    from .vitals_analytics import VitalsAnalytics
    from .report_generator import ReportGenerator
except ImportError:
    from face_detector import FaceDetector
    from vitals_analytics import VitalsAnalytics
    from report_generator import ReportGenerator


class VideoProcessor:
    """
    Processes video files for health analysis
    Uses existing modules from src/ folder
    """
    
    def __init__(self, reports_folder='../reports'):
        """
        Initialize video processor
        
        Args:
            reports_folder: Path to save generated reports
        """
        self.reports_folder = Path(reports_folder)
        self.reports_folder.mkdir(exist_ok=True)
        self.face_detector = FaceDetector()
    
    def process_video_file(self, video_path, duration=None):
        """
        Process uploaded video file and extract signals
        
        Args:
            video_path: Path to video file
            duration: Optional duration limit in seconds
        
        Returns:
            dict: Signal data with RGB values, timestamps, and metadata
        
        Raises:
            ValueError: If video cannot be opened or processed
        """
        import cv2
        
        # Open video file
        cap = cv2.VideoCapture(str(video_path))
        if not cap.isOpened():
            raise ValueError("Could not open video file")
        
        # Get video properties
        fps = int(cap.get(cv2.CAP_PROP_FPS))
        if fps == 0:
            fps = 30  # Default FPS if not available
        
        # Initialize signal arrays
        red_signal = []
        green_signal = []
        blue_signal = []
        timestamps = []
        face_detected_frames = 0
        total_frames = 0
        
        start_time = datetime.now()
        
        # Process video frames
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            
            elapsed = (datetime.now() - start_time).total_seconds()
            
            # Check duration limit
            if duration and elapsed >= duration:
                break
            
            # Detect face and extract ROI using local face_detector module
            face_rect = self.face_detector.detect_face(frame)
            
            if face_rect is not None:
                forehead_roi, _ = self.face_detector.get_forehead_roi(frame, face_rect)
                if forehead_roi is not None and forehead_roi.size > 0:
                    # Calculate mean RGB values
                    mean_color = cv2.mean(forehead_roi)[:3]
                    red_signal.append(mean_color[2])
                    green_signal.append(mean_color[1])
                    blue_signal.append(mean_color[0])
                    timestamps.append(elapsed)
                    face_detected_frames += 1
            
            total_frames += 1
        
        cap.release()
        
        # Return data in format compatible with VitalsAnalytics
        return {
            'red_signal': red_signal,
            'green_signal': green_signal,
            'blue_signal': blue_signal,
            'timestamps': timestamps,
            'fps': fps,
            'duration': elapsed,
            'total_frames': total_frames,
            'face_detected_frames': face_detected_frames,
            'samples_collected': len(green_signal)
        }
    
    def analyze_signals(self, signal_data):
        """
        Analyze extracted signals for vital signs
        
        Args:
            signal_data: Dictionary with signal arrays from process_video_file()
        
        Returns:
            dict: Analysis results with health metrics
        """
        # Use VitalsAnalytics from local module
        analytics = VitalsAnalytics(fps=signal_data['fps'])
        results = analytics.analyze_all(signal_data)
        return results
    
    def generate_reports(self, results):
        """
        Generate health reports in text and JSON format
        
        Args:
            results: Analysis results from analyze_signals()
        
        Returns:
            dict: Report paths and filenames
        """
        # Use ReportGenerator from local module
        report_gen = ReportGenerator(output_dir=str(self.reports_folder))
        reports = report_gen.save_all_formats(results)
        return reports
    
    def process_and_analyze(self, video_path, duration=None):
        """
        Complete workflow: process video, analyze, and generate reports
        
        Args:
            video_path: Path to video file
            duration: Optional duration limit in seconds
        
        Returns:
            dict: Complete analysis results with report filenames
        """
        # Step 1: Process video and extract signals
        signal_data = self.process_video_file(video_path, duration)
        
        # Step 2: Analyze signals for vital signs
        results = self.analyze_signals(signal_data)
        
        # Step 3: Generate reports
        reports = self.generate_reports(results)
        
        # Step 4: Prepare complete response
        return {
            'signal_data': signal_data,
            'analysis': results,
            'reports': reports
        }
