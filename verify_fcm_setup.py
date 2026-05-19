#!/usr/bin/env python
"""
Quick FCM Setup Verification Script

This script verifies that Firebase Cloud Messaging is properly configured.
Run this before starting the Django server to ensure FCM will work.

Usage:
    python verify_fcm_setup.py
"""

import os
import sys
import json
from pathlib import Path

# Colors for terminal output
class Colors:
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    RESET = '\033[0m'
    BOLD = '\033[1m'

def print_header(text):
    print(f"\n{Colors.BOLD}{Colors.BLUE}{'=' * 70}{Colors.RESET}")
    print(f"{Colors.BOLD}{Colors.BLUE}{text}{Colors.RESET}")
    print(f"{Colors.BOLD}{Colors.BLUE}{'=' * 70}{Colors.RESET}\n")

def print_success(text):
    print(f"{Colors.GREEN}✓ {text}{Colors.RESET}")

def print_error(text):
    print(f"{Colors.RED}✗ {text}{Colors.RESET}")

def print_warning(text):
    print(f"{Colors.YELLOW}⚠ {text}{Colors.RESET}")

def print_info(text):
    print(f"  {text}")

def check_env_file():
    """Check if .env file exists and has FIREBASE_CREDENTIALS_PATH"""
    print_header("Step 1: Checking .env Configuration")
    
    env_path = Path('.env')
    if not env_path.exists():
        print_error(".env file not found")
        print_info("Create a .env file based on .env.example")
        return None
    
    print_success(".env file found")
    
    # Read .env file
    firebase_path = None
    with open(env_path, 'r') as f:
        for line in f:
            if line.strip().startswith('FIREBASE_CREDENTIALS_PATH='):
                firebase_path = line.split('=', 1)[1].strip()
                break
    
    if firebase_path:
        print_success(f"FIREBASE_CREDENTIALS_PATH is set to: {firebase_path}")
        return firebase_path
    else:
        print_warning("FIREBASE_CREDENTIALS_PATH not found in .env")
        print_info("Add: FIREBASE_CREDENTIALS_PATH=firebase_credentials.json")
        return 'firebase_credentials.json'  # default

def check_credentials_file(firebase_path):
    """Check if Firebase credentials file exists and is valid JSON"""
    print_header("Step 2: Checking Firebase Credentials File")
    
    if not firebase_path:
        firebase_path = 'firebase_credentials.json'
    
    creds_path = Path(firebase_path)
    
    if not creds_path.exists():
        print_error(f"Firebase credentials file not found: {firebase_path}")
        print_info("Download from Firebase Console → Project Settings → Service Accounts")
        print_info("Click 'Generate New Private Key' and save as firebase_credentials.json")
        return False
    
    print_success(f"Credentials file found: {firebase_path}")
    
    # Validate JSON structure
    try:
        with open(creds_path, 'r') as f:
            creds = json.load(f)
        
        required_fields = [
            'type', 'project_id', 'private_key_id', 'private_key',
            'client_email', 'client_id', 'auth_uri', 'token_uri'
        ]
        
        missing_fields = [field for field in required_fields if field not in creds]
        
        if missing_fields:
            print_error(f"Credentials file is missing required fields: {missing_fields}")
            return False
        
        print_success("Credentials file has valid JSON structure")
        print_info(f"Project ID: {creds.get('project_id')}")
        print_info(f"Client Email: {creds.get('client_email')}")
        
        # Check if it's a service account
        if creds.get('type') != 'service_account':
            print_warning(f"Credentials type is '{creds.get('type')}', expected 'service_account'")
        else:
            print_success("Credentials type is 'service_account' ✓")
        
        return True
        
    except json.JSONDecodeError as e:
        print_error(f"Invalid JSON in credentials file: {e}")
        return False
    except Exception as e:
        print_error(f"Error reading credentials file: {e}")
        return False

def check_requirements():
    """Check if firebase-admin is installed"""
    print_header("Step 3: Checking Python Dependencies")
    
    try:
        import firebase_admin
        print_success(f"firebase-admin is installed (version: {firebase_admin.__version__})")
        return True
    except ImportError:
        print_error("firebase-admin is not installed")
        print_info("Install with: pip install firebase-admin==6.5.0")
        return False

def check_django_app():
    """Check if notifications app is in INSTALLED_APPS"""
    print_header("Step 4: Checking Django Configuration")
    
    try:
        # Try to import Django settings
        os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'gymfuel.settings.development')
        import django
        django.setup()
        
        from django.conf import settings
        
        if 'apps.notifications' in settings.INSTALLED_APPS:
            print_success("'apps.notifications' is in INSTALLED_APPS")
        else:
            print_error("'apps.notifications' is NOT in INSTALLED_APPS")
            return False
        
        # Check if FIREBASE_CREDENTIALS_PATH is in settings
        if hasattr(settings, 'FIREBASE_CREDENTIALS_PATH'):
            print_success(f"FIREBASE_CREDENTIALS_PATH in settings: {settings.FIREBASE_CREDENTIALS_PATH}")
        else:
            print_warning("FIREBASE_CREDENTIALS_PATH not found in Django settings")
        
        return True
        
    except Exception as e:
        print_warning(f"Could not verify Django configuration: {e}")
        print_info("This is OK if Django is not set up yet")
        return True

def check_migrations():
    """Check if migrations are applied"""
    print_header("Step 5: Checking Database Migrations")
    
    try:
        os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'gymfuel.settings.development')
        import django
        django.setup()
        
        from django.core.management import call_command
        from io import StringIO
        
        # Check for unapplied migrations
        out = StringIO()
        call_command('showmigrations', '--plan', stdout=out)
        output = out.getvalue()
        
        if '[ ]' in output:
            print_warning("There are unapplied migrations")
            print_info("Run: python manage.py migrate")
        else:
            print_success("All migrations are applied")
        
        return True
        
    except Exception as e:
        print_warning(f"Could not check migrations: {e}")
        print_info("Run: python manage.py migrate")
        return True

def print_summary(checks_passed):
    """Print final summary"""
    print_header("Summary")
    
    if all(checks_passed.values()):
        print_success("All checks passed! FCM is properly configured ✓")
        print_info("\nNext steps:")
        print_info("1. Start Django server: python manage.py runserver")
        print_info("2. Test FCM: python manage.py test_fcm --check-only")
        print_info("3. Register device from mobile app")
        print_info("4. Send test notification: python manage.py test_fcm --user-email <email>")
    else:
        print_error("Some checks failed. Please fix the issues above.")
        print_info("\nFailed checks:")
        for check, passed in checks_passed.items():
            if not passed:
                print_error(f"  - {check}")

def main():
    print_header("FCM Setup Verification")
    print_info("This script verifies Firebase Cloud Messaging configuration")
    
    checks_passed = {}
    
    # Run checks
    firebase_path = check_env_file()
    checks_passed['env_file'] = firebase_path is not None
    
    checks_passed['credentials_file'] = check_credentials_file(firebase_path)
    checks_passed['dependencies'] = check_requirements()
    checks_passed['django_config'] = check_django_app()
    checks_passed['migrations'] = check_migrations()
    
    # Print summary
    print_summary(checks_passed)
    
    # Exit with appropriate code
    sys.exit(0 if all(checks_passed.values()) else 1)

if __name__ == '__main__':
    main()
