"""
Face Detection Module
Handles face and forehead region detection
"""
import cv2
import numpy as np


class FaceDetector:
    def __init__(self):
        """Initialize face detection classifier"""
        self.face_cascade = cv2.CascadeClassifier(
            cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
        )
    
    def detect_face(self, frame):
        """
        Detect face in frame
        
        Args:
            frame: BGR image frame
            
        Returns:
            tuple: (x, y, w, h) of detected face or None
        """
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        # Equalize histogram for better detection in varying lighting
        gray = cv2.equalizeHist(gray)
        faces = self.face_cascade.detectMultiScale(
            gray, 
            scaleFactor=1.1,  # More sensitive (was 1.2)
            minNeighbors=3,   # Less strict (was 5)
            minSize=(80, 80)  # Smaller minimum size (was 120x120)
        )
        
        if len(faces) > 0:
            return faces[0]  # Return first detected face
        return None
    
    def get_forehead_roi(self, frame, face_rect):
        """
        Extract forehead region from detected face
        
        Args:
            frame: BGR image frame
            face_rect: (x, y, w, h) tuple of face coordinates
            
        Returns:
            tuple: (forehead_roi, forehead_coords)
                forehead_roi: extracted forehead image region
                forehead_coords: (x, y, w, h) of forehead
        """
        if face_rect is None:
            return None, None
        
        x, y, w, h = face_rect
        
        # Define forehead region (upper center part of face)
        forehead_y = y + int(h * 0.15)
        forehead_h = int(h * 0.2)
        forehead_x = x + int(w * 0.3)
        forehead_w = int(w * 0.4)
        
        # Ensure within frame bounds
        forehead_y = max(0, forehead_y)
        forehead_x = max(0, forehead_x)
        
        # Extract ROI
        forehead_roi = frame[forehead_y:forehead_y+forehead_h, 
                            forehead_x:forehead_x+forehead_w]
        
        forehead_coords = (forehead_x, forehead_y, forehead_w, forehead_h)
        
        return forehead_roi, forehead_coords
    
    def draw_detections(self, frame, face_rect, forehead_coords):
        """
        Draw detection boxes on frame
        
        Args:
            frame: BGR image frame
            face_rect: (x, y, w, h) of face
            forehead_coords: (x, y, w, h) of forehead
            
        Returns:
            frame with drawn rectangles
        """
        if face_rect is not None:
            x, y, w, h = face_rect
            cv2.rectangle(frame, (x, y), (x+w, y+h), (255, 0, 0), 2)
            cv2.putText(frame, 'Face', (x, y-10),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 0, 0), 2)
        
        if forehead_coords is not None:
            fx, fy, fw, fh = forehead_coords
            cv2.rectangle(frame, (fx, fy), (fx+fw, fy+fh), (0, 255, 0), 2)
            cv2.putText(frame, 'Forehead ROI', (fx, fy-5),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)
        
        return frame
