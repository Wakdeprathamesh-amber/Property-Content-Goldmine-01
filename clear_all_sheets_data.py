#!/usr/bin/env python3
"""
Clear ALL data from ALL sheets, keeping only headers.
This allows starting fresh with one property at a time.
"""

import os
import sys
import time

# Add src to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Set DEV spreadsheet
os.environ['SPREADSHEET_NAME'] = 'Property_Comparison_Data_DEV'

from src.sheets_manager import SheetsManager
from v0_property_comparison import V0PropertyComparison


def clear_all_sheets_data():
    """Clear all data from all sheets, preserving headers where applicable"""
    print("\n" + "="*80)
    print("CLEARING ALL DATA FROM ALL SHEETS")
    print("="*80)
    print()
    
    try:
        sheets = SheetsManager()
        
        # Sheets that need data cleared but headers kept
        data_sheets = [
            'Input_Properties',
            'Raw_Scraped_Data',
            'Content_Extraction',
            'V0_Comparison_Results',
        ]
        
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
        
        # Sheets to preserve (configuration)
        preserve_sheets = ['AI_Prompts']
        
        # Clear Input_Properties
        print("📋 Clearing Input_Properties sheet...")
        try:
            ws = sheets.workbook.worksheet('Input_Properties')
            all_values = ws.get_all_values()
            # Get headers before clearing
            headers = all_values[0] if len(all_values) > 0 else []
            
            # Completely clear the sheet (including formatting)
            ws.clear()
            time.sleep(0.5)
            
            # Unmerge all cells
            try:
                ws.unmerge_cells(ws.get_all_values() or [])
            except:
                pass  # May not have merges
            
            # Write back just headers
            if headers and any(str(h).strip() for h in headers if h):
                ws.update(values=[headers], range_name='A1')
                print(f"  ✅ Completely cleared, re-created headers ({len(headers)} columns)")
            else:
                print("  ✅ Completely cleared (no headers found)")
            time.sleep(0.5)
        except Exception as e:
            print(f"  ⚠️ Error: {e}")
        
        # Clear Raw_Scraped_Data
        print("\n📋 Clearing Raw_Scraped_Data sheet...")
        try:
            ws = sheets.workbook.worksheet('Raw_Scraped_Data')
            all_values = ws.get_all_values()
            headers = all_values[0] if len(all_values) > 0 else []
            
            # Get total rows and columns
            total_rows = len(all_values)
            if total_rows > 1:
                # Clear all data rows
                clear_range = f"A2:ZZ{total_rows}"
                ws.batch_clear([clear_range])
                time.sleep(0.3)
                # Also try to delete rows if possible
                try:
                    # Delete rows from bottom to top to avoid index shifting
                    if total_rows > 1:
                        ws.delete_rows(2, total_rows)
                except:
                    pass  # May not have permission or rows already deleted
                print(f"  ✅ Cleared all data rows (kept {len(headers)} header columns)")
            else:
                print("  ℹ️ Already empty")
        except Exception as e:
            print(f"  ⚠️ Error: {e}")
        
        # Clear Content_Extraction
        print("\n📋 Clearing Content_Extraction sheet...")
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
        
        # Clear V0_Comparison_Results (3-row headers)
        print("\n📋 Clearing V0_Comparison_Results sheet...")
        try:
            ws = sheets.workbook.worksheet('V0_Comparison_Results')
            all_values = ws.get_all_values()
            total_rows = len(all_values)
            
            if total_rows > 3:
                # Save headers
                headers = all_values[:3]
                # Clear everything
                ws.clear()
                time.sleep(0.5)
                # Re-write headers
                if headers:
                    range_end = f"ZZ{len(headers)}"
                    ws.update(values=headers, range_name=f'A1:{range_end}')
                print(f"  ✅ Completely cleared and re-created 3 header rows")
            else:
                print("  ℹ️ Already empty (only headers)")
        except Exception as e:
            print(f"  ⚠️ Error: {e}")
        
        # Clear all V0 comparison sheets (3-row headers each)
        print("\n📋 Clearing V0 comparison sheets...")
        for sheet_name in v0_sheets:
            try:
                ws = sheets.workbook.worksheet(sheet_name)
                all_values = ws.get_all_values()
                total_rows = len(all_values)
                
                if total_rows > 3:
                    # Save headers
                    headers = all_values[:3]
                    # Clear everything
                    ws.clear()
                    time.sleep(0.5)
                    # Re-write headers
                    if headers:
                        range_end = f"ZZ{min(len(headers[0]) if headers[0] else 50, 100)}"
                        ws.update(values=headers, range_name=f'A1:{range_end}')
                    print(f"  ✅ Completely cleared and re-created {sheet_name} (3 header rows)")
                else:
                    print(f"  ℹ️ {sheet_name} already empty")
            except Exception as e:
                # Sheet might not exist, that's okay
                if 'not found' not in str(e).lower() and 'does not exist' not in str(e).lower():
                    print(f"  ⚠️ {sheet_name}: {e}")
                else:
                    print(f"  ℹ️ {sheet_name} doesn't exist (will be created when needed)")
        
        # Clear Exclusive_Features if it exists
        print("\n📋 Clearing Exclusive_Features sheet...")
        try:
            ws = sheets.workbook.worksheet('Exclusive_Features')
            all_values = ws.get_all_values()
            if len(all_values) > 1:
                headers = all_values[0]
                clear_range = f"A2:ZZ{len(all_values)}"
                ws.batch_clear([clear_range])
                print(f"  ✅ Cleared data rows (kept {len(headers)} header columns)")
            else:
                print("  ℹ️ Already empty")
        except Exception as e:
            if 'not found' not in str(e).lower():
                print(f"  ⚠️ Error: {e}")
            else:
                print("  ℹ️ Sheet doesn't exist")
        
        print("\n" + "="*80)
        print("✅ ALL DATA CLEARED!")
        print("="*80)
        print("\n📝 Preserved sheets (configuration):")
        for sheet in preserve_sheets:
            print(f"   - {sheet}")
        print("\n📝 Ready for fresh data!")
        print("   Next steps:")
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
    print("⚠️  This will clear ALL data from ALL sheets!")
    print("   Headers will be preserved, but all property data will be deleted.")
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
            response = input("Continue? (yes/no): ").strip().lower()
            if response not in ['yes', 'y']:
                print("\n❌ Cancelled. No data was cleared.")
                sys.exit(0)
        except (EOFError, KeyboardInterrupt):
            print("\n⚠️ Non-interactive mode detected. Use --yes flag to auto-confirm.")
            print("Run: python3 clear_all_sheets_data.py --yes")
            sys.exit(0)
    
    clear_all_sheets_data()

