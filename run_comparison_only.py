#!/usr/bin/env python3
"""
Run comparison-only for all DONE/SCRAPED/EXTRACTED properties
This will re-compare all properties against all available competitors
without re-scraping or re-extracting
"""

import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Default to DEV spreadsheet for development/testing
if not os.getenv('SPREADSHEET_NAME'):
    os.environ['SPREADSHEET_NAME'] = 'Property_Comparison_Data_DEV'

def main():
    """Run comparison for all completed properties"""
    print("\n" + "="*80)
    print("COMPARISON-ONLY RUN")
    print("="*80)
    print("\nThis will:")
    print("1. Find all properties with Status = DONE, SCRAPED, or EXTRACTED")
    print("2. Compare each property against ALL available competitors")
    print("3. Write results to V0_Amber_vs_{Competitor} sheets")
    print("\n⚠️  This will OVERWRITE existing comparison data!")
    print("="*80)
    
    try:
        from v0_property_comparison import V0PropertyComparison
        from src.sheets_manager import SheetsManager
        
        comparator = V0PropertyComparison()
        sheets = SheetsManager()
        
        # Get property links for properties that have completed the pipeline
        input_df = sheets.read_sheet('Input_Properties')
        status_series = input_df['Status'].fillna('').astype(str).str.upper().str.strip()
        ready_mask = status_series.isin(['DONE', 'SCRAPED', 'EXTRACTED'])
        ready_df = input_df[ready_mask]
        
        if len(ready_df) == 0:
            print("\n⚠️  No properties found with Status = DONE, SCRAPED, or EXTRACTED")
            print("   Properties need to be scraped and extracted first.")
            return
        
        property_links = {}
        for idx, row in ready_df.iterrows():
            property_id = row['Property_ID']
            property_links[property_id] = row.get('Amber_URL', '')
        
        print(f"\n📋 Found {len(ready_df)} properties to compare:")
        for idx, row in ready_df.iterrows():
            print(f"   - {row['Property_ID']}: {row.get('Property_Name', 'Unknown')}")
        
        print(f"\n🔄 Starting comparison against all available competitors...")
        
        # Compare all properties (this will write to sheets)
        comparisons = comparator.compare_all_properties(write_to_sheets=True)
        
        print("\n" + "="*80)
        print("COMPARISON SUMMARY")
        print("="*80)
        
        total_compared = 0
        for competitor, comp_list in comparisons.items():
            print(f"\n📊 {competitor.upper()}:")
            print(f"   Properties compared: {len(comp_list)}")
            total_compared += len(comp_list)
            print(f"   Sheet: V0_Amber_vs_{competitor.replace('_', '').title()}")
        
        print(f"\n✅ Total: {total_compared} comparisons completed")
        print("="*80)
        
        print("\n💡 Check your Google Sheets to see the updated comparison results:")
        for competitor in comparisons.keys():
            comp_name = competitor.replace('_', '').title()
            if competitor.lower() == 'universityliving':
                comp_name = 'UniversityLiving'
            elif competitor.lower() == 'uhomes':
                comp_name = 'UHomes'
            print(f"   - V0_Amber_vs_{comp_name}")
        
    except Exception as e:
        print(f"\n❌ Error during comparison: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
