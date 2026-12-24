"""
FaceToHealth API Integration Module for AI Agents
Simple wrapper for agent/chatbot integration
"""

import os
import requests
from pathlib import Path
from typing import Dict, Optional, Union
import json


class FaceToHealthAPI:
    """
    Simple API client for FaceToHealth AWS deployment
    Designed for easy integration with AI agents and chatbots
    """
    
    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize API client
        
        Args:
            api_key: AWS API key. If None, loads from API_KEY.txt
        """
        self.base_url = os.environ.get("API_ENDPOINT", "https://<api-id>.execute-api.<region>.amazonaws.com").rstrip("/") + "/api/v1"
        
        # Load API key
        if api_key:
            self.api_key = api_key
        else:
            api_key_file = Path("API_KEY.txt")
            if api_key_file.exists():
                self.api_key = api_key_file.read_text().strip()
            else:
                raise ValueError("API key not provided and API_KEY.txt not found")
        
        self.headers = {'x-api-key': self.api_key}
    
    def health_check(self) -> Dict:
        """
        Check if API is healthy
        
        Returns:
            dict: Health status
        """
        response = requests.get(f"{self.base_url}/health", headers=self.headers, timeout=30)
        response.raise_for_status()
        return response.json()
    
    def get_info(self) -> Dict:
        """
        Get API information and capabilities
        
        Returns:
            dict: API metadata
        """
        response = requests.get(f"{self.base_url}/info", headers=self.headers, timeout=30)
        response.raise_for_status()
        return response.json()
    
    def analyze_video(self, video_path: Union[str, Path], timeout: int = 120) -> Dict:
        """
        Upload and analyze a video file
        
        Args:
            video_path: Path to video file
            timeout: Request timeout in seconds (default: 120)
        
        Returns:
            dict: Analysis results with health metrics
        
        Example:
            >>> api = FaceToHealthAPI()
            >>> result = api.analyze_video("video.mp4")
            >>> print(f"Health Score: {result['analysis']['health_score']}")
            >>> print(f"Heart Rate: {result['analysis']['heart_rate']['value']} BPM")
        """
        video_path = Path(video_path)
        
        if not video_path.exists():
            raise FileNotFoundError(f"Video file not found: {video_path}")
        
        with open(video_path, 'rb') as f:
            files = {'video': (video_path.name, f, 'video/mp4')}
            response = requests.post(
                f"{self.base_url}/analyze",
                files=files,
                headers=self.headers,
                timeout=timeout
            )
        
        response.raise_for_status()
        return response.json()
    
    def get_health_summary(self, video_path: Union[str, Path]) -> str:
        """
        Get a human-readable health summary from video analysis
        Perfect for agent responses
        
        Args:
            video_path: Path to video file
        
        Returns:
            str: Human-readable summary
        
        Example:
            >>> api = FaceToHealthAPI()
            >>> summary = api.get_health_summary("video.mp4")
            >>> print(summary)
        """
        result = self.analyze_video(video_path)
        
        if not result.get('success'):
            return "❌ Analysis failed. Please try again."
        
        analysis = result['analysis']
        
        # Build summary
        summary = []
        summary.append(f"📊 Health Analysis Results")
        summary.append(f"━━━━━━━━━━━━━━━━━━━━━━━━")
        summary.append(f"Overall Score: {analysis['health_score']} ({analysis['grade']})")
        summary.append("")
        
        # Heart Rate
        hr = analysis['heart_rate']
        summary.append(f"❤️  Heart Rate: {hr['value']} {hr['unit']}")
        summary.append(f"   Status: {hr['status']} ({hr['classification']})")
        
        # HRV
        hrv = analysis['hrv']
        summary.append(f"💓 HRV: {hrv['sdnn']} {hrv['unit']}")
        summary.append(f"   Status: {hrv['status']} ({hrv['classification']})")
        
        # Respiratory Rate
        rr = analysis['respiratory_rate']
        summary.append(f"🫁 Respiratory Rate: {rr['value']} {rr['unit']}")
        summary.append(f"   Status: {rr['status']} ({rr['classification']})")
        
        # Data Quality
        quality = analysis['data_quality']
        summary.append(f"📈 Data Quality: {quality['percentage']}% ({quality['classification']})")
        
        # Conditions
        if 'conditions' in result and result['conditions']:
            summary.append("")
            summary.append("⚠️  Detected Conditions:")
            for condition in result['conditions']:
                summary.append(f"   • {condition['condition']} (Severity: {condition['severity']})")
        
        # Recommendations
        if 'recommendations' in result:
            summary.append("")
            summary.append(f"💡 Recommendations: {result['recommendations']}")
        
        return "\n".join(summary)


# Example usage for agents
if __name__ == "__main__":
    # Initialize API client
    api = FaceToHealthAPI()
    
    # Check health
    print("Checking API health...")
    health = api.health_check()
    print(f"✅ API is {health['status']}")
    
    # Analyze video
    print("\nAnalyzing video...")
    video_path = "data/test-video.mp4"
    
    if Path(video_path).exists():
        # Get detailed results
        result = api.analyze_video(video_path)
        print(json.dumps(result, indent=2))
        
        # Or get human-readable summary
        print("\n" + "="*50)
        summary = api.get_health_summary(video_path)
        print(summary)
    else:
        print(f"❌ Test video not found at {video_path}")
