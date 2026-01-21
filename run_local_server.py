#!/usr/bin/env python3
"""
Run the FastAPI server locally for testing with ngrok
"""

import os
import sys
import uvicorn
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Set default to DEV spreadsheet if not set
if not os.getenv('SPREADSHEET_NAME'):
    os.environ['SPREADSHEET_NAME'] = 'Property_Comparison_Data_DEV'

# Set default SHARED_SECRET for local testing if not set
if not os.getenv('SHARED_SECRET'):
    os.environ['SHARED_SECRET'] = 'amber-comparison'
    print("⚠️  Using default SHARED_SECRET='amber-comparison' for local testing")
    print("   Set SHARED_SECRET in .env file to override\n")

if __name__ == "__main__":
    port = int(os.getenv('PORT', 8000))
    host = os.getenv('HOST', '0.0.0.0')
    
    print("="*80)
    print("Starting Local FastAPI Server")
    print("="*80)
    print(f"Host: {host}")
    print(f"Port: {port}")
    print(f"Spreadsheet: {os.getenv('SPREADSHEET_NAME', 'Property_Comparison_Data_DEV')}")
    print(f"Secret: {os.getenv('SHARED_SECRET', 'amber-comparison')[:10]}...")
    print("\n💡 Next steps:")
    print("   1. Install ngrok: brew install ngrok (or download from ngrok.com)")
    print("   2. In another terminal, run: ngrok http 8000")
    print("   3. Copy the ngrok HTTPS URL (e.g., https://abc123.ngrok.io)")
    print("   4. Update your Google Apps Script with the ngrok URL")
    print("="*80)
    print()
    
    uvicorn.run(
        "app:app",
        host=host,
        port=port,
        reload=True,  # Auto-reload on code changes
        log_level="info"
    )
