#!/usr/bin/env python3
"""
Verify that policy counts are correctly extracted and stored in Content_Extraction
and that they appear correctly in V0 comparison sheets.
"""

import os
import sys
import json

# Add src to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Set DEV spreadsheet
os.environ['SPREADSHEET_NAME'] = 'Property_Comparison_Data_DEV'

from src.sheets_manager import SheetsManager


def verify_policy_counts():
    """Verify policy counts in Content_Extraction and V0 sheets"""
    print("\n" + "="*80)
    print("VERIFYING POLICY COUNTS")
    print("="*80)
    
    try:
        sheets = SheetsManager()
        
        # Check Content_Extraction for Payment sections
        print("\n📋 Checking Content_Extraction sheet (Payment sections)...")
        content_df = sheets.read_sheet('Content_Extraction')
        
        if len(content_df) == 0:
            print("  ⚠️ Sheet is empty")
            return
        
        payment_sections = content_df[content_df['Section_Name'] == 'Payment']
        
        if len(payment_sections) == 0:
            print("  ⚠️ No Payment sections found")
            return
        
        print(f"  ✅ Found {len(payment_sections)} Payment sections")
        
        # Check if policies dict is stored
        policies_found = 0
        policies_missing = 0
        
        for idx, row in payment_sections.iterrows():
            property_id = row.get('Property_ID', '')
            platform = row.get('Platform', '')
            content_json = row.get('Content_JSON', '{}')
            
            try:
                content_data = json.loads(content_json) if content_json else {}
                policies = content_data.get('policies', {})
                
                if policies and isinstance(policies, dict):
                    policies_found += 1
                    # Count policies in each subsection
                    payment_count = sum(1 for v in policies.get('payment_policies', {}).values() 
                                      if isinstance(v, dict) and v.get('present'))
                    cancellation_count = sum(1 for v in policies.get('cancellation_policies', {}).values() 
                                           if isinstance(v, dict) and v.get('present'))
                    other_fees_count = sum(1 for v in policies.get('other_fees', {}).values() 
                                         if isinstance(v, dict) and v.get('present'))
                    house_rules_count = sum(1 for v in policies.get('house_rules', {}).values() 
                                          if isinstance(v, dict) and v.get('present'))
                    
                    print(f"\n  ✅ {property_id} ({platform}):")
                    print(f"     Payment Policies: {payment_count}")
                    print(f"     Cancellation Policies: {cancellation_count}")
                    print(f"     Other Fees: {other_fees_count}")
                    print(f"     House Rules: {house_rules_count}")
                else:
                    policies_missing += 1
                    print(f"  ⚠️ {property_id} ({platform}): No policies dict found")
            except Exception as e:
                policies_missing += 1
                print(f"  ⚠️ {property_id} ({platform}): Error parsing JSON - {e}")
        
        print(f"\n  Summary: {policies_found} with policies, {policies_missing} missing")
        
        # Check V0 sheets for policy counts
        print("\n📊 Checking V0 comparison sheets for policy counts...")
        
        v0_sheets = [
            'V0_Amber_vs_Uhomes',
            'V0_Amber_vs_UniversityLiving',
            'V0_Amber_vs_Apartments',
        ]
        
        for sheet_name in v0_sheets:
            try:
                df = sheets.read_sheet(sheet_name)
                if len(df) == 0:
                    print(f"  ℹ️ {sheet_name}: Empty (no comparisons yet)")
                    continue
                
                # Find policy columns (should be around columns 45-60)
                # Payment Policies: columns with "Payment Policies" in header
                # We need to check the actual column names
                print(f"\n  📋 {sheet_name}: {len(df)} rows")
                
                # Get headers (first 3 rows)
                ws = sheets.workbook.worksheet(sheet_name)
                headers = ws.get_all_values()[:3]
                
                if len(headers) >= 3:
                    row2 = headers[1]  # Subsection names row
                    row3 = headers[2]  # Platform names row
                    # Find Payment Policies columns - look for "Amber_Count" after "Payment Policies" in row2
                    payment_start = None
                    for i, col in enumerate(row2):
                        if 'Payment Policies' in str(col):
                            # Check if row3 has "Amber_Count" at this position
                            if i < len(row3) and 'Amber_Count' in str(row3[i]):
                                payment_start = i
                                break
                    
                    if payment_start is not None:
                        # Read policy data from first data row (row 4, index 3)
                        data_rows = ws.get_all_values()[3:3+len(df)]
                        if data_rows:
                            first_row = data_rows[0]
                            # Payment Policies: 4 columns (Amber_Count, Competitor_Count, Diff_Count, Diff_Keys)
                            payment_amber = first_row[payment_start] if payment_start < len(first_row) else 'N/A'
                            payment_comp = first_row[payment_start + 1] if payment_start + 1 < len(first_row) else 'N/A'
                            payment_diff = first_row[payment_start + 2] if payment_start + 2 < len(first_row) else 'N/A'
                            
                            # Cancellation Policies: 4 columns (start at payment_start + 4)
                            cancel_start = payment_start + 4
                            cancel_amber = first_row[cancel_start] if cancel_start < len(first_row) else 'N/A'
                            cancel_comp = first_row[cancel_start + 1] if cancel_start + 1 < len(first_row) else 'N/A'
                            cancel_diff = first_row[cancel_start + 2] if cancel_start + 2 < len(first_row) else 'N/A'
                            
                            # Other Fees: 4 columns (start at cancel_start + 4)
                            fees_start = cancel_start + 4
                            fees_amber = first_row[fees_start] if fees_start < len(first_row) else 'N/A'
                            fees_comp = first_row[fees_start + 1] if fees_start + 1 < len(first_row) else 'N/A'
                            fees_diff = first_row[fees_start + 2] if fees_start + 2 < len(first_row) else 'N/A'
                            
                            # House Rules: 4 columns (start at fees_start + 4)
                            rules_start = fees_start + 4
                            rules_amber = first_row[rules_start] if rules_start < len(first_row) else 'N/A'
                            rules_comp = first_row[rules_start + 1] if rules_start + 1 < len(first_row) else 'N/A'
                            rules_diff = first_row[rules_start + 2] if rules_start + 2 < len(first_row) else 'N/A'
                            
                            print(f"     Payment Policies: Amber={payment_amber}, Comp={payment_comp}, Diff={payment_diff}")
                            print(f"     Cancellation Policies: Amber={cancel_amber}, Comp={cancel_comp}, Diff={cancel_diff}")
                            print(f"     Other Fees: Amber={fees_amber}, Comp={fees_comp}, Diff={fees_diff}")
                            print(f"     House Rules: Amber={rules_amber}, Comp={rules_comp}, Diff={rules_diff}")
                        else:
                            print(f"     ⚠️ No data rows found")
                    else:
                        print(f"     ⚠️ Could not find Payment Policies columns")
                else:
                    print(f"     ⚠️ Sheet structure unexpected")
                    
            except Exception as e:
                if 'not found' not in str(e).lower():
                    print(f"  ⚠️ {sheet_name}: {e}")
                else:
                    print(f"  ℹ️ {sheet_name}: Sheet doesn't exist yet")
        
        print("\n" + "="*80)
        print("✅ VERIFICATION COMPLETE")
        print("="*80)
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == '__main__':
    verify_policy_counts()
