"""
Vitals Analytics Module
Analyzes captured signals to extract health metrics
"""
import numpy as np
from scipy import signal as scipy_signal


class HealthRanges:
    """Health reference ranges and symptom indicators"""
    
    HEART_RATE_RANGES = {
        'critical_low': (0, 40, 'Critical - Severe Bradycardia', 'Immediate medical attention required'),
        'very_low': (40, 50, 'Very Low - Bradycardia', 'May indicate heart block, hypothyroidism, or athletic conditioning'),
        'low_normal': (50, 60, 'Low Normal', 'Normal for athletes, monitor if symptomatic'),
        'optimal': (60, 80, 'Optimal', 'Excellent cardiovascular health'),
        'normal': (80, 100, 'Normal', 'Healthy resting heart rate'),
        'elevated': (100, 120, 'Elevated', 'May indicate stress, dehydration, or caffeine intake'),
        'high': (120, 150, 'High - Tachycardia', 'Possible anxiety, fever, anemia, or hyperthyroidism'),
        'very_high': (150, 200, 'Very High - Severe Tachycardia', 'Seek medical evaluation'),
        'critical_high': (200, 300, 'Critical', 'Emergency medical attention required')
    }
    
    RESPIRATORY_RATE_RANGES = {
        'very_low': (0, 8, 'Very Low - Bradypnea', 'May indicate respiratory depression or neurological issues'),
        'low': (8, 12, 'Low Normal', 'Normal for some adults at rest'),
        'optimal': (12, 16, 'Optimal', 'Healthy respiratory rate'),
        'normal': (16, 20, 'Normal', 'Acceptable resting rate'),
        'elevated': (20, 25, 'Elevated', 'May indicate anxiety, pain, or mild respiratory stress'),
        'high': (25, 30, 'High - Tachypnea', 'Possible respiratory distress, fever, or metabolic issues'),
        'very_high': (30, 60, 'Very High', 'Seek medical evaluation')
    }
    
    HRV_RANGES = {
        'very_low': (0, 20, 'Very Low', 'High stress, poor recovery, or cardiovascular concerns'),
        'low': (20, 50, 'Low', 'Elevated stress or reduced cardiovascular fitness'),
        'fair': (50, 100, 'Fair', 'Average cardiovascular health'),
        'good': (100, 150, 'Good', 'Good cardiovascular fitness'),
        'excellent': (150, 1000, 'Excellent', 'Excellent cardiovascular health and recovery')
    }
    
    POTENTIAL_CONDITIONS = {
        'tachycardia': {
            'indicators': ['heart_rate > 100'],
            'possible_causes': [
                'Anxiety or stress',
                'Dehydration',
                'Caffeine or stimulant intake',
                'Fever or infection',
                'Anemia',
                'Hyperthyroidism',
                'Heart rhythm disorders'
            ]
        },
        'bradycardia': {
            'indicators': ['heart_rate < 60'],
            'possible_causes': [
                'Athletic conditioning (normal)',
                'Hypothyroidism',
                'Heart block or conduction issues',
                'Certain medications (beta-blockers)',
                'Electrolyte imbalances'
            ]
        },
        'low_hrv': {
            'indicators': ['hrv_rmssd < 20'],
            'possible_causes': [
                'Chronic stress',
                'Poor sleep quality',
                'Overtraining',
                'Cardiovascular disease risk',
                'Autonomic nervous system dysfunction'
            ]
        },
        'tachypnea': {
            'indicators': ['respiratory_rate > 20'],
            'possible_causes': [
                'Anxiety or panic',
                'Respiratory infection',
                'Asthma or COPD',
                'Metabolic acidosis',
                'Pain or discomfort'
            ]
        }
    }


class VitalsAnalytics:
    def __init__(self, fps=30):
        """
        Initialize analytics
        
        Args:
            fps: Frames per second of captured video
        """
        self.fps = fps
    
    def calculate_heart_rate(self, green_signal):
        """
        Calculate heart rate from green channel using FFT
        
        Args:
            green_signal: Array of green channel values
            
        Returns:
            dict: Heart rate metrics
        """
        if len(green_signal) < 64:
            return {
                'heart_rate_bpm': None,
                'confidence': 'low',
                'error': 'Insufficient data'
            }
        
        # Detrend signal
        signal_detrended = green_signal - np.mean(green_signal)
        
        # Apply Hamming window
        windowed = signal_detrended * np.hamming(len(signal_detrended))
        
        # FFT
        fft_data = np.fft.fft(windowed)
        freqs = np.fft.fftfreq(len(windowed), 1.0/self.fps)
        
        # Focus on heart rate range: 0.75-3.5 Hz (45-210 BPM)
        mask = (freqs >= 0.75) & (freqs <= 3.5)
        fft_filtered = np.abs(fft_data[mask])
        freqs_filtered = freqs[mask]
        
        if len(fft_filtered) == 0:
            return {
                'heart_rate_bpm': None,
                'confidence': 'low',
                'error': 'No valid frequency range'
            }
        
        # Find peak frequency
        peak_idx = np.argmax(fft_filtered)
        peak_freq = freqs_filtered[peak_idx]
        heart_rate = peak_freq * 60  # Convert to BPM
        
        # Calculate confidence based on peak prominence
        peak_power = fft_filtered[peak_idx]
        avg_power = np.mean(fft_filtered)
        snr = peak_power / avg_power if avg_power > 0 else 0
        
        if snr > 3:
            confidence = 'high'
        elif snr > 2:
            confidence = 'medium'
        else:
            confidence = 'low'
        
        return {
            'heart_rate_bpm': round(heart_rate, 1),
            'confidence': confidence,
            'snr': round(snr, 2),
            'peak_frequency_hz': round(peak_freq, 3)
        }
    
    def calculate_hrv(self, green_signal):
        """
        Calculate Heart Rate Variability (simplified)
        
        Args:
            green_signal: Array of green channel values
            
        Returns:
            dict: HRV metrics
        """
        if len(green_signal) < 128:
            return {
                'hrv_sdnn': None,
                'hrv_rmssd': None,
                'note': 'Insufficient data for HRV'
            }
        
        # Simplified HRV from signal variability
        signal_diff = np.diff(green_signal)
        sdnn = np.std(signal_diff)
        rmssd = np.sqrt(np.mean(signal_diff**2))
        
        return {
            'hrv_sdnn': round(sdnn, 2),
            'hrv_rmssd': round(rmssd, 2)
        }
    
    def calculate_respiratory_rate(self, green_signal):
        """
        Estimate respiratory rate from signal
        
        Args:
            green_signal: Array of green channel values
            
        Returns:
            dict: Respiratory rate metrics
        """
        if len(green_signal) < 64:
            return {
                'respiratory_rate_bpm': None,
                'note': 'Insufficient data'
            }
        
        # Apply bandpass filter for respiratory range (0.1-0.5 Hz = 6-30 breaths/min)
        nyquist = self.fps / 2
        low = 0.1 / nyquist
        high = 0.5 / nyquist
        
        try:
            b, a = scipy_signal.butter(3, [low, high], btype='band')
            filtered = scipy_signal.filtfilt(b, a, green_signal)
            
            # FFT on filtered signal
            fft_data = np.fft.fft(filtered)
            freqs = np.fft.fftfreq(len(filtered), 1.0/self.fps)
            
            mask = (freqs >= 0.1) & (freqs <= 0.5)
            fft_filtered = np.abs(fft_data[mask])
            freqs_filtered = freqs[mask]
            
            if len(fft_filtered) > 0:
                peak_freq = freqs_filtered[np.argmax(fft_filtered)]
                resp_rate = peak_freq * 60  # Convert to breaths per minute
                
                return {
                    'respiratory_rate_bpm': round(resp_rate, 1),
                    'confidence': 'estimated'
                }
        except Exception as e:
            print(f"Respiratory rate estimation failed: {type(e).__name__}")
        
        return {
            'respiratory_rate_bpm': None,
            'note': 'Could not estimate'
        }
    
    def analyze_rgb_channels(self, red_signal, green_signal, blue_signal):
        """
        Analyze RGB channel statistics
        
        Args:
            red_signal: Array of red channel values
            green_signal: Array of green channel values
            blue_signal: Array of blue channel values
            
        Returns:
            dict: RGB channel statistics
        """
        return {
            'red_channel': {
                'mean': round(np.mean(red_signal), 2),
                'std': round(np.std(red_signal), 2),
                'min': round(np.min(red_signal), 2),
                'max': round(np.max(red_signal), 2)
            },
            'green_channel': {
                'mean': round(np.mean(green_signal), 2),
                'std': round(np.std(green_signal), 2),
                'min': round(np.min(green_signal), 2),
                'max': round(np.max(green_signal), 2)
            },
            'blue_channel': {
                'mean': round(np.mean(blue_signal), 2),
                'std': round(np.std(blue_signal), 2),
                'min': round(np.min(blue_signal), 2),
                'max': round(np.max(blue_signal), 2)
            }
        }
    
    def classify_value(self, value, ranges_dict):
        """
        Classify a value based on health ranges
        
        Args:
            value: Numeric value to classify
            ranges_dict: Dictionary of ranges from HealthRanges
            
        Returns:
            dict: Classification details
        """
        if value is None:
            return {
                'category': 'unknown',
                'label': 'Unknown',
                'description': 'Unable to determine',
                'in_normal_range': False
            }
        
        for category, (min_val, max_val, label, description) in ranges_dict.items():
            if min_val <= value < max_val:
                in_normal = 'normal' in category or 'optimal' in category
                return {
                    'category': category,
                    'label': label,
                    'description': description,
                    'in_normal_range': in_normal,
                    'range': f"{min_val}-{max_val}"
                }
        
        return {
            'category': 'out_of_range',
            'label': 'Out of Range',
            'description': 'Value outside expected ranges',
            'in_normal_range': False
        }
    
    def detect_potential_conditions(self, metrics):
        """
        Detect potential health conditions based on metrics
        
        Args:
            metrics: Dictionary of health metrics
            
        Returns:
            list: Potential conditions detected
        """
        detected = []
        
        hr = metrics.get('heart_rate')
        hrv = metrics.get('hrv_rmssd')
        rr = metrics.get('respiratory_rate')
        
        # Check tachycardia
        if hr and hr > 100:
            detected.append({
                'condition': 'Tachycardia (Elevated Heart Rate)',
                'severity': 'high' if hr > 120 else 'moderate',
                'possible_causes': HealthRanges.POTENTIAL_CONDITIONS['tachycardia']['possible_causes']
            })
        
        # Check bradycardia
        if hr and hr < 60 and hr > 40:
            detected.append({
                'condition': 'Bradycardia (Low Heart Rate)',
                'severity': 'low' if hr > 50 else 'moderate',
                'possible_causes': HealthRanges.POTENTIAL_CONDITIONS['bradycardia']['possible_causes']
            })
        
        # Check critical bradycardia
        if hr and hr <= 40:
            detected.append({
                'condition': 'Severe Bradycardia',
                'severity': 'critical',
                'possible_causes': ['Heart block', 'Severe hypothyroidism', 'Medication effects']
            })
        
        # Check low HRV
        if hrv and hrv < 20:
            detected.append({
                'condition': 'Low Heart Rate Variability',
                'severity': 'moderate',
                'possible_causes': HealthRanges.POTENTIAL_CONDITIONS['low_hrv']['possible_causes']
            })
        
        # Check tachypnea
        if rr and rr > 20:
            detected.append({
                'condition': 'Tachypnea (Rapid Breathing)',
                'severity': 'high' if rr > 25 else 'moderate',
                'possible_causes': HealthRanges.POTENTIAL_CONDITIONS['tachypnea']['possible_causes']
            })
        
        return detected
    
    def calculate_health_score(self, metrics, classifications):
        """
        Calculate overall health score (0-100)
        
        Args:
            metrics: Dictionary of health metrics
            classifications: Dictionary of value classifications
            
        Returns:
            dict: Health score and breakdown
        """
        score = 100
        deductions = []
        
        # Heart rate scoring (40 points max)
        hr_class = classifications.get('heart_rate', {})
        if hr_class.get('category') == 'optimal':
            hr_score = 40
        elif hr_class.get('category') == 'normal':
            hr_score = 35
        elif hr_class.get('category') in ['low_normal', 'elevated']:
            hr_score = 25
            deductions.append(('Heart rate outside optimal range', 15))
        elif hr_class.get('category') in ['very_low', 'high']:
            hr_score = 15
            deductions.append(('Heart rate significantly abnormal', 25))
        elif hr_class.get('category') in ['critical_low', 'very_high', 'critical_high']:
            hr_score = 0
            deductions.append(('Heart rate in critical range', 40))
        else:
            hr_score = 20
            deductions.append(('Unable to assess heart rate', 20))
        
        # HRV scoring (30 points max)
        hrv = metrics.get('hrv_rmssd')
        if hrv:
            hrv_class = classifications.get('hrv', {})
            if hrv_class.get('category') == 'excellent':
                hrv_score = 30
            elif hrv_class.get('category') == 'good':
                hrv_score = 25
            elif hrv_class.get('category') == 'fair':
                hrv_score = 20
                deductions.append(('Average HRV', 10))
            elif hrv_class.get('category') == 'low':
                hrv_score = 10
                deductions.append(('Low HRV - elevated stress', 20))
            else:
                hrv_score = 5
                deductions.append(('Very low HRV - health concern', 25))
        else:
            hrv_score = 15
            deductions.append(('HRV not measured', 15))
        
        # Respiratory rate scoring (20 points max)
        rr = metrics.get('respiratory_rate')
        if rr:
            rr_class = classifications.get('respiratory_rate', {})
            if rr_class.get('category') == 'optimal':
                rr_score = 20
            elif rr_class.get('category') in ['normal', 'low']:
                rr_score = 18
            elif rr_class.get('category') == 'elevated':
                rr_score = 12
                deductions.append(('Elevated respiratory rate', 8))
            else:
                rr_score = 5
                deductions.append(('Abnormal respiratory rate', 15))
        else:
            rr_score = 10
            deductions.append(('Respiratory rate not measured', 10))
        
        # Data quality scoring (10 points max)
        samples = metrics.get('samples_collected', 0)
        detection_rate = metrics.get('face_detection_rate', 0)
        
        if samples >= 200 and detection_rate >= 80:
            quality_score = 10
        elif samples >= 100 and detection_rate >= 50:
            quality_score = 7
            deductions.append(('Moderate data quality', 3))
        else:
            quality_score = 3
            deductions.append(('Low data quality', 7))
        
        total_score = hr_score + hrv_score + rr_score + quality_score
        
        # Determine grade
        if total_score >= 90:
            grade = 'A - Excellent'
        elif total_score >= 80:
            grade = 'B - Good'
        elif total_score >= 70:
            grade = 'C - Fair'
        elif total_score >= 60:
            grade = 'D - Poor'
        else:
            grade = 'F - Critical'
        
        return {
            'total_score': total_score,
            'grade': grade,
            'breakdown': {
                'heart_rate_score': hr_score,
                'hrv_score': hrv_score,
                'respiratory_score': rr_score,
                'data_quality_score': quality_score
            },
            'deductions': deductions
        }
    
    def generate_health_assessment(self, heart_rate_data):
        """
        Generate health assessment based on heart rate
        
        Args:
            heart_rate_data: Heart rate analysis results
            
        Returns:
            dict: Health assessment
        """
        hr = heart_rate_data.get('heart_rate_bpm')
        
        if hr is None:
            return {
                'status': 'unknown',
                'message': 'Unable to determine heart rate',
                'recommendation': 'Ensure good lighting and keep face steady'
            }
        
        if 60 <= hr <= 100:
            status = 'normal'
            message = 'Heart rate is within normal resting range'
            recommendation = 'Continue maintaining healthy lifestyle'
        elif 50 <= hr < 60:
            status = 'low_normal'
            message = 'Heart rate is slightly low but may be normal for athletes'
            recommendation = 'Monitor regularly, consult doctor if symptomatic'
        elif 100 < hr <= 120:
            status = 'elevated'
            message = 'Heart rate is slightly elevated'
            recommendation = 'Ensure you are relaxed, retest after resting'
        elif hr < 50:
            status = 'low'
            message = 'Heart rate is low (bradycardia)'
            recommendation = 'Consult healthcare provider if experiencing symptoms'
        else:
            status = 'high'
            message = 'Heart rate is elevated (tachycardia)'
            recommendation = 'Consult healthcare provider, especially if at rest'
        
        return {
            'status': status,
            'message': message,
            'recommendation': recommendation
        }
    
    def analyze_all(self, capture_data):
        """
        Perform complete analysis on captured data
        
        Args:
            capture_data: Dictionary from VideoCapture.capture_vitals()
            
        Returns:
            dict: Complete analysis results
        """
        red_signal = capture_data['red_signal']
        green_signal = capture_data['green_signal']
        blue_signal = capture_data['blue_signal']
        
        # Perform all analyses
        heart_rate = self.calculate_heart_rate(green_signal)
        hrv = self.calculate_hrv(green_signal)
        respiratory = self.calculate_respiratory_rate(green_signal)
        rgb_stats = self.analyze_rgb_channels(red_signal, green_signal, blue_signal)
        health_assessment = self.generate_health_assessment(heart_rate)
        
        # Prepare metrics for classification
        metrics = {
            'heart_rate': heart_rate.get('heart_rate_bpm'),
            'hrv_rmssd': hrv.get('hrv_rmssd'),
            'respiratory_rate': respiratory.get('respiratory_rate_bpm'),
            'samples_collected': capture_data['samples_collected'],
            'face_detection_rate': round(
                capture_data['face_detected_frames'] / capture_data['total_frames'] * 100, 1
            ) if capture_data['total_frames'] > 0 else 0
        }
        
        # Classify values against health ranges
        classifications = {
            'heart_rate': self.classify_value(metrics['heart_rate'], HealthRanges.HEART_RATE_RANGES),
            'respiratory_rate': self.classify_value(metrics['respiratory_rate'], HealthRanges.RESPIRATORY_RATE_RANGES),
            'hrv': self.classify_value(metrics['hrv_rmssd'], HealthRanges.HRV_RANGES)
        }
        
        # Detect potential conditions
        potential_conditions = self.detect_potential_conditions(metrics)
        
        # Calculate health score
        health_score = self.calculate_health_score(metrics, classifications)
        
        return {
            'heart_rate': heart_rate,
            'hrv': hrv,
            'respiratory': respiratory,
            'rgb_channels': rgb_stats,
            'health_assessment': health_assessment,
            'classifications': classifications,
            'potential_conditions': potential_conditions,
            'health_score': health_score,
            'capture_info': {
                'duration': capture_data['duration'],
                'samples': capture_data['samples_collected'],
                'fps': capture_data['fps'],
                'face_detection_rate': metrics['face_detection_rate']
            }
        }
