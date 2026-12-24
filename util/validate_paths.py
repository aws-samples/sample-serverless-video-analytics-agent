#!/usr/bin/env python3
"""
Path Validation Script
Validates all file paths and directory structures are correct
"""

import os
import sys
from pathlib import Path

class Colors:
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    END = '\033[0m'

def print_header(text):
    print(f"\n{Colors.BLUE}{'='*70}")
    print(text)
    print(f"{'='*70}{Colors.END}")

def print_success(text):
    print(f"{Colors.GREEN}✓ {text}{Colors.END}")

def print_error(text):
    print(f"{Colors.RED}✗ {text}{Colors.END}")

def print_warning(text):
    print(f"{Colors.YELLOW}⚠ {text}{Colors.END}")

def print_info(text):
    print(f"  {text}")

def validate_directory_structure():
    """Validate project directory structure"""
    print_header("VALIDATING DIRECTORY STRUCTURE")
    
    # Get project root (parent of util directory)
    util_dir = Path(__file__).parent
    project_root = util_dir.parent
    
    print_info(f"Project root: {project_root}")
    print_info(f"Current directory: {os.getcwd()}")
    
    # Required directories in project root
    required_dirs = {
        'data': project_root / 'data',
        'uploads': project_root / 'uploads',
        'reports': project_root / 'reports',
        'src': project_root / 'src',
        'util': project_root / 'util',
        'docs': project_root / 'docs',
    }
    
    all_exist = True
    for name, path in required_dirs.items():
        if path.exists() and path.is_dir():
            print_success(f"{name}: {path}")
        else:
            print_error(f"{name}: {path} (MISSING)")
            all_exist = False
    
    return all_exist

def validate_config_files():
    """Validate configuration files"""
    print_header("VALIDATING CONFIGURATION FILES")
    
    util_dir = Path(__file__).parent
    project_root = util_dir.parent
    
    config_files = {
        'API Config': project_root / 'src' / 'config.py',
    }
    
    all_exist = True
    for name, path in config_files.items():
        if path.exists() and path.is_file():
            print_success(f"{name}: {path}")
            
            # Read and validate config content
            with open(path, 'r') as f:
                content = f.read()
                
            # Validate API config
            required_vars = ['UPLOADS_DIR', 'REPORTS_DIR', 'DATA_DIR', 'API_VERSION']
            for var in required_vars:
                if var in content:
                    print_info(f"  ✓ {var} defined")
                else:
                    print_warning(f"  ✗ {var} missing")
        else:
            print_error(f"{name}: {path} (MISSING)")
            all_exist = False
    
    return all_exist

def validate_api_paths():
    """Validate API path references"""
    print_header("VALIDATING API PATH REFERENCES")
    
    util_dir = Path(__file__).parent
    project_root = util_dir.parent
    api_file = project_root / 'src' / 'api.py'
    
    if not api_file.exists():
        print_error(f"API file not found: {api_file}")
        return False
    
    with open(api_file, 'r') as f:
        content = f.read()
    
    # Check for correct path initialization
    checks = {
        'BASE_DIR = Path(__file__).parent': 'BASE_DIR correctly set',
        'UPLOAD_FOLDER = BASE_DIR / UPLOADS_DIR': 'UPLOAD_FOLDER correctly constructed',
        'REPORTS_FOLDER = BASE_DIR / REPORTS_DIR': 'REPORTS_FOLDER correctly constructed',
        'DATA_FOLDER = BASE_DIR / DATA_DIR': 'DATA_FOLDER correctly constructed',
    }
    
    all_correct = True
    for check, description in checks.items():
        if check in content:
            print_success(description)
        else:
            print_error(f"{description} (NOT FOUND)")
            all_correct = False
    
    return all_correct

def validate_ui_paths():
    """Validate UI path references - skipped for API-only validation"""
    print_header("VALIDATING UI PATH REFERENCES")
    print_info("Skipped - API-only validation")
    return True

def validate_test_paths():
    """Validate test file path references"""
    print_header("VALIDATING TEST PATH REFERENCES")
    
    util_dir = Path(__file__).parent
    test_file = util_dir / 'test_api.py'
    
    if not test_file.exists():
        print_error(f"Test file not found: {test_file}")
        return False
    
    with open(test_file, 'r') as f:
        content = f.read()
    
    # Check for correct test video path
    if 'Path("data/test-video.mp4")' in content or 'Path("../data/test-video.mp4")' in content:
        print_success("Test file uses correct path to test video")
        return True
    else:
        print_error("Test file has incorrect test video path")
        return False

def validate_test_video():
    """Check if test video exists"""
    print_header("VALIDATING TEST VIDEO")
    
    util_dir = Path(__file__).parent
    project_root = util_dir.parent
    test_video = project_root / 'data' / 'test-video.mp4'
    
    if test_video.exists():
        size_mb = test_video.stat().st_size / (1024 * 1024)
        print_success(f"Test video found: {test_video}")
        print_info(f"Size: {size_mb:.2f} MB")
        return True
    else:
        print_warning(f"Test video not found: {test_video}")
        print_info("Tests requiring video upload will fail")
        return False

def validate_relative_paths():
    """Validate that paths work from project root"""
    print_header("VALIDATING RELATIVE PATH RESOLUTION")
    
    util_dir = Path(__file__).parent
    project_root = util_dir.parent
    
    # Change to project root
    os.chdir(project_root)
    print_info(f"Working directory: {os.getcwd()}")
    
    paths_to_check = [
        'data',
        'uploads',
        'reports',
        'src',
        'util',
        'docs',
    ]
    
    all_accessible = True
    for path_str in paths_to_check:
        path = Path(path_str)
        if path.exists():
            print_success(f"Accessible: {path_str}")
        else:
            print_error(f"Not accessible: {path_str}")
            all_accessible = False
    
    return all_accessible

def main():
    """Run all validations"""
    print(f"\n{Colors.BLUE}{'='*70}")
    print("FACETOHEALTH - PATH VALIDATION")
    print(f"{'='*70}{Colors.END}\n")
    
    results = []
    
    results.append(("Directory Structure", validate_directory_structure()))
    results.append(("Configuration Files", validate_config_files()))
    results.append(("API Paths", validate_api_paths()))
    results.append(("Test Paths", validate_test_paths()))
    results.append(("Test Video", validate_test_video()))
    results.append(("Relative Paths", validate_relative_paths()))
    
    # Summary
    print_header("VALIDATION SUMMARY")
    
    passed = 0
    failed = 0
    
    for check_name, result in results:
        if result:
            print_success(f"{check_name}")
            passed += 1
        else:
            print_error(f"{check_name}")
            failed += 1
    
    total = passed + failed
    success_rate = (passed / total * 100) if total > 0 else 0
    
    print(f"\n{Colors.BLUE}{'='*70}")
    print(f"Total: {passed}/{total} checks passed ({success_rate:.1f}%)")
    print(f"{'='*70}{Colors.END}\n")
    
    if failed == 0:
        print(f"{Colors.GREEN}✅ ALL PATH VALIDATIONS PASSED!{Colors.END}\n")
        return 0
    else:
        print(f"{Colors.RED}❌ {failed} validation(s) failed{Colors.END}\n")
        return 1

if __name__ == "__main__":
    sys.exit(main())
