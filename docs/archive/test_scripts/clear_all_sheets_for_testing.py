#!/usr/bin/env python3
"""
Clear all sheet data for fresh testing
This will:
1. Clear Raw_Scraped_Data (data rows only, keep headers)
2. Clear Content_Extraction (data rows only, keep headers)
3. Clear all V0_Amber_vs_* comparison sheets (data rows only, keep headers)
4. Reset Input_Properties Status to PENDING for all rows (keep URLs)
"""

import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Default to DEV spreadsheet for development/testing
if not os.getenv('SPREADSHEET_NAME'):
    os.environ['SPREADSHEET_NAME'] = 'Property_Comparison_Data_DEV'

def clear_all_sheets():
    """Clear all sheet data while keeping headers"""
    print("\n" + "="*80)
    print("CLEARING ALL SHEET DATA FOR FRESH TESTING")
    print("="*80)
    
    try:
        from src.sheets_manager import SheetsManager
        
        sheets = SheetsManager()
        
        # 1. Clear Raw_Scraped_Data
        print("\n📋 Clearing Raw_Scraped_Data sheet...")
        try:
            raw_ws = sheets.workbook.worksheet('Raw_Scraped_Data')
            raw_values = raw_ws.get_all_values()
            raw_total_rows = len(raw_values)
            
            if raw_total_rows <= 1:
                print("  ℹ️  Raw_Scraped_Data already empty (only header row)")
            else:
                clear_range = f"A2:ZZ{raw_total_rows}"
                raw_ws.batch_clear([clear_range])
                print(f"  ✅ Cleared {raw_total_rows - 1} data rows (kept header row)")
        except Exception as e:
            print(f"  ⚠️  Could not clear Raw_Scraped_Data: {e}")
        
        # 2. Clear Content_Extraction
        print("\n📋 Clearing Content_Extraction sheet...")
        try:
            content_ws = sheets.workbook.worksheet('Content_Extraction')
            content_values = content_ws.get_all_values()
            content_total_rows = len(content_values)
            
            if content_total_rows <= 1:
                print("  ℹ️  Content_Extraction already empty (only header row)")
            else:
                clear_range = f"A2:ZZ{content_total_rows}"
                content_ws.batch_clear([clear_range])
                print(f"  ✅ Cleared {content_total_rows - 1} data rows (kept header row)")
        except Exception as e:
            print(f"  ⚠️  Could not clear Content_Extraction: {e}")
        
        # 3. Clear all V0_Amber_vs_* comparison sheets
        print("\n📋 Clearing comparison sheets...")
        try:
            all_sheets = sheets.get_sheet_names()
            comparison_sheets = [s for s in all_sheets if s.startswith('V0_Amber_vs_')]
            
            if not comparison_sheets:
                print("  ℹ️  No comparison sheets found")
            else:
                for sheet_name in comparison_sheets:
                    try:
                        comp_ws = sheets.workbook.worksheet(sheet_name)
                        comp_values = comp_ws.get_all_values()
                        comp_total_rows = len(comp_values)
                        
                        if comp_total_rows <= 3:
                            print(f"  ℹ️  {sheet_name}: Only header rows (already empty)")
                        else:
                            # Clear from row 4 onwards (keep first 3 header rows)
                            clear_range = f"A4:ZZ{comp_total_rows}"
                            comp_ws.batch_clear([clear_range])
                            print(f"  ✅ {sheet_name}: Cleared {comp_total_rows - 3} data rows (kept 3 header rows)")
                    except Exception as e:
                        print(f"  ⚠️  Could not clear {sheet_name}: {e}")
        except Exception as e:
            print(f"  ⚠️  Could not clear comparison sheets: {e}")
        
        # 4. Reset Input_Properties Status to PENDING
        print("\n📋 Resetting Input_Properties Status to PENDING...")
        try:
            input_ws = sheets.workbook.worksheet('Input_Properties')
            input_df = sheets.read_sheet('Input_Properties')
            headers = input_df.columns.tolist()
            
            if 'Status' not in headers:
                print("  ⚠️  Status column not found in Input_Properties")
            else:
                status_col_idx = headers.index('Status') + 1  # 1-indexed
                updated_count = 0
                
                # Get all rows (skip header)
                all_values = input_ws.get_all_values()
                for row_idx in range(2, len(all_values) + 1):  # Start from row 2 (skip header)
                    current_status = input_ws.cell(row_idx, status_col_idx).value
                    if current_status and str(current_status).strip().upper() not in ['', 'PENDING']:
                        input_ws.update_cell(row_idx, status_col_idx, 'PENDING')
                        updated_count += 1
                
                if updated_count == 0:
                    print("  ℹ️  All properties already have Status = PENDING")
                else:
                    print(f"  ✅ Reset {updated_count} properties to Status = PENDING")
        except Exception as e:
            print(f"  ⚠️  Could not reset Input_Properties Status: {e}")
            import traceback
            traceback.print_exc()
        
        print("\n" + "="*80)
        print("✅ ALL SHEETS CLEARED!")
        print("="*80)
        print("\n📝 Summary:")
        print("   - Raw_Scraped_Data: Cleared (headers kept)")
        print("   - Content_Extraction: Cleared (headers kept)")
        print("   - V0_Amber_vs_* sheets: Cleared (headers kept)")
        print("   - Input_Properties: Status reset to PENDING")
        print("\n💡 You can now run the full pipeline from Google Sheets:")
        print("   1. Click 'Amber AI → Run Comparison'")
        print("   2. Watch the Status column update: PENDING → SCRAPING → EXTRACTING → COMPARING → DONE")
        print("   3. Check the comparison sheets for results")
        print("="*80 + "\n")
        
        return True
        
    except ImportError as e:
        print(f"\n❌ Missing dependencies: {e}")
        print("\nPlease install required packages:")
        print("  pip install pandas gspread google-auth")
        return False
    except Exception as e:
        print(f"\n❌ Error clearing sheets: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """Main function"""
    print("\n⚠️  WARNING: This will clear ALL data from:")
    print("   - Raw_Scraped_Data")
    print("   - Content_Extraction")
    print("   - All V0_Amber_vs_* comparison sheets")
    print("   - Reset Input_Properties Status to PENDING")
    print("\nHeaders will be kept, but all data rows will be deleted.")
    
    # Auto-confirm if --yes flag is provided
    auto_confirm = False
    if len(sys.argv) > 1 and sys.argv[1] == '--yes':
        auto_confirm = True
        print("\n✅ Auto-confirmed (--yes flag)")
    
    if not auto_confirm:
        try:
            response = input("\nContinue? (yes/no): ").strip().lower()
            if response not in ['yes', 'y']:
                print("\nCancelled.")
                return
        except (EOFError, KeyboardInterrupt):
            print("\n⚠️  Non-interactive mode. Use --yes flag to auto-confirm.")
            print("Run: python3 clear_all_sheets_for_testing.py --yes")
            return
    
    success = clear_all_sheets()
    
    if success:
        print("\n✅ Ready for fresh testing!")
    else:
        print("\n❌ Clearing failed. Please check errors above.")

if __name__ == "__main__":
    main()
