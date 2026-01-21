#!/usr/bin/env python3
"""
Reset DEV sheets for clean testing.
Clears all data sheets and re-initializes headers.
"""

import os
import sys
import time

# Add src to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Set DEV spreadsheet
os.environ['SPREADSHEET_NAME'] = 'Property_Comparison_Data_DEV'

from dotenv import load_dotenv
load_dotenv()

from src.sheets_manager import SheetsManager
from v0_property_comparison import V0PropertyComparison


def set_v0_comparison_headers(worksheet, sheet_name: str):
    """
    Set up 3-row hierarchical headers for V0 comparison sheets.
    
    Row 1: Section names (Hero & Media, Offers, Room Types, etc.)
    Row 2: Sub-section names (Images, Videos, Count, Word Count, etc.)
    Row 3: Platform names (Amber, Competitor)
    
    Args:
        worksheet: gspread worksheet object
        sheet_name: Name of the sheet (e.g., 'V0_Amber_vs_UHomes')
    """
    from gspread import utils
    
    # Determine competitor from sheet name
    # V0_Amber_vs_UHomes -> UHomes
    # V0_Amber_vs_UniversityLiving -> UniversityLiving
    competitor = 'UHomes'  # Default
    if 'UniversityLiving' in sheet_name:
        competitor = 'University Living'
    elif 'UniAcco' in sheet_name:
        competitor = 'UniAcco'
    elif 'Casita' in sheet_name:
        competitor = 'Casita'
    elif 'StudentCom' in sheet_name:
        competitor = 'Student.com'
    elif 'Apartments' in sheet_name:
        competitor = 'Apartments'
    elif 'AccommodationForStudents' in sheet_name:
        competitor = 'Accommodation For Students'
    elif 'UHomes' in sheet_name:
        competitor = 'UHomes'
    
    # Use V0PropertyComparison to get hierarchical headers
    comparator = V0PropertyComparison()
    row1_sections, row2_subsections, row3_platforms, merge_ranges, row2_merge_ranges = comparator._get_hierarchical_headers(competitor)
    
    # Ensure all rows have same length
    max_len = max(len(row1_sections), len(row2_subsections), len(row3_platforms))
    
    # Pad rows to same length with empty strings
    row1_padded = list(row1_sections) + [''] * (max_len - len(row1_sections))
    row2_padded = list(row2_subsections) + [''] * (max_len - len(row2_subsections))
    row3_padded = list(row3_platforms) + [''] * (max_len - len(row3_platforms))
    
    # Ensure all values are strings (not None)
    row1_clean = [str(v) if v is not None else '' for v in row1_padded]
    row2_clean = [str(v) if v is not None else '' for v in row2_padded]
    row3_clean = [str(v) if v is not None else '' for v in row3_padded]
    
    # Write 3-row headers all at once
    range_end = utils.rowcol_to_a1(3, max_len)
    headers = [row1_clean, row2_clean, row3_clean]
    
    worksheet.update(values=headers, range_name=f'A1:{range_end}')
    time.sleep(1)  # Wait for write to complete
    
    # Merge cells for section headers (row 1)
    merged_count = 0
    for merge_info in merge_ranges:
        start_col = merge_info['start_col']
        end_col = merge_info['end_col']
        row = merge_info['row']
        
        # Skip single column sections
        if merge_info.get('single_column') or end_col <= start_col:
            continue
        
        try:
            if merge_info.get('span_rows'):
                # Merge across 3 rows (for Total Improvement Areas)
                start_cell = utils.rowcol_to_a1(row, start_col)
                end_cell = utils.rowcol_to_a1(row + 2, end_col)
                worksheet.merge_cells(f'{start_cell}:{end_cell}')
            else:
                # Merge across columns in row 1 only
                start_cell = utils.rowcol_to_a1(row, start_col)
                end_cell = utils.rowcol_to_a1(row, end_col)
                worksheet.merge_cells(f'{start_cell}:{end_cell}')
            merged_count += 1
            time.sleep(0.3)  # Small delay between merges
        except Exception as e:
            pass  # Continue with other merges if one fails
    
    # Merge cells for sub-section headers (row 2)
    merged_row2_count = 0
    for merge_info in row2_merge_ranges:
        start_col = merge_info['start_col']
        end_col = merge_info['end_col']
        row = merge_info['row']
        
        try:
            start_cell = utils.rowcol_to_a1(row, start_col)
            end_cell = utils.rowcol_to_a1(row, end_col)
            worksheet.merge_cells(f'{start_cell}:{end_cell}')
            merged_row2_count += 1
            time.sleep(0.3)
        except Exception as e:
            pass  # Continue if merge fails
    
    print(f"   ✅ Set 3-row hierarchical headers ({len(row3_clean)} columns)")
    print(f"   ✅ Merged {merged_count} section headers (Row 1)")
    print(f"   ✅ Merged {merged_row2_count} sub-section headers (Row 2)")


def reset_dev_sheets():
    """Reset all data sheets in DEV environment."""
    print("=" * 80)
    print("RESETTING DEV SHEETS")
    print("=" * 80)
    
    sheets = SheetsManager()
    
    # Sheets to clear (preserve Input_Properties data but clear others)
    sheets_to_clear = [
        'Raw_Scraped_Data',
        'Content_Extraction',
        'V0_Amber_vs_UHomes',
        'V0_Amber_vs_UniversityLiving',
        'V0_Amber_vs_UniAcco',
        'V0_Amber_vs_Casita',
        'V0_Amber_vs_StudentCom',
        'V0_Amber_vs_Apartments',
        'V0_Amber_vs_AccommodationForStudents'
    ]
    
    # Headers for each sheet
    raw_scraped_headers = [
        'Property_ID', 'Platform', 'Property_Name', 'City', 'Country',
        'Markdown_Content', 'Raw_JSON_Data', 'Metadata_JSON',
        'Hero_Features_JSON', 'Payment_Details_JSON', 'Offers_JSON',
        'Nearby_Properties_JSON', 'Room_Types_JSON', 'Property_Metadata_JSON',
        'Videos_JSON', 'Virtual_Tours_JSON', 'Images_Count', 'Images_URLs',
        'Videos_Count', 'Virtual_Tours_Count', 'Links_Count', 'Word_Count',
        'Scraper_Used', 'Scraped_At', 'Status'
    ]
    
    content_extraction_headers = [
        'Property_ID', 'Platform', 'Property_Name', 'Section_Name',
        'Content_JSON', 'Item_Count', 'Word_Count', 'Image_Count',
        'Video_Count', 'Virtual_Tour_Count', 'Tenancy_Count',
        'Room_Category_Count', 'Has_Content', 'Extracted_At'
    ]
    
    for sheet_name in sheets_to_clear:
        print(f"\n📋 Processing {sheet_name}...")
        try:
            # Try to get the worksheet
            try:
                worksheet = sheets.workbook.worksheet(sheet_name)
                
                # Clear all data
                worksheet.clear()
                print(f"   ✅ Cleared {sheet_name}")
                time.sleep(1)
                
                # Set appropriate headers
                if sheet_name == 'Raw_Scraped_Data':
                    worksheet.update('A1', [raw_scraped_headers])
                    print(f"   ✅ Set {len(raw_scraped_headers)} headers")
                elif sheet_name == 'Content_Extraction':
                    worksheet.update('A1', [content_extraction_headers])
                    print(f"   ✅ Set {len(content_extraction_headers)} headers")
                else:
                    # V0 comparison sheets - set up 3-row hierarchical headers
                    set_v0_comparison_headers(worksheet, sheet_name)
                
                time.sleep(0.5)
                
            except Exception as e:
                if 'WorksheetNotFound' in str(type(e).__name__) or 'not found' in str(e).lower():
                    print(f"   ℹ️  Sheet doesn't exist, skipping")
                else:
                    print(f"   ⚠️  Error: {e}")
                    
        except Exception as e:
            print(f"   ❌ Error processing {sheet_name}: {e}")
    
    # Reset Input_Properties status to 'pending' for re-processing
    print(f"\n📋 Resetting Input_Properties status...")
    try:
        input_worksheet = sheets.workbook.worksheet('Input_Properties')
        
        # Get all values
        all_values = input_worksheet.get_all_values()
        if len(all_values) > 1:
            # Find Status column
            headers = all_values[0]
            if 'Status' in headers:
                status_col_idx = headers.index('Status') + 1  # 1-indexed
                
                # Update all rows (except header)
                for row_num in range(2, len(all_values) + 1):
                    input_worksheet.update_cell(row_num, status_col_idx, 'pending')
                    time.sleep(0.3)
                
                print(f"   ✅ Reset {len(all_values) - 1} properties to 'pending' status")
            else:
                print(f"   ⚠️  Status column not found")
        else:
            print(f"   ℹ️  No data rows to reset")
            
    except Exception as e:
        print(f"   ❌ Error resetting Input_Properties: {e}")
    
    print("\n" + "=" * 80)
    print("RESET COMPLETE")
    print("=" * 80)
    print("\nNext steps:")
    print("1. Run scraper: python3 run_scraper_api_only.py")
    print("2. Run extraction: python3 run_extraction_step1.py")
    print("3. Run comparison: python3 v0_property_comparison.py")
    print("=" * 80)


if __name__ == "__main__":
    reset_dev_sheets()

