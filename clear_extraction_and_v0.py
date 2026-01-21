#!/usr/bin/env python3
"""
Clear only Content_Extraction and V0 comparison sheets, preserving Raw_Scraped_Data.
Use this when you want to re-run extraction and comparison without re-scraping.
"""

import os
import sys
import time

# Add src to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Respect SPREADSHEET_NAME env var if set, otherwise default to DEV
from src.config import get_spreadsheet_name, is_production, PROD_SPREADSHEET
if not os.getenv('SPREADSHEET_NAME'):
    os.environ['SPREADSHEET_NAME'] = 'Property_Comparison_Data_DEV'

from src.sheets_manager import SheetsManager


def clear_extraction_and_v0():
    """Clear Content_Extraction and all V0 comparison sheets, preserving headers"""
    spreadsheet_name = get_spreadsheet_name()
    is_prod = is_production()
    
    print("\n" + "="*80)
    print("CLEARING CONTENT_EXTRACTION AND V0 COMPARISON SHEETS")
    print("="*80)
    if is_prod:
        print(f"⚠️  TARGETING PRODUCTION SPREADSHEET: {spreadsheet_name}")
    else:
        print(f"📋 Targeting spreadsheet: {spreadsheet_name}")
    print("ℹ️  Raw_Scraped_Data will be preserved")
    print()
    
    try:
        sheets = SheetsManager()
        
        # V0 comparison sheets (have 3-row headers)
        v0_sheets = [
            'V0_Amber_vs_Uhomes',
            'V0_Amber_vs_Universityliving',
            'V0_Amber_vs_UniAcco',
            'V0_Amber_vs_Casita',
            'V0_Amber_vs_StudentCom',
            'V0_Amber_vs_Apartments',
            'V0_Amber_vs_AccommodationForStudents',
        ]
        
        # Clear Content_Extraction
        print("📋 Clearing Content_Extraction sheet...")
        try:
            ws = sheets.workbook.worksheet('Content_Extraction')
            all_values = ws.get_all_values()
            headers = all_values[0] if len(all_values) > 0 else []
            total_rows = len(all_values)
            
            if total_rows > 1:
                # Clear all data rows
                clear_range = f"A2:ZZ{total_rows}"
                ws.batch_clear([clear_range])
                time.sleep(0.3)
                # Try to delete rows
                try:
                    if total_rows > 1:
                        ws.delete_rows(2, total_rows)
                except:
                    pass
                print(f"  ✅ Cleared all data rows (kept {len(headers)} header columns)")
            else:
                print("  ℹ️ Already empty")
        except Exception as e:
            print(f"  ⚠️ Error: {e}")
        
        # Clear all V0 comparison sheets (3-row headers each)
        print("\n📋 Clearing V0 comparison sheets...")
        cleared_count = 0
        for sheet_name in v0_sheets:
            try:
                ws = sheets.workbook.worksheet(sheet_name)
                all_values = ws.get_all_values()
                total_rows = len(all_values)
                
                if total_rows >= 3:
                    # Save headers (first 3 rows)
                    headers = all_values[:3] if total_rows >= 3 else []
                    
                    # Clear everything first
                    ws.clear()
                    time.sleep(0.5)
                    
                    # Re-write headers if we have them
                    if headers and len(headers) == 3:
                        # Determine the range based on header width
                        max_cols = max(len(row) for row in headers if row) if headers else 50
                        max_cols = min(max(max_cols, 50), 100)  # Between 50 and 100 columns
                        
                        # Convert column number to letter (e.g., 26 -> Z, 27 -> AA)
                        col_letter = ''
                        num = max_cols
                        while num > 0:
                            num -= 1
                            col_letter = chr(65 + (num % 26)) + col_letter
                            num //= 26
                        
                        range_end = f"{col_letter}3"
                        ws.update(values=headers, range_name=f'A1:{range_end}')
                        print(f"  ✅ Cleared {sheet_name} (re-created 3 header rows, {total_rows - 3} data rows removed)")
                    else:
                        print(f"  ✅ Cleared {sheet_name} (sheet was empty or had no headers)")
                    cleared_count += 1
                elif total_rows > 0:
                    # Less than 3 rows, clear everything
                    ws.clear()
                    time.sleep(0.3)
                    print(f"  ✅ Cleared {sheet_name} (had {total_rows} rows)")
                    cleared_count += 1
                else:
                    print(f"  ℹ️ {sheet_name} already empty")
            except Exception as e:
                error_msg = str(e).lower()
                # Sheet might not exist, that's okay
                if 'not found' in error_msg or 'does not exist' in error_msg:
                    print(f"  ℹ️ {sheet_name} doesn't exist (will be created when needed)")
                else:
                    # Try to clear anyway even if there's an error reading
                    try:
                        ws = sheets.workbook.worksheet(sheet_name)
                        ws.clear()
                        time.sleep(0.3)
                        print(f"  ✅ Force-cleared {sheet_name} (had error reading: {str(e)[:50]})")
                        cleared_count += 1
                    except Exception as e2:
                        print(f"  ⚠️ {sheet_name}: Could not clear - {str(e2)[:100]}")
        
        print("\n" + "="*80)
        print("✅ CLEARING COMPLETE!")
        print("="*80)
        print(f"\n📊 Cleared {cleared_count} V0 comparison sheet(s)")
        print("📋 Cleared Content_Extraction sheet")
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
    
    print("⚠️  This will clear Content_Extraction and all V0 comparison sheets!")
    print("   Raw_Scraped_Data will be preserved.")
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
            print("Run: python3 clear_extraction_and_v0.py --yes")
            sys.exit(0)
    
    clear_extraction_and_v0()
