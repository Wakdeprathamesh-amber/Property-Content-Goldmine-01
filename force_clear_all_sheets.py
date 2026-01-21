#!/usr/bin/env python3
"""
Force clear ALL data from ALL sheets by deleting rows.
This will completely remove all data rows while preserving headers.
"""

import os
import sys
import time

# Add src to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Set DEV spreadsheet
os.environ['SPREADSHEET_NAME'] = 'Property_Comparison_Data_DEV'

from src.sheets_manager import SheetsManager


def force_clear_all_sheets():
    """Force clear all data by deleting rows"""
    print("\n" + "="*80)
    print("FORCE CLEARING ALL DATA FROM ALL SHEETS")
    print("="*80)
    print()
    
    try:
        sheets = SheetsManager()
        
        # Sheets to clear
        sheets_to_clear = {
            'Input_Properties': 1,  # Keep only header row
            'Raw_Scraped_Data': 1,
            'Content_Extraction': 1,
            'V0_Comparison_Results': 3,  # Keep 3 header rows
            'V0_Amber_vs_Uhomes': 3,
            'V0_Amber_vs_Universityliving': 3,
            'Exclusive_Features': 1,
        }
        
        for sheet_name, header_rows in sheets_to_clear.items():
            print(f"📋 Clearing {sheet_name}...")
            try:
                ws = sheets.workbook.worksheet(sheet_name)
                all_values = ws.get_all_values()
                total_rows = len(all_values)
                
                if total_rows > header_rows:
                    # Save headers first
                    headers = all_values[:header_rows]
                    
                    # Delete all rows from the sheet
                    if total_rows > header_rows:
                        # Delete from bottom to top
                        ws.delete_rows(header_rows + 1, total_rows)
                        time.sleep(1)
                        print(f"  ✅ Deleted {total_rows - header_rows} data rows (kept {header_rows} header row(s))")
                    else:
                        print(f"  ℹ️ Already clear")
                else:
                    print(f"  ℹ️ Already clear (only {total_rows} row(s) present)")
                    
            except Exception as e:
                if 'not found' not in str(e).lower() and 'does not exist' not in str(e).lower():
                    print(f"  ⚠️ Error: {e}")
                else:
                    print(f"  ℹ️ Sheet doesn't exist (will be created when needed)")
        
        print("\n" + "="*80)
        print("✅ ALL DATA FORCE CLEARED!")
        print("="*80)
        print("\n📝 Next steps:")
        print("   1. Add one property to Input_Properties sheet")
        print("   2. Run: python3 run_single_property_test.py <Property_ID>")
        print()
        
        return True
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == '__main__':
    print("⚠️  This will DELETE ALL DATA ROWS from ALL sheets!")
    print("   Headers will be preserved, but all property data will be permanently deleted.")
    print()
    response = input("Continue? (yes/no): ").strip().lower()
    
    if response in ['yes', 'y']:
        force_clear_all_sheets()
    else:
        print("\n❌ Cancelled. No data was cleared.")
        sys.exit(0)

