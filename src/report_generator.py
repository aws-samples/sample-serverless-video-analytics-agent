"""
Report Generator Module
Generates and saves health reports with timestamp-based filenames
"""
import json
from datetime import datetime
import os


class ReportGenerator:
    def __init__(self, output_dir='reports'):
        """
        Initialize report generator
        
        Args:
            output_dir: Directory to save reports
        """
        self.output_dir = output_dir
        
        # Create output directory if it doesn't exist
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)
            print(f"Created reports directory: {output_dir}")
    
    def generate_filename(self, prefix='health_report', extension='txt'):
        """
        Generate timestamp-based filename
        
        Args:
            prefix: Filename prefix
            extension: File extension
            
        Returns:
            str: Generated filename
        """
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"{prefix}_{timestamp}.{extension}"
        return os.path.join(self.output_dir, filename)
    
    def format_text_report(self, analysis_results):
        """
        Format analysis results as text report
        
        Args:
            analysis_results: Dictionary from VitalsAnalytics.analyze_all()
            
        Returns:
            str: Formatted text report
        """
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        report = []
        report.append("=" * 70)
        report.append("COMPREHENSIVE HEALTH REPORT - VITAL SIGNS ANALYSIS")
        report.append("=" * 70)
        report.append(f"Generated: {timestamp}")
        report.append("")
        
        # Health Score
        report.append("OVERALL HEALTH SCORE")
        report.append("-" * 70)
        health_score = analysis_results['health_score']
        report.append(f"Score: {health_score['total_score']}/100")
        report.append(f"Grade: {health_score['grade']}")
        report.append("")
        report.append("Score Breakdown:")
        breakdown = health_score['breakdown']
        report.append(f"  • Heart Rate Assessment: {breakdown['heart_rate_score']}/40 points")
        report.append(f"  • Heart Rate Variability: {breakdown['hrv_score']}/30 points")
        report.append(f"  • Respiratory Rate: {breakdown['respiratory_score']}/20 points")
        report.append(f"  • Data Quality: {breakdown['data_quality_score']}/10 points")
        
        if health_score['deductions']:
            report.append("")
            report.append("Deductions:")
            for reason, points in health_score['deductions']:
                report.append(f"  • {reason}: -{points} points")
        report.append("")
        
        # Capture Information
        report.append("CAPTURE INFORMATION")
        report.append("-" * 70)
        capture_info = analysis_results['capture_info']
        report.append(f"Duration: {capture_info['duration']:.1f} seconds")
        report.append(f"Samples Collected: {capture_info['samples']}")
        report.append(f"Frame Rate: {capture_info['fps']} fps")
        report.append(f"Face Detection Rate: {capture_info['face_detection_rate']}%")
        
        quality = "Excellent" if capture_info['face_detection_rate'] >= 80 else \
                  "Good" if capture_info['face_detection_rate'] >= 50 else "Poor"
        report.append(f"Data Quality: {quality}")
        report.append("")
        
        # Heart Rate Analysis
        report.append("HEART RATE ANALYSIS")
        report.append("-" * 70)
        hr_data = analysis_results['heart_rate']
        hr_class = analysis_results['classifications']['heart_rate']
        
        if hr_data['heart_rate_bpm']:
            report.append(f"Heart Rate: {hr_data['heart_rate_bpm']} BPM")
            report.append(f"Classification: {hr_class['label']}")
            report.append(f"Status: {hr_class['description']}")
            report.append(f"Normal Range: {hr_class.get('range', 'N/A')} BPM")
            report.append(f"In Normal Range: {'✓ Yes' if hr_class['in_normal_range'] else '✗ No'}")
            report.append(f"Confidence: {hr_data['confidence'].upper()}")
            report.append(f"Signal Quality (SNR): {hr_data.get('snr', 'N/A')}")
            
            report.append("")
            report.append("Reference Ranges:")
            report.append("  • Optimal: 60-80 BPM (Excellent cardiovascular health)")
            report.append("  • Normal: 80-100 BPM (Healthy resting rate)")
            report.append("  • Low Normal: 50-60 BPM (Normal for athletes)")
            report.append("  • Elevated: 100-120 BPM (May indicate stress/dehydration)")
            report.append("  • High: 120+ BPM (Tachycardia - seek evaluation)")
        else:
            report.append(f"Heart Rate: Unable to calculate")
            report.append(f"Reason: {hr_data.get('error', 'Unknown')}")
        report.append("")
        
        # Heart Rate Variability
        report.append("HEART RATE VARIABILITY (HRV)")
        report.append("-" * 70)
        hrv_data = analysis_results['hrv']
        hrv_class = analysis_results['classifications']['hrv']
        
        if hrv_data.get('hrv_rmssd'):
            report.append(f"RMSSD: {hrv_data['hrv_rmssd']} ms")
            report.append(f"SDNN: {hrv_data['hrv_sdnn']} ms")
            report.append(f"Classification: {hrv_class['label']}")
            report.append(f"Assessment: {hrv_class['description']}")
            report.append(f"In Healthy Range: {'✓ Yes' if hrv_class['in_normal_range'] else '✗ No'}")
            
            report.append("")
            report.append("Reference Ranges (RMSSD):")
            report.append("  • Excellent: 150+ ms (Excellent cardiovascular health)")
            report.append("  • Good: 100-150 ms (Good cardiovascular fitness)")
            report.append("  • Fair: 50-100 ms (Average health)")
            report.append("  • Low: 20-50 ms (Elevated stress/reduced fitness)")
            report.append("  • Very Low: <20 ms (High stress/cardiovascular concerns)")
        else:
            report.append(f"HRV: {hrv_data.get('note', 'Not available')}")
            report.append("Note: Longer capture duration needed for accurate HRV")
        report.append("")
        
        # Respiratory Rate
        report.append("RESPIRATORY RATE")
        report.append("-" * 70)
        resp_data = analysis_results['respiratory']
        resp_class = analysis_results['classifications']['respiratory_rate']
        
        if resp_data.get('respiratory_rate_bpm'):
            report.append(f"Respiratory Rate: {resp_data['respiratory_rate_bpm']} breaths/min")
            report.append(f"Classification: {resp_class['label']}")
            report.append(f"Assessment: {resp_class['description']}")
            report.append(f"In Normal Range: {'✓ Yes' if resp_class['in_normal_range'] else '✗ No'}")
            report.append(f"Confidence: {resp_data.get('confidence', 'N/A').upper()}")
            
            report.append("")
            report.append("Reference Ranges:")
            report.append("  • Optimal: 12-16 breaths/min (Healthy rate)")
            report.append("  • Normal: 16-20 breaths/min (Acceptable)")
            report.append("  • Elevated: 20-25 breaths/min (May indicate stress)")
            report.append("  • High: 25+ breaths/min (Tachypnea - seek evaluation)")
        else:
            report.append(f"Respiratory Rate: {resp_data.get('note', 'Not available')}")
        report.append("")
        
        # Potential Health Conditions
        potential_conditions = analysis_results.get('potential_conditions', [])
        if potential_conditions:
            report.append("POTENTIAL HEALTH INDICATORS")
            report.append("-" * 70)
            report.append("⚠ The following conditions may be indicated by your vitals:")
            report.append("")
            
            for idx, condition in enumerate(potential_conditions, 1):
                severity_symbol = "🔴" if condition['severity'] == 'critical' else \
                                 "🟠" if condition['severity'] == 'high' else \
                                 "🟡" if condition['severity'] == 'moderate' else "🟢"
                report.append(f"{idx}. {severity_symbol} {condition['condition']}")
                report.append(f"   Severity: {condition['severity'].upper()}")
                report.append(f"   Possible Causes:")
                for cause in condition['possible_causes'][:5]:  # Limit to 5 causes
                    report.append(f"     • {cause}")
                report.append("")
            
            report.append("NOTE: These are potential indicators only. Consult a healthcare")
            report.append("provider for proper diagnosis and treatment.")
            report.append("")
        
        # Health Assessment & Recommendations
        report.append("HEALTH ASSESSMENT & RECOMMENDATIONS")
        report.append("-" * 70)
        assessment = analysis_results['health_assessment']
        report.append(f"Status: {assessment['status'].upper()}")
        report.append(f"Assessment: {assessment['message']}")
        report.append(f"Recommendation: {assessment['recommendation']}")
        report.append("")
        
        # General Health Suggestions
        report.append("GENERAL HEALTH SUGGESTIONS")
        report.append("-" * 70)
        
        score = health_score['total_score']
        if score >= 90:
            report.append("✓ Excellent health indicators! Keep up the great work.")
            report.append("  • Maintain regular exercise routine")
            report.append("  • Continue healthy diet and sleep habits")
            report.append("  • Monitor vitals periodically")
        elif score >= 80:
            report.append("✓ Good health indicators with room for improvement.")
            report.append("  • Consider stress reduction techniques (meditation, yoga)")
            report.append("  • Ensure 7-9 hours of quality sleep")
            report.append("  • Stay hydrated (8+ glasses of water daily)")
            report.append("  • Regular cardiovascular exercise (150 min/week)")
        elif score >= 70:
            report.append("⚠ Fair health indicators - consider lifestyle improvements.")
            report.append("  • Prioritize stress management and adequate sleep")
            report.append("  • Increase physical activity gradually")
            report.append("  • Improve diet quality (more fruits, vegetables)")
            report.append("  • Limit caffeine and alcohol intake")
            report.append("  • Consider consulting healthcare provider")
        else:
            report.append("⚠ Health concerns detected - medical consultation recommended.")
            report.append("  • Schedule appointment with healthcare provider")
            report.append("  • Discuss symptoms and vital sign readings")
            report.append("  • Follow medical advice for any conditions")
            report.append("  • Monitor vitals regularly")
            report.append("  • Seek immediate care if experiencing severe symptoms")
        report.append("")
        
        # RGB Channel Analysis
        report.append("RGB CHANNEL ANALYSIS (Technical Data)")
        report.append("-" * 70)
        rgb_data = analysis_results['rgb_channels']
        
        for channel_name, channel_data in rgb_data.items():
            report.append(f"{channel_name.upper()}:")
            report.append(f"  Mean: {channel_data['mean']}")
            report.append(f"  Std Dev: {channel_data['std']}")
            report.append(f"  Range: {channel_data['min']} - {channel_data['max']}")
        report.append("")
        
        # Disclaimer
        report.append("IMPORTANT DISCLAIMER")
        report.append("-" * 70)
        report.append("This report is generated from video-based photoplethysmography (PPG)")
        report.append("analysis and is intended for INFORMATIONAL and WELLNESS purposes only.")
        report.append("")
        report.append("⚠ This is NOT a medical device and should NOT be used for:")
        report.append("  • Medical diagnosis")
        report.append("  • Treatment decisions")
        report.append("  • Emergency medical situations")
        report.append("  • Replacing professional medical advice")
        report.append("")
        report.append("Always consult a qualified healthcare provider for:")
        report.append("  • Medical concerns or symptoms")
        report.append("  • Abnormal vital sign readings")
        report.append("  • Health condition management")
        report.append("  • Medical emergencies (call emergency services)")
        report.append("")
        report.append("=" * 70)
        
        return "\n".join(report)
    
    def save_text_report(self, analysis_results):
        """
        Save analysis results as text report
        
        Args:
            analysis_results: Dictionary from VitalsAnalytics.analyze_all()
            
        Returns:
            str: Path to saved report file
        """
        report_text = self.format_text_report(analysis_results)
        filename = self.generate_filename('health_report', 'txt')
        
        with open(filename, 'w') as f:
            f.write(report_text)
        
        print(f"\nText report saved: {filename}")
        return filename
    
    def save_json_report(self, analysis_results):
        """
        Save analysis results as JSON
        
        Args:
            analysis_results: Dictionary from VitalsAnalytics.analyze_all()
            
        Returns:
            str: Path to saved JSON file
        """
        # Add timestamp to results
        results_with_timestamp = {
            'timestamp': datetime.now().isoformat(),
            'analysis': analysis_results
        }
        
        filename = self.generate_filename('health_report', 'json')
        
        with open(filename, 'w') as f:
            json.dump(results_with_timestamp, f, indent=2)
        
        print(f"JSON report saved: {filename}")
        return filename
    
    def save_all_formats(self, analysis_results):
        """
        Save report in both text and JSON formats
        
        Args:
            analysis_results: Dictionary from VitalsAnalytics.analyze_all()
            
        Returns:
            dict: Paths and filenames of saved files
        """
        text_file = self.save_text_report(analysis_results)
        json_file = self.save_json_report(analysis_results)
        
        return {
            'text_report': text_file,
            'json_report': json_file,
            'text_filename': os.path.basename(text_file),
            'json_filename': os.path.basename(json_file)
        }
    
    def print_summary(self, analysis_results):
        """
        Print quick summary to console
        
        Args:
            analysis_results: Dictionary from VitalsAnalytics.analyze_all()
        """
        print("\n" + "=" * 70)
        print("HEALTH SUMMARY")
        print("=" * 70)
        
        # Health Score
        health_score = analysis_results['health_score']
        print(f"Overall Health Score: {health_score['total_score']}/100 ({health_score['grade']})")
        print("")
        
        # Heart Rate
        hr_data = analysis_results['heart_rate']
        hr_class = analysis_results['classifications']['heart_rate']
        if hr_data['heart_rate_bpm']:
            status_symbol = "✓" if hr_class['in_normal_range'] else "⚠"
            print(f"{status_symbol} Heart Rate: {hr_data['heart_rate_bpm']} BPM - {hr_class['label']}")
            print(f"  {hr_class['description']}")
        else:
            print(f"✗ Heart Rate: Unable to calculate")
        
        # HRV
        hrv_data = analysis_results['hrv']
        if hrv_data.get('hrv_rmssd'):
            hrv_class = analysis_results['classifications']['hrv']
            status_symbol = "✓" if hrv_class['in_normal_range'] else "⚠"
            print(f"{status_symbol} HRV (RMSSD): {hrv_data['hrv_rmssd']} ms - {hrv_class['label']}")
        
        # Respiratory Rate
        resp_data = analysis_results['respiratory']
        if resp_data.get('respiratory_rate_bpm'):
            resp_class = analysis_results['classifications']['respiratory_rate']
            status_symbol = "✓" if resp_class['in_normal_range'] else "⚠"
            print(f"{status_symbol} Respiratory Rate: {resp_data['respiratory_rate_bpm']} breaths/min - {resp_class['label']}")
        
        # Potential Conditions
        potential_conditions = analysis_results.get('potential_conditions', [])
        if potential_conditions:
            print("")
            print("⚠ Potential Health Indicators Detected:")
            for condition in potential_conditions[:3]:  # Show top 3
                print(f"  • {condition['condition']} (Severity: {condition['severity']})")
        
        print("=" * 70)
