#!/usr/bin/env python3
"""
Force clear ALL V0 comparison sheets by deleting all data rows.
This script will aggressively clear all V0 output sheets.
"""

import os
import sys
import time

# Add src to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Respect SPREADSHEET_NAME env var if set, otherwise default to DEV
from src.config import get_spreadsheet_name, is_production
if not os.getenv('SPREADSHEET_NAME'):
    os.environ['SPREADSHEET_NAME'] = 'Property_Comparison_Data_DEV'

from src.sheets_manager import SheetsManager


def clear_all_v0_sheets():
    """Force clear all V0 comparison sheets by deleting all data rows"""
    spreadsheet_name = get_spreadsheet_name()
    is_prod = is_production()
    
    print("\n" + "="*80)
    print("FORCE CLEARING ALL V0 COMPARISON SHEETS")
    print("="*80)
    if is_prod:
        print(f"⚠️  TARGETING PRODUCTION SPREADSHEET: {spreadsheet_name}")
    else:
        print(f"📋 Targeting spreadsheet: {spreadsheet_name}")
    print()
    
    try:
        sheets = SheetsManager()
        
        # All V0 comparison sheets (have 3-row headers)
        v0_sheets = [
            'V0_Amber_vs_Uhomes',
            'V0_Amber_vs_Universityliving',
            'V0_Amber_vs_UniAcco',
            'V0_Amber_vs_Casita',
            'V0_Amber_vs_StudentCom',
            'V0_Amber_vs_Apartments',
            'V0_Amber_vs_AccommodationForStudents',
        ]
        
        # Also check for V0_Comparison_Results if it exists
        all_sheets_to_check = v0_sheets + ['V0_Comparison_Results']
        
        cleared_count = 0
        for sheet_name in all_sheets_to_check:
            try:
                print(f"\n📋 Processing {sheet_name}...")
                ws = sheets.workbook.worksheet(sheet_name)
                
                # Get all values to check current state
                all_values = ws.get_all_values()
                total_rows = len(all_values)
                
                print(f"   Current rows: {total_rows}")
                
                if total_rows == 0:
                    print(f"   ℹ️ {sheet_name} is already empty")
                    continue
                
                # Save headers (first 3 rows for V0 sheets, first row for V0_Comparison_Results)
                if sheet_name == 'V0_Comparison_Results':
                    header_rows = 3  # Also has 3-row headers
                else:
                    header_rows = 3
                
                headers = all_values[:header_rows] if total_rows >= header_rows else all_values
                
                # Method 1: Delete all rows from bottom to top
                if total_rows > header_rows:
                    print(f"   Deleting {total_rows - header_rows} data rows...")
                    try:
                        # Delete from bottom to top to avoid index shifting issues
                        ws.delete_rows(header_rows + 1, total_rows)
                        time.sleep(1)
                        print(f"   ✅ Deleted data rows")
                    except Exception as e1:
                        print(f"   ⚠️ Delete rows failed: {str(e1)[:100]}")
                        # Method 2: Clear and restore headers
                        print(f"   Trying clear and restore method...")
                        try:
                            ws.clear()
                            time.sleep(0.5)
                            
                            # Restore headers
                            if headers and len(headers) > 0:
                                # Determine column range
                                max_cols = 0
                                for row in headers:
                                    if row and len(row) > max_cols:
                                        max_cols = len(row)
                                
                                max_cols = min(max(max_cols, 50), 200)  # Between 50 and 200 columns
                                
                                # Convert to column letter
                                col_letter = ''
                                num = max_cols
                                while num > 0:
                                    num -= 1
                                    col_letter = chr(65 + (num % 26)) + col_letter
                                    num //= 26
                                
                                range_end = f"{col_letter}{len(headers)}"
                                ws.update(values=headers, range_name=f'A1:{range_end}')
                                time.sleep(0.5)
                                print(f"   ✅ Cleared and restored {len(headers)} header rows")
                            else:
                                print(f"   ✅ Cleared sheet (no headers to restore)")
                        except Exception as e2:
                            print(f"   ⚠️ Clear and restore failed: {str(e2)[:100]}")
                            # Method 3: Batch clear specific ranges
                            try:
                                print(f"   Trying batch clear method...")
                                if total_rows > header_rows:
                                    clear_range = f"A{header_rows + 1}:ZZ{total_rows}"
                                    ws.batch_clear([clear_range])
                                    time.sleep(0.5)
                                    print(f"   ✅ Batch cleared data rows")
                            except Exception as e3:
                                print(f"   ❌ All methods failed: {str(e3)[:100]}")
                                continue
                else:
                    # Only headers, but let's make sure by clearing and restoring
                    print(f"   Only headers found, ensuring clean state...")
                    try:
                        ws.clear()
                        time.sleep(0.3)
                        if headers and len(headers) > 0:
                            max_cols = max(len(row) for row in headers if row) if headers else 50
                            max_cols = min(max(max_cols, 50), 200)
                            
                            col_letter = ''
                            num = max_cols
                            while num > 0:
                                num -= 1
                                col_letter = chr(65 + (num % 26)) + col_letter
                                num //= 26
                            
                            range_end = f"{col_letter}{len(headers)}"
                            ws.update(values=headers, range_name=f'A1:{range_end}')
                            time.sleep(0.3)
                            print(f"   ✅ Ensured clean state with {len(headers)} header rows")
                    except Exception as e:
                        print(f"   ⚠️ Could not ensure clean state: {str(e)[:100]}")
                
                cleared_count += 1
                
            except Exception as e:
                error_msg = str(e).lower()
                if 'not found' in error_msg or 'does not exist' in error_msg:
                    print(f"   ℹ️ {sheet_name} doesn't exist (will be created when needed)")
                else:
                    print(f"   ⚠️ Error processing {sheet_name}: {str(e)[:150]}")
        
        print("\n" + "="*80)
        print("✅ CLEARING COMPLETE!")
        print("="*80)
        print(f"\n📊 Processed {cleared_count} V0 sheet(s)")
        print("\n📝 Next steps:")
        print("   1. Run extraction: python3 run_extraction_step1.py")
        print("   2. Run comparison: python3 v0_property_comparison.py")
        print()
        
        return True
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == '__main__':
    spreadsheet_name = get_spreadsheet_name()
    is_prod = is_production()
    
    print("⚠️  This will FORCE CLEAR all V0 comparison sheets!")
    print("   All data rows will be deleted, only headers will remain.")
    print()
    
    if is_prod:
        print(f"🚨 WARNING: You are targeting PRODUCTION spreadsheet: {spreadsheet_name}")
        print("   Make sure this is what you want!")
    else:
        print(f"📋 Target spreadsheet: {spreadsheet_name}")
    print()
    
    # Check for --yes flag
    auto_confirm = False
    if len(sys.argv) > 1 and sys.argv[1] == '--yes':
        auto_confirm = True
        print("✅ Auto-confirmed (--yes flag)")
    else:
        # Check if running non-interactively (no TTY)
        try:
            if not sys.stdin.isatty():
                auto_confirm = True
                print("✅ Auto-confirmed (non-interactive mode)")
        except:
            pass
    
    if not auto_confirm:
        try:
            if is_prod:
                response = input(f"⚠️  PRODUCTION MODE: Clear {spreadsheet_name}? (yes/no): ").strip().lower()
            else:
                response = input("Continue? (yes/no): ").strip().lower()
            if response not in ['yes', 'y']:
                print("\n❌ Cancelled. No data was cleared.")
                sys.exit(0)
        except (EOFError, KeyboardInterrupt):
            print("\n⚠️ Non-interactive mode detected. Use --yes flag to auto-confirm.")
            print("Run: python3 clear_all_v0_sheets.py --yes")
            sys.exit(0)
    
    clear_all_v0_sheets()
