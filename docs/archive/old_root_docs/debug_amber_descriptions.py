#!/usr/bin/env python3
"""
Debug script to see what description tags are actually in Amber API data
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


def debug_amber_descriptions():
    """Debug Amber description structure"""
    print("\n" + "="*80)
    print("DEBUGGING AMBER DESCRIPTION TAGS")
    print("="*80)
    
    try:
        sheets = SheetsManager()
        
        # Read Raw_Scraped_Data
        raw_df = sheets.read_sheet('Raw_Scraped_Data')
        
        # Check P001 Amber
        p001_amber = raw_df[(raw_df['Property_ID'] == 'P001') & (raw_df['Platform'].str.lower() == 'amber')]
        if len(p001_amber) == 0:
            print("  ⚠️ P001 Amber not found")
            return
        
        row = p001_amber.iloc[0]
        raw_json = row.get('Raw_JSON_Data', '')
        
        # Try backup file
        if not raw_json or len(raw_json) < 100:
            backup_file = Path('scraped_json_backup') / 'P001_amber_raw.json'
            if backup_file.exists():
                with open(backup_file, 'r') as f:
                    api_data = json.load(f)
                print(f"  ✅ Loaded from backup file")
            else:
                print(f"  ⚠️ No backup file found")
                return
        else:
            try:
                api_data = json.loads(raw_json)
                print(f"  ✅ Loaded from sheet")
            except:
                print(f"  ⚠️ Could not parse JSON from sheet")
                return
        
        # Check description structure
        data = api_data.get('data', {})
        descriptions = data.get('description', [])
        
        print(f"\n📊 Found {len(descriptions)} description items")
        print("\n" + "-"*80)
        print("ALL DESCRIPTION ITEMS:")
        print("-"*80)
        
        house_rule_keywords = ['early', 'refund', 'room assignment', 'room change', 'subletting', 
                              'termination', 'smoking', 'check out', 'check in', 'check-out', 'check-in']
        
        for i, desc in enumerate(descriptions):
            if not isinstance(desc, dict):
                continue
            tag = desc.get('tag', '')
            name = desc.get('name', '')
            display_name = desc.get('display_name', '')
            value = desc.get('value', '')[:100] if desc.get('value') else ''
            
            # Check if this looks like a house rule
            is_house_rule = False
            for keyword in house_rule_keywords:
                if keyword in (tag + ' ' + name + ' ' + display_name).lower():
                    is_house_rule = True
                    break
            
            marker = "🏠" if is_house_rule else "  "
            print(f"{marker} [{i}] tag: '{tag}' | name: '{name}' | display: '{display_name}'")
            if value:
                print(f"     value: {value}...")
        
        print("\n" + "-"*80)
        print("HOUSE RULE CANDIDATES:")
        print("-"*80)
        for i, desc in enumerate(descriptions):
            if not isinstance(desc, dict):
                continue
            tag = desc.get('tag', '').lower()
            name = desc.get('name', '').lower()
            display_name = desc.get('display_name', '').lower()
            combined = f"{tag} {name} {display_name}"
            
            for keyword in house_rule_keywords:
                if keyword in combined:
                    print(f"  ✅ [{i}] {desc.get('tag')} | {desc.get('name')} | {desc.get('display_name')}")
                    break
        
        print("\n" + "="*80)
        print("✅ DEBUG COMPLETE")
        print("="*80)
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == '__main__':
    debug_amber_descriptions()
