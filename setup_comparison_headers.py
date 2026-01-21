"""
Set up 3-row hierarchical headers for ALL comparison sheets.
This ensures all V0_Amber_vs_{Competitor} sheets have the proper structure.
"""

import os
import time
import logging

# Default to DEV spreadsheet
if not os.getenv('SPREADSHEET_NAME'):
    os.environ['SPREADSHEET_NAME'] = 'Property_Comparison_Data_DEV'

from src.sheets_manager import SheetsManager
from gspread import utils

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# All competitors
COMPETITORS = [
    'UHomes',
    'UniversityLiving', 
    'UniAcco',
    'Casita',
    'StudentCom',
    'Apartments',
    'AccommodationForStudents'
]


def get_hierarchical_headers(competitor: str = 'Competitor'):
    """
    Generate 3-row hierarchical headers for comparison sheets.
    Returns: (row1_sections, row2_subsections, row3_platforms, merge_ranges, row2_merge_ranges)
    """
    comp_display = competitor
    
    row1 = []  # Main section headers
    row2 = []  # Sub-section headers  
    row3 = []  # Individual column headers (Amber/Competitor)
    merge_ranges = []  # For row 1 merges
    row2_merge_ranges = []  # For row 2 merges
    
    current_col = 0
    
    # Property identifiers (3 columns, each spans 3 rows)
    for col_name in ['Property_ID', 'Property_Name', 'Link']:
        row1.append(col_name)
        row2.append('')
        row3.append('')
        merge_ranges.append({
            'section': col_name,
            'start_col': current_col + 1,
            'end_col': current_col + 1,
            'row': 1,
            'span_rows': True
        })
        current_col += 1
    
    # Hero & Media section
    section_start = current_col
    subsections = ['Images', 'Videos', 'Virtual Tours']
    for sub in subsections:
        sub_start = current_col
        row2.extend([sub, ''])
        row3.extend(['Amber', comp_display])
        row2_merge_ranges.append({
            'subsection': sub,
            'start_col': sub_start + 1,
            'end_col': sub_start + 2,
            'row': 2
        })
        current_col += 2
    merge_ranges.append({
        'section': 'Hero & Media',
        'start_col': section_start + 1,
        'end_col': current_col,
        'row': 1
    })
    row1.extend(['Hero & Media'] * (current_col - section_start))
    
    # Offers section
    section_start = current_col
    sub_start = current_col
    row2.extend(['Count', ''])
    row3.extend(['Amber', comp_display])
    row2_merge_ranges.append({
        'subsection': 'Count',
        'start_col': sub_start + 1,
        'end_col': sub_start + 2,
        'row': 2
    })
    current_col += 2
    merge_ranges.append({
        'section': 'Offers',
        'start_col': section_start + 1,
        'end_col': current_col,
        'row': 1
    })
    row1.extend(['Offers'] * (current_col - section_start))
    
    # About Property section
    section_start = current_col
    sub_start = current_col
    row2.extend(['Word Count', ''])
    row3.extend(['Amber', comp_display])
    row2_merge_ranges.append({
        'subsection': 'Word Count',
        'start_col': sub_start + 1,
        'end_col': sub_start + 2,
        'row': 2
    })
    current_col += 2
    row2.append('AI Analysis')
    row3.append('(JSON)')
    current_col += 1
    merge_ranges.append({
        'section': 'About Property',
        'start_col': section_start + 1,
        'end_col': current_col,
        'row': 1
    })
    row1.extend(['About Property'] * (current_col - section_start))
    
    # Room Types section
    section_start = current_col
    subsections = [
        'Room Type Count',
        'Studio Room Types',
        'Ensuite Room Types',
        'Non Ensuite Room Types',
        'Available Tenancies',
        'Total Tenancies',
        'Studio Available',
        'Ensuite Available',
        'Non Ensuite Available'
    ]
    for sub in subsections:
        sub_start = current_col
        row2.extend([sub, ''])
        row3.extend(['Amber', comp_display])
        row2_merge_ranges.append({
            'subsection': sub,
            'start_col': sub_start + 1,
            'end_col': sub_start + 2,
            'row': 2
        })
        current_col += 2
    merge_ranges.append({
        'section': 'Room Types',
        'start_col': section_start + 1,
        'end_col': current_col,
        'row': 1
    })
    row1.extend(['Room Types'] * (current_col - section_start))
    
    # Amenities section
    section_start = current_col
    sub_start = current_col
    row2.extend(['Count', ''])
    row3.extend(['Amber', comp_display])
    row2_merge_ranges.append({
        'subsection': 'Count',
        'start_col': sub_start + 1,
        'end_col': sub_start + 2,
        'row': 2
    })
    current_col += 2
    row2.append(f'Unique to {comp_display}')
    row3.append('Count')
    current_col += 1
    row2.append(f'Only in {comp_display}')
    row3.append('(JSON List)')
    current_col += 1
    merge_ranges.append({
        'section': 'Amenities',
        'start_col': section_start + 1,
        'end_col': current_col,
        'row': 1
    })
    row1.extend(['Amenities'] * (current_col - section_start))
    
    # Policies section (4 groups x 4 columns = 16 columns)
    section_start = current_col
    policy_groups = ['Payment Policies', 'Cancellation Policies', 'Other Fees', 'House Rules']
    for group in policy_groups:
        sub_start = current_col
        row2.extend([group] * 4)
        row3.extend(['Amber_Count', f'{comp_display}_Count', 'Diff_Count', 'Diff_Keys'])
        row2_merge_ranges.append({
            'subsection': group,
            'start_col': sub_start + 1,
            'end_col': sub_start + 4,
            'row': 2
        })
        current_col += 4
    merge_ranges.append({
        'section': 'Policies',
        'start_col': section_start + 1,
        'end_col': current_col,
        'row': 1
    })
    row1.extend(['Policies'] * (current_col - section_start))
    
    # FAQs section
    section_start = current_col
    row2.extend(['Count', ''])
    row3.extend(['Amber', comp_display])
    row2_merge_ranges.append({
        'subsection': 'Count',
        'start_col': section_start + 1,
        'end_col': section_start + 2,
        'row': 2
    })
    current_col += 2
    row2.append('FAQ Summary (AI)')
    row3.append('(Text)')
    current_col += 1
    row2.append('Missing FAQs (AI)')
    row3.append('(JSON)')
    current_col += 1
    merge_ranges.append({
        'section': 'FAQs',
        'start_col': section_start + 1,
        'end_col': current_col,
        'row': 1
    })
    row1.extend(['FAQs'] * (current_col - section_start))
    
    # Reviews section
    section_start = current_col
    row2.extend(['Count', ''])
    row3.extend(['Amber', comp_display])
    row2_merge_ranges.append({
        'subsection': 'Count',
        'start_col': section_start + 1,
        'end_col': section_start + 2,
        'row': 2
    })
    current_col += 2
    merge_ranges.append({
        'section': 'Reviews',
        'start_col': section_start + 1,
        'end_col': current_col,
        'row': 1
    })
    row1.extend(['Reviews'] * (current_col - section_start))
    
    # Total Improvement Areas (single column, spans 3 rows)
    row1.append('Total Improvement Areas')
    row2.append('')
    row3.append('')
    merge_ranges.append({
        'section': 'Total Improvement Areas',
        'start_col': current_col + 1,
        'end_col': current_col + 1,
        'row': 1,
        'span_rows': True,
        'single_column': True
    })
    current_col += 1
    
    return row1, row2, row3, merge_ranges, row2_merge_ranges


def setup_sheet_headers(sheets: SheetsManager, sheet_name: str, competitor: str):
    """Set up 3-row hierarchical headers for a single comparison sheet."""
    
    print(f"\n📋 Setting up headers for {sheet_name}...")
    
    row1, row2, row3, merge_ranges, row2_merge_ranges = get_hierarchical_headers(competitor)
    
    try:
        # Check if sheet exists
        existing_sheets = sheets.get_sheet_names()
        existing_lower = {s.lower(): s for s in existing_sheets}
        
        if sheet_name.lower() in existing_lower:
            actual_name = existing_lower[sheet_name.lower()]
            print(f"   Deleting existing sheet '{actual_name}'...")
            old_ws = sheets.workbook.worksheet(actual_name)
            sheets.workbook.del_worksheet(old_ws)
            time.sleep(2)
        
        # Create fresh sheet
        required_cols = len(row3) + 5
        worksheet = sheets.workbook.add_worksheet(title=sheet_name, rows=1000, cols=required_cols)
        print(f"   Created sheet with {required_cols} columns")
        time.sleep(1)
        
        # Prepare header rows
        max_len = max(len(row1), len(row2), len(row3))
        row1_clean = [str(v) if v else '' for v in row1] + [''] * (max_len - len(row1))
        row2_clean = [str(v) if v else '' for v in row2] + [''] * (max_len - len(row2))
        row3_clean = [str(v) if v else '' for v in row3] + [''] * (max_len - len(row3))
        
        # Write headers
        range_end = utils.rowcol_to_a1(3, max_len)
        headers = [row1_clean, row2_clean, row3_clean]
        worksheet.update(values=headers, range_name=f'A1:{range_end}')
        time.sleep(2)
        
        # Merge row 1 section headers
        merged_count = 0
        for merge_info in merge_ranges:
            start_col = merge_info['start_col']
            end_col = merge_info['end_col']
            row = merge_info['row']
            section = merge_info.get('section', '')
            
            if merge_info.get('single_column'):
                continue
            
            try:
                if merge_info.get('span_rows'):
                    start_cell = utils.rowcol_to_a1(row, start_col)
                    end_cell = utils.rowcol_to_a1(row + 2, end_col)
                    worksheet.merge_cells(f'{start_cell}:{end_cell}')
                else:
                    start_cell = utils.rowcol_to_a1(row, start_col)
                    end_cell = utils.rowcol_to_a1(row, end_col)
                    if end_col > start_col:
                        worksheet.merge_cells(f'{start_cell}:{end_cell}')
                merged_count += 1
            except Exception as e:
                logger.debug(f"   Could not merge {section}: {e}")
        
        print(f"   ✅ Merged {merged_count}/{len(merge_ranges)} section headers (row 1)")
        
        # Merge row 2 subsection headers
        merged_row2 = 0
        for merge_info in row2_merge_ranges:
            start_col = merge_info['start_col']
            end_col = merge_info['end_col']
            row = merge_info['row']
            
            try:
                start_cell = utils.rowcol_to_a1(row, start_col)
                end_cell = utils.rowcol_to_a1(row, end_col)
                worksheet.merge_cells(f'{start_cell}:{end_cell}')
                merged_row2 += 1
            except Exception as e:
                logger.debug(f"   Could not merge row 2: {e}")
        
        print(f"   ✅ Merged {merged_row2}/{len(row2_merge_ranges)} subsection headers (row 2)")
        print(f"   ✅ Done setting up {sheet_name}")
        
        return True
        
    except Exception as e:
        print(f"   ❌ Error setting up {sheet_name}: {e}")
        return False


def main():
    """Set up headers for all comparison sheets."""
    
    print("=" * 70)
    print("SETTING UP 3-ROW HIERARCHICAL HEADERS FOR ALL COMPARISON SHEETS")
    print("=" * 70)
    
    sheets = SheetsManager()
    print(f"✅ Connected to: {os.getenv('SPREADSHEET_NAME')}")
    
    success_count = 0
    
    for competitor in COMPETITORS:
        sheet_name = f"V0_Amber_vs_{competitor}"
        if setup_sheet_headers(sheets, sheet_name, competitor):
            success_count += 1
        time.sleep(1)  # Rate limiting
    
    print("\n" + "=" * 70)
    print(f"✅ Successfully set up {success_count}/{len(COMPETITORS)} comparison sheets")
    print("=" * 70)
    
    print("\nSheets updated:")
    for competitor in COMPETITORS:
        print(f"   - V0_Amber_vs_{competitor}")
    
    print("\nStructure:")
    print("   Row 1: Main sections (Hero & Media, Offers, About Property, Room Types, Amenities, Policies, FAQs, Reviews)")
    print("   Row 2: Subsections (Images, Videos, Payment Policies, Cancellation Policies, etc.)")
    print("   Row 3: Individual columns (Amber, Competitor, Amber_Count, Diff_Count, Diff_Keys, etc.)")


if __name__ == "__main__":
    main()
