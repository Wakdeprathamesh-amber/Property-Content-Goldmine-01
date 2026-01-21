#!/usr/bin/env python3
"""
Debug actual data structures to see what's available for policy extraction
"""

import os
import sys
import json
from pathlib import Path

# Add src to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Set DEV spreadsheet
os.environ['SPREADSHEET_NAME'] = 'Property_Comparison_Data_DEV'

from src.sheets_manager import SheetsManager


def debug_data_structures():
    """Debug actual data structures"""
    print("\n" + "="*80)
    print("DEBUGGING DATA STRUCTURES")
    print("="*80)
    
    try:
        sheets = SheetsManager()
        raw_df = sheets.read_sheet('Raw_Scraped_Data')
        
        # P001 UHomes - check rules structure
        print("\n" + "="*80)
        print("P001 UHOMES - Rules Structure")
        print("="*80)
        p001_uhomes = raw_df[(raw_df['Property_ID'] == 'P001') & (raw_df['Platform'].str.lower() == 'uhomes')]
        if len(p001_uhomes) > 0:
            row = p001_uhomes.iloc[0]
            raw_json = row.get('Raw_JSON_Data', '')
            if not raw_json or len(raw_json) < 100:
                backup_file = Path('scraped_json_backup') / 'P001_uhomes_raw.json'
                if backup_file.exists():
                    with open(backup_file, 'r') as f:
                        api_data = json.load(f)
                else:
                    print("  ⚠️ No data found")
                    return
            else:
                api_data = json.loads(raw_json)
            
            rules = api_data.get('rules', [])
            print(f"\n📊 Found {len(rules)} rules")
            for i, rule in enumerate(rules):
                if isinstance(rule, dict):
                    policy_type = rule.get('policy_type', '')
                    policy_text = rule.get('policy_text', {})
                    if isinstance(policy_text, dict):
                        text = policy_text.get('text', '')[:200]
                    else:
                        text = str(policy_text)[:200]
                    print(f"\n  [{i}] type: {policy_type}")
                    print(f"      text: {text}...")
            
            # Check tips
            tips = api_data.get('tips', {})
            if isinstance(tips, dict):
                print(f"\n📊 Tips keys: {list(tips.keys())}")
                for key, value in tips.items():
                    if value and key not in ['installment_remind']:
                        print(f"  {key}: {str(value)[:100]}")
            
            # Check fees
            fees = api_data.get('fees', {})
            if isinstance(fees, dict):
                print(f"\n📊 Fees structure:")
                print(f"  Keys: {list(fees.keys())}")
                other_fees = fees.get('other_fees', [])
                if other_fees:
                    print(f"  other_fees: {len(other_fees)} items")
                    for fee in other_fees[:3]:
                        if isinstance(fee, dict):
                            print(f"    - {fee.get('title', '')}")
        
        # P003 University Living - check description for payment info
        print("\n" + "="*80)
        print("P003 UNIVERSITY LIVING - Payment Info")
        print("="*80)
        p003_ul = raw_df[(raw_df['Property_ID'] == 'P003') & (raw_df['Platform'].str.lower() == 'universityliving')]
        if len(p003_ul) > 0:
            row = p003_ul.iloc[0]
            raw_json = row.get('Raw_JSON_Data', '')
            if not raw_json or len(raw_json) < 100:
                backup_file = Path('scraped_json_backup') / 'P003_universityliving_raw.json'
                if backup_file.exists():
                    with open(backup_file, 'r') as f:
                        api_data = json.load(f)
                else:
                    print("  ⚠️ No data found")
                    return
            else:
                api_data = json.loads(raw_json)
            
            data = api_data.get('data', {})
            description = data.get('description', '')
            print(f"\n📊 Description length: {len(description)} chars")
            if description:
                desc_lower = description.lower()
                if 'instalment' in desc_lower or 'installment' in desc_lower:
                    print("  ✅ Contains 'instalment'")
                    # Find the sentence
                    idx = desc_lower.find('instalment')
                    start = max(0, idx - 100)
                    end = min(len(description), idx + 200)
                    print(f"  Context: {description[start:end]}")
                if 'credit card' in desc_lower or 'debit card' in desc_lower or 'bank transfer' in desc_lower:
                    print("  ✅ Contains payment methods")
                    idx = desc_lower.find('card' if 'card' in desc_lower else 'transfer')
                    start = max(0, idx - 100)
                    end = min(len(description), idx + 200)
                    print(f"  Context: {description[start:end]}")
        
        # P004 Apartments - check fees and pet policy
        print("\n" + "="*80)
        print("P004 APARTMENTS - Fees and Pet Policy")
        print("="*80)
        p004_apt = raw_df[(raw_df['Property_ID'] == 'P004') & (raw_df['Platform'].str.lower() == 'apartments')]
        if len(p004_apt) > 0:
            row = p004_apt.iloc[0]
            raw_json = row.get('Raw_JSON_Data', '')
            if not raw_json or len(raw_json) < 100:
                backup_file = Path('scraped_json_backup') / 'P004_apartments_raw.json'
                if backup_file.exists():
                    with open(backup_file, 'r') as f:
                        api_data = json.load(f)
                else:
                    print("  ⚠️ No data found")
                    return
            else:
                api_data = json.loads(raw_json)
            
            print(f"\n📊 API data keys: {list(api_data.keys())[:20]}")
            
            fees = api_data.get('fees', [])
            print(f"\n📊 Fees: {fees}")
            
            pet_policy = api_data.get('pet_policy')
            print(f"\n📊 Pet Policy: {str(pet_policy)[:300] if pet_policy else 'None'}")
            
            fees_and_policy = api_data.get('fees_and_policy', {})
            print(f"\n📊 Fees and Policy: {fees_and_policy}")
            
            # Check description
            description = api_data.get('description', '')
            if description and ('pet' in description.lower() or 'fee' in description.lower()):
                print(f"\n📊 Description contains pet/fee info: {str(description)[:300]}")
        
        print("\n" + "="*80)
        print("✅ DEBUG COMPLETE")
        print("="*80)
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == '__main__':
    debug_data_structures()
