#!/usr/bin/env python3
"""
Clear specific V0 comparison sheets that still have data
"""

import os
import sys
import time

# Add src to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Set DEV spreadsheet
os.environ['SPREADSHEET_NAME'] = 'Property_Comparison_Data_DEV'

from src.sheets_manager import SheetsManager


def clear_specific_v0_sheets():
    """Clear specific V0 comparison sheets"""
    print("\n" + "="*80)
    print("CLEARING SPECIFIC V0 COMPARISON SHEETS")
    print("="*80)
    print(f"📋 Targeting spreadsheet: {os.getenv('SPREADSHEET_NAME')}")
    print()
    
    try:
        sheets = SheetsManager()
        
        # Specific sheets to clear
        sheets_to_clear = [
            'V0_Amber_vs_Uhomes',
            'V0_Amber_vs_Universityliving',
        ]
        
        for sheet_name in sheets_to_clear:
            print(f"📋 Clearing {sheet_name}...")
            try:
                ws = sheets.workbook.worksheet(sheet_name)
                all_values = ws.get_all_values()
                total_rows = len(all_values)
                
                print(f"  Found {total_rows} rows")
                
                if total_rows > 3:
                    # Save headers (first 3 rows)
                    headers = all_values[:3]
                    print(f"  Saving {len(headers)} header rows...")
                    
                    # Clear everything
                    print("  Clearing all data...")
                    ws.clear()
                    time.sleep(0.5)
                    
                    # Re-write headers
                    if headers and len(headers) > 0:
                        # Determine the range based on the widest header row
                        max_cols = max(len(row) for row in headers if row) if headers else 50
                        range_end = f"{chr(ord('A') + min(max_cols - 1, 25))}{len(headers)}"
                        if max_cols > 26:
                            # Handle columns beyond Z (AA, AB, etc.)
                            col_letter = chr(ord('A') + (max_cols - 1) % 26)
                            range_end = f"{col_letter}{len(headers)}"
                        
                        # Use a safer range
                        range_end = f"ZZ{len(headers)}"
                        ws.update(values=headers, range_name=f'A1:{range_end}')
                        print(f"  ✅ Cleared {sheet_name} (re-created {len(headers)} header rows)")
                    else:
                        print(f"  ⚠️ No headers found to restore")
                elif total_rows > 0:
                    # Has some rows but <= 3, might just be headers
                    print(f"  ℹ️ Only {total_rows} row(s) found (likely just headers)")
                    # Still clear and re-create headers if they exist
                    if total_rows >= 1:
                        headers = all_values[:min(3, total_rows)]
                        ws.clear()
                        time.sleep(0.5)
                        if headers:
                            ws.update(values=headers, range_name=f'A1:ZZ{len(headers)}')
                            print(f"  ✅ Re-created {len(headers)} header row(s)")
                else:
                    print(f"  ℹ️ Sheet is already empty")
                    
            except Exception as e:
                print(f"  ❌ Error clearing {sheet_name}: {e}")
                import traceback
                traceback.print_exc()
        
        print("\n" + "="*80)
        print("✅ CLEARING COMPLETE!")
        print("="*80)
        
        return True
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == '__main__':
    clear_specific_v0_sheets()
