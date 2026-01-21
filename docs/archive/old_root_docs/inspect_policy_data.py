#!/usr/bin/env python3
"""
Inspect actual data structures to understand where policy information is stored
"""

import os
import sys
import json

# Add src to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Set DEV spreadsheet
os.environ['SPREADSHEET_NAME'] = 'Property_Comparison_Data_DEV'

from src.sheets_manager import SheetsManager


def inspect_policy_data():
    """Inspect actual data structures for policy information"""
    print("\n" + "="*80)
    print("INSPECTING POLICY DATA STRUCTURES")
    print("="*80)
    
    try:
        sheets = SheetsManager()
        
        # Read Raw_Scraped_Data
        print("\n📋 Reading Raw_Scraped_Data...")
        raw_df = sheets.read_sheet('Raw_Scraped_Data')
        
        if len(raw_df) == 0:
            print("  ⚠️ Sheet is empty")
            return
        
        # Check P001 Amber
        print("\n" + "="*80)
        print("P001 - AMBER")
        print("="*80)
        p001_amber = raw_df[(raw_df['Property_ID'] == 'P001') & (raw_df['Platform'].str.lower() == 'amber')]
        if len(p001_amber) > 0:
            row = p001_amber.iloc[0]
            print("\n📊 Available JSON columns:")
            json_cols = ['Raw_JSON_Data', 'Metadata_JSON', 'Payment_Details_JSON', 'Property_Metadata_JSON']
            for col in json_cols:
                if col in row and row[col]:
                    try:
                        data = json.loads(row[col])
                        print(f"\n  {col}:")
                        if isinstance(data, dict):
                            print(f"    Keys: {list(data.keys())[:20]}")
                            # Check for description field
                            if 'description' in data:
                                desc = data['description']
                                if isinstance(desc, list):
                                    print(f"    Description items: {len(desc)}")
                                    for i, d in enumerate(desc[:5]):
                                        if isinstance(d, dict):
                                            print(f"      [{i}] tag: {d.get('tag')}, name: {d.get('name')}")
                        elif isinstance(data, list):
                            print(f"    List with {len(data)} items")
                    except Exception as e:
                        print(f"    Error parsing: {e}")
        
        # Check P001 UHomes
        print("\n" + "="*80)
        print("P001 - UHOMES")
        print("="*80)
        p001_uhomes = raw_df[(raw_df['Property_ID'] == 'P001') & (raw_df['Platform'].str.lower() == 'uhomes')]
        if len(p001_uhomes) > 0:
            row = p001_uhomes.iloc[0]
            print("\n📊 Available JSON columns:")
            json_cols = ['Raw_JSON_Data', 'Metadata_JSON', 'Payment_Details_JSON']
            for col in json_cols:
                if col in row and row[col]:
                    try:
                        data = json.loads(row[col])
                        print(f"\n  {col}:")
                        if isinstance(data, dict):
                            print(f"    Keys: {list(data.keys())[:20]}")
                            # Check for rules array
                            if 'rules' in data:
                                rules = data['rules']
                                if isinstance(rules, list):
                                    print(f"    Rules array: {len(rules)} items")
                                    for i, rule in enumerate(rules[:3]):
                                        if isinstance(rule, dict):
                                            print(f"      [{i}] type: {rule.get('policy_type')}, text: {str(rule.get('policy_text', ''))[:100]}")
                            # Check for tips
                            if 'tips' in data:
                                tips = data['tips']
                                if isinstance(tips, dict):
                                    print(f"    Tips keys: {list(tips.keys())[:10]}")
                    except Exception as e:
                        print(f"    Error parsing: {e}")
        
        # Check P003 University Living
        print("\n" + "="*80)
        print("P003 - UNIVERSITY LIVING")
        print("="*80)
        p003_ul = raw_df[(raw_df['Property_ID'] == 'P003') & (raw_df['Platform'].str.lower() == 'universityliving')]
        if len(p003_ul) > 0:
            row = p003_ul.iloc[0]
            print("\n📊 Available JSON columns:")
            json_cols = ['Raw_JSON_Data', 'Metadata_JSON', 'Payment_Details_JSON']
            for col in json_cols:
                if col in row and row[col]:
                    try:
                        data = json.loads(row[col])
                        print(f"\n  {col}:")
                        if isinstance(data, dict):
                            print(f"    Keys: {list(data.keys())[:20]}")
                            # Check for cancellation policy
                            if 'cancellationPolicySmall' in data:
                                print(f"    cancellationPolicySmall: {str(data['cancellationPolicySmall'])[:200]}")
                            if 'coolingOfDays' in data:
                                print(f"    coolingOfDays: {data['coolingOfDays']}")
                            if 'propertyFeatures' in data:
                                features = data['propertyFeatures']
                                if isinstance(features, list):
                                    print(f"    propertyFeatures: {[f.get('title') if isinstance(f, dict) else f for f in features[:10]]}")
                    except Exception as e:
                        print(f"    Error parsing: {e}")
        
        # Check P004 Apartments
        print("\n" + "="*80)
        print("P004 - APARTMENTS")
        print("="*80)
        p004_apt = raw_df[(raw_df['Property_ID'] == 'P004') & (raw_df['Platform'].str.lower() == 'apartments')]
        if len(p004_apt) > 0:
            row = p004_apt.iloc[0]
            print("\n📊 Available JSON columns:")
            json_cols = ['Raw_JSON_Data', 'Metadata_JSON', 'Payment_Details_JSON']
            for col in json_cols:
                if col in row and row[col]:
                    try:
                        data = json.loads(row[col])
                        print(f"\n  {col}:")
                        if isinstance(data, dict):
                            print(f"    Keys: {list(data.keys())[:20]}")
                            # Check for fees
                            if 'fees' in data:
                                fees = data['fees']
                                print(f"    fees: {fees}")
                            if 'fees_and_policy' in data:
                                fap = data['fees_and_policy']
                                print(f"    fees_and_policy: {fap}")
                            if 'pet_policy' in data:
                                print(f"    pet_policy: {str(data['pet_policy'])[:200]}")
                    except Exception as e:
                        print(f"    Error parsing: {e}")
        
        # Also check Content_Extraction to see what we're currently extracting
        print("\n" + "="*80)
        print("CURRENT EXTRACTION - P001 AMBER Payment Section")
        print("="*80)
        content_df = sheets.read_sheet('Content_Extraction')
        p001_amber_payment = content_df[(content_df['Property_ID'] == 'P001') & 
                                       (content_df['Platform'].str.lower() == 'amber') &
                                       (content_df['Section_Name'] == 'Payment')]
        if len(p001_amber_payment) > 0:
            row = p001_amber_payment.iloc[0]
            content_json = row.get('Content_JSON', '{}')
            try:
                content_data = json.loads(content_json)
                policies = content_data.get('policies', {})
                if policies:
                    print("\n📊 Current policies structure:")
                    for section_name, section_data in policies.items():
                        if isinstance(section_data, dict):
                            present_count = sum(1 for v in section_data.values() 
                                              if isinstance(v, dict) and v.get('present'))
                            print(f"  {section_name}: {present_count} policies present")
                            # Show which ones are present
                            for key, value in section_data.items():
                                if isinstance(value, dict) and value.get('present'):
                                    print(f"    - {key}")
            except Exception as e:
                print(f"  Error parsing Content_JSON: {e}")
        
        print("\n" + "="*80)
        print("✅ INSPECTION COMPLETE")
        print("="*80)
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == '__main__':
    inspect_policy_data()
