#!/usr/bin/env python3
"""
Comprehensive System Readiness Check
Checks dependencies, configuration, and Google Sheets connection
"""

import sys
import os
from pathlib import Path

print("\n" + "="*70)
print("SYSTEM READINESS CHECK")
print("="*70)

all_checks_passed = True

# 1. Check Python version
print("\n📦 Python Environment:")
try:
    python_version = sys.version_info
    print(f"✅ Python {python_version.major}.{python_version.minor}.{python_version.micro}")
    if python_version.major < 3 or (python_version.major == 3 and python_version.minor < 8):
        print("⚠️  Python 3.8+ recommended")
        all_checks_passed = False
except Exception as e:
    print(f"❌ Error checking Python version: {e}")
    all_checks_passed = False

# 2. Check core dependencies
print("\n📦 Core Dependencies:")
required_packages = {
    'selenium': 'selenium',
    'bs4': 'beautifulsoup4',
    'gspread': 'gspread',
    'pandas': 'pandas',
    'requests': 'requests',
    'openai': 'openai',
    'anthropic': 'anthropic',
}

missing_packages = []
for module_name, package_name in required_packages.items():
    try:
        __import__(module_name)
        print(f"✅ {package_name}")
    except ImportError:
        print(f"❌ {package_name} - MISSING")
        missing_packages.append(package_name)
        all_checks_passed = False

# Optional packages
print("\n📦 Optional Dependencies:")
optional_packages = {
    'undetected_chromedriver': 'undetected-chromedriver',
}

for module_name, package_name in optional_packages.items():
    try:
        __import__(module_name)
        print(f"✅ {package_name}")
    except ImportError:
        print(f"⚠️  {package_name} (optional - will use regular Chrome driver)")

# 3. Check configuration files
print("\n🔧 Configuration Files:")
config_checks = {
    'credentials.json': 'Google Sheets credentials',
    '.env': 'Environment variables (optional)',
}

for file_path, description in config_checks.items():
    if os.path.exists(file_path):
        print(f"✅ {description} found ({file_path})")
    else:
        if file_path == '.env':
            print(f"⚠️  {description} not found ({file_path}) - optional")
        else:
            print(f"❌ {description} missing ({file_path})")
            if file_path == 'credentials.json':
                all_checks_passed = False

# 4. Check source files
print("\n📁 Source Files:")
source_files = [
    'src/sheets_manager.py',
    'src/rule_based_extractor.py',
    'src/scrapers/amber_api_scraper.py',
    'run_scraper_api_only.py',
    'run_extraction_step1.py',
    'v0_property_comparison.py',
]

for file_path in source_files:
    if os.path.exists(file_path):
        print(f"✅ {file_path}")
    else:
        print(f"❌ {file_path} - MISSING")
        all_checks_passed = False

# 5. Try to connect to Google Sheets (if credentials exist)
print("\n🔗 Google Sheets Connection:")
if os.path.exists('credentials.json'):
    try:
        from src.sheets_manager import SheetsManager
        from src.config import get_spreadsheet_name
        
        spreadsheet_name = get_spreadsheet_name()
        print(f"   Attempting to connect to: {spreadsheet_name}...")
        
        sheets = SheetsManager()
        print(f"✅ Connected to Google Sheet: {spreadsheet_name}")
        
        # Try to read Input_Properties sheet
        try:
            df = sheets.read_sheet('Input_Properties')
            print(f"✅ Input_Properties sheet accessible")
            
            if not df.empty:
                print(f"\n📋 Found {len(df)} property(ies) in Input_Properties:")
                print("   " + "-"*66)
                
                # Show key columns if they exist
                cols_to_show = ['Property_ID', 'Status']
                url_cols = [col for col in df.columns if 'URL' in col.upper()]
                cols_to_show.extend(url_cols[:3])  # Show first 3 URL columns
                
                for idx, row in df.iterrows():
                    print(f"   Row {idx + 2}:")
                    for col in cols_to_show:
                        if col in df.columns:
                            value = str(row.get(col, ''))
                            if value:
                                # Truncate long URLs
                                if len(value) > 60:
                                    value = value[:57] + "..."
                                print(f"      {col}: {value}")
                    print()
                
                # Count by status
                if 'Status' in df.columns:
                    try:
                        import pandas as pd
                        status_counts = df['Status'].value_counts()
                        print("   Status Summary:")
                        for status, count in status_counts.items():
                            status_str = str(status) if pd.notna(status) else '(empty)'
                            print(f"      {status_str}: {count}")
                    except Exception as e:
                        print(f"   Status Summary: (could not generate: {e})")
                
                # Check for PENDING properties
                if 'Status' in df.columns:
                    pending = df[df['Status'].astype(str).str.upper().str.strip() == 'PENDING']
                    if len(pending) > 0:
                        print(f"\n   ✅ Found {len(pending)} PENDING property(ies) ready to process")
                    else:
                        print(f"\n   ⚠️  No PENDING properties found. Add properties with Status='PENDING' to process them.")
            else:
                print("   ⚠️  Input_Properties sheet is empty")
                print("   💡 Add properties with columns: Property_ID, Amber_URL, Status")
                
        except Exception as e:
            print(f"   ⚠️  Could not read Input_Properties sheet: {e}")
            all_checks_passed = False
            
    except ImportError as e:
        print(f"   ❌ Could not import SheetsManager: {e}")
        all_checks_passed = False
    except Exception as e:
        print(f"   ❌ Could not connect to Google Sheets: {e}")
        print(f"      Error: {str(e)[:200]}")
        all_checks_passed = False
else:
    print("   ⚠️  credentials.json not found - skipping Google Sheets check")

# 6. Check environment variables
print("\n🔐 Environment Variables:")
env_vars = {
    'SPREADSHEET_NAME': 'Spreadsheet name (optional - defaults to DEV)',
    'OPENAI_API_KEY': 'OpenAI API key (optional - for AI validation)',
    'ANTHROPIC_API_KEY': 'Anthropic API key (optional - for AI validation)',
}

for var_name, description in env_vars.items():
    value = os.getenv(var_name)
    if value:
        # Mask sensitive values
        if 'KEY' in var_name:
            masked = value[:8] + "..." if len(value) > 8 else "***"
            print(f"✅ {description}: {masked}")
        else:
            print(f"✅ {description}: {value}")
    else:
        print(f"⚠️  {description} not set (optional)")

# Summary
print("\n" + "="*70)
if all_checks_passed:
    print("✅ SYSTEM READY!")
    print("\n💡 Next Steps:")
    print("   1. Ensure properties are added to Input_Properties sheet")
    print("   2. Set Status='PENDING' for properties to process")
    print("   3. Run: python3 run_scraper_api_only.py")
else:
    print("⚠️  SYSTEM NOT FULLY READY")
    if missing_packages:
        print(f"\n💡 Install missing packages:")
        print(f"   pip3 install {' '.join(missing_packages)}")
        print(f"   OR: pip3 install -r requirements.txt")
    if not os.path.exists('credentials.json'):
        print(f"\n💡 Add credentials.json file for Google Sheets access")

print("="*70 + "\n")

# Import pandas for the status summary if needed
try:
    import pandas as pd
except ImportError:
    pass

sys.exit(0 if all_checks_passed else 1)
