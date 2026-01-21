"""
Run full pipeline (scrape → extract → compare) for a single property
Clears all cached/backup data first to ensure fresh run
"""

import sys
import os
from pathlib import Path
import json
from datetime import datetime

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Default to DEV spreadsheet for development/testing
import os
if not os.getenv('SPREADSHEET_NAME'):
    os.environ['SPREADSHEET_NAME'] = 'Property_Comparison_Data_DEV'

from src.sheets_manager import SheetsManager
from src.utils.logger import setup_logger

logger = setup_logger("SinglePropertyTest")


def clear_property_cache(property_id: str):
    """Clear all cached/backup data for a property"""
    logger.info(f"\n{'='*60}")
    logger.info(f"CLEARING CACHE FOR {property_id}")
    logger.info(f"{'='*60}")
    
    cleared_count = 0
    
    # Clear JSON backup files
    json_backup_dir = Path('scraped_json_backup')
    if json_backup_dir.exists():
        for platform in ['amber', 'uhomes', 'universityliving']:
            backup_file = json_backup_dir / f"{property_id}_{platform}_raw.json"
            if backup_file.exists():
                backup_file.unlink()
                logger.info(f"  ✓ Deleted: {backup_file}")
                cleared_count += 1
    
    # Clear markdown backup files
    md_backup_dir = Path('scraped_data_backup')
    if md_backup_dir.exists():
        for platform in ['amber', 'uhomes', 'universityliving']:
            backup_file = md_backup_dir / f"{property_id}_{platform}_full.md"
            if backup_file.exists():
                backup_file.unlink()
                logger.info(f"  ✓ Deleted: {backup_file}")
                cleared_count += 1
    
    if cleared_count == 0:
        logger.info(f"  ℹ️ No backup files found for {property_id}")
    else:
        logger.info(f"  ✅ Cleared {cleared_count} backup files")
    
    return True


def clear_property_from_sheets(property_id: str):
    """Clear property data from sheets"""
    logger.info(f"\n{'='*60}")
    logger.info(f"CLEARING SHEET DATA FOR {property_id}")
    logger.info(f"{'='*60}")
    
    try:
        sheets = SheetsManager()
        cleared_count = 0
        
        # Clear from Raw_Scraped_Data
        try:
            raw_df = sheets.read_sheet('Raw_Scraped_Data')
            if len(raw_df) > 0:
                before_count = len(raw_df)
                raw_df_filtered = raw_df[raw_df['Property_ID'] != property_id]
                
                if len(raw_df_filtered) < before_count:
                    worksheet = sheets.workbook.worksheet('Raw_Scraped_Data')
                    headers = list(raw_df.columns)
                    
                    # Clear and write back (excluding this property)
                    worksheet.clear()
                    if len(raw_df_filtered) > 0:
                        data = [headers] + raw_df_filtered.values.tolist()
                        worksheet.update(values=data, range_name='A1')
                    else:
                        # Just write headers
                        worksheet.update(values=[headers], range_name='A1')
                    
                    removed = before_count - len(raw_df_filtered)
                    logger.info(f"  ✓ Removed {removed} row(s) from Raw_Scraped_Data")
                    cleared_count += removed
                else:
                    logger.info(f"  ℹ️ No data found for {property_id} in Raw_Scraped_Data")
        except Exception as e:
            logger.warning(f"  ⚠️ Could not clear Raw_Scraped_Data: {e}")
        
        # Clear from Content_Extraction
        try:
            content_df = sheets.read_sheet('Content_Extraction')
            if len(content_df) > 0:
                before_count = len(content_df)
                content_df_filtered = content_df[content_df['Property_ID'] != property_id]
                
                if len(content_df_filtered) < before_count:
                    worksheet = sheets.workbook.worksheet('Content_Extraction')
                    headers = list(content_df.columns)
                    
                    # Clear and write back (excluding this property)
                    worksheet.clear()
                    if len(content_df_filtered) > 0:
                        data = [headers] + content_df_filtered.values.tolist()
                        worksheet.update(values=data, range_name='A1')
                    else:
                        # Just write headers
                        worksheet.update(values=[headers], range_name='A1')
                    
                    removed = before_count - len(content_df_filtered)
                    logger.info(f"  ✓ Removed {removed} row(s) from Content_Extraction")
                    cleared_count += removed
                else:
                    logger.info(f"  ℹ️ No data found for {property_id} in Content_Extraction")
        except Exception as e:
            logger.warning(f"  ⚠️ Could not clear Content_Extraction: {e}")
        
        # Reset status in Input_Properties
        try:
            input_df = sheets.read_sheet('Input_Properties')
            worksheet = sheets.workbook.worksheet('Input_Properties')
            headers = worksheet.row_values(1)
            
            if 'Status' in headers:
                status_col_idx = headers.index('Status') + 1
                property_id_col_idx = headers.index('Property_ID') + 1
                
                # Find the property row
                for idx, row in input_df.iterrows():
                    if row['Property_ID'] == property_id:
                        sheet_row = idx + 2  # +2 for header + 1-indexed
                        worksheet.update_cell(sheet_row, status_col_idx, 'PENDING')
                        logger.info(f"  ✓ Reset status to PENDING in Input_Properties (row {sheet_row})")
                        cleared_count += 1
                        break
        except Exception as e:
            logger.warning(f"  ⚠️ Could not reset status: {e}")
        
        if cleared_count == 0:
            logger.info(f"  ℹ️ No sheet data found for {property_id}")
        else:
            logger.info(f"  ✅ Cleared sheet data ({cleared_count} operations)")
        
        return True
        
    except Exception as e:
        logger.error(f"Error clearing sheet data: {e}")
        import traceback
        traceback.print_exc()
        return False


def get_available_properties():
    """Get list of available properties from Input_Properties sheet"""
    try:
        sheets = SheetsManager()
        input_df = sheets.read_sheet('Input_Properties')
        
        if len(input_df) == 0:
            logger.warning("No properties found in Input_Properties sheet")
            return []
        
        properties = []
        for idx, row in input_df.iterrows():
            prop_id = row.get('Property_ID', '')
            amber_url = row.get('Amber_URL', '')
            uhomes_url = row.get('Uhomes_URL', '') or row.get('UHomes_URL', '')
            status = row.get('Status', '')
            
            if prop_id:
                properties.append({
                    'property_id': prop_id,
                    'amber_url': amber_url,
                    'uhomes_url': uhomes_url,
                    'status': status
                })
        
        return properties
    except Exception as e:
        logger.error(f"Error reading properties: {e}")
        return []


def run_full_pipeline(property_id: str):
    """Run full pipeline: scrape → extract → compare"""
    logger.info(f"\n{'='*80}")
    logger.info(f"RUNNING FULL PIPELINE FOR {property_id}")
    logger.info(f"{'='*80}")
    
    try:
        # Step 1: Scrape
        logger.info(f"\n📥 STEP 1: SCRAPING {property_id}")
        from run_scraper_api_only import scrape_url_with_factory
        from src.scrapers.scraper_factory import ScraperFactory
        
        sheets = SheetsManager()
        factory = ScraperFactory()
        
        input_df = sheets.read_sheet('Input_Properties')
        property_row = input_df[input_df['Property_ID'] == property_id]
        
        if len(property_row) == 0:
            logger.error(f"Property {property_id} not found in Input_Properties")
            return False
        
        row = property_row.iloc[0]
        amber_url = row.get('Amber_URL', '')
        uhomes_url = row.get('Uhomes_URL', '') or row.get('UHomes_URL', '')
        universityliving_url = row.get('UniversityLiving_URL', '')
        
        # Scrape all available platforms
        scrape_results = {}
        
        # Ensure sheet has headers (just verify it exists)
        try:
            sheets.read_sheet('Raw_Scraped_Data')
        except ValueError:
            logger.warning("Raw_Scraped_Data sheet doesn't exist - headers will be created on first write")
        
        if amber_url:
            logger.info(f"  Scraping Amber: {amber_url}")
            success, data_list = scrape_url_with_factory(amber_url, property_id, 'amber', factory)
            if success and data_list:
                # data_list is already a list of values (the row)
                # Convert all values to strings to avoid Google Sheets API issues
                data_row = [str(v) if v is not None else '' for v in data_list]
                try:
                    sheets.append_row('Raw_Scraped_Data', data_row)
                    scrape_results['amber'] = (True, data_list)
                    logger.info(f"  ✅ Amber scraped and saved successfully")
                except Exception as e:
                    logger.error(f"  ❌ Failed to save Amber data to sheet: {e}")
                    import traceback
                    traceback.print_exc()
                    scrape_results['amber'] = (False, [])
            else:
                scrape_results['amber'] = (False, [])
                logger.error(f"  ❌ Amber scraping failed")
        
        if uhomes_url:
            logger.info(f"  Scraping UHomes: {uhomes_url}")
            success, data_list = scrape_url_with_factory(uhomes_url, property_id, 'uhomes', factory)
            if success and data_list:
                # data_list is already a list of values (the row)
                # Convert all values to strings
                data_row = [str(v) if v is not None else '' for v in data_list]
                try:
                    sheets.append_row('Raw_Scraped_Data', data_row)
                    scrape_results['uhomes'] = (True, data_list)
                    logger.info(f"  ✅ UHomes scraped and saved successfully")
                except Exception as e:
                    logger.error(f"  ❌ Failed to save UHomes data to sheet: {e}")
                    import traceback
                    traceback.print_exc()
                    scrape_results['uhomes'] = (False, [])
            else:
                scrape_results['uhomes'] = (False, [])
                logger.error(f"  ❌ UHomes scraping failed")
        
        if universityliving_url:
            logger.info(f"  Scraping University Living: {universityliving_url}")
            success, data_list = scrape_url_with_factory(universityliving_url, property_id, 'universityliving', factory)
            if success and data_list:
                # data_list is already a list of values (the row)
                # Convert all values to strings
                data_row = [str(v) if v is not None else '' for v in data_list]
                try:
                    sheets.append_row('Raw_Scraped_Data', data_row)
                    scrape_results['universityliving'] = (True, data_list)
                    logger.info(f"  ✅ University Living scraped and saved successfully")
                except Exception as e:
                    logger.error(f"  ❌ Failed to save University Living data to sheet: {e}")
                    import traceback
                    traceback.print_exc()
                    scrape_results['universityliving'] = (False, [])
            else:
                scrape_results['universityliving'] = (False, [])
                logger.error(f"  ❌ University Living scraping failed")
        
        # Check if at least one platform succeeded
        successful_scrapes = sum(1 for success, _ in scrape_results.values() if success)
        if successful_scrapes == 0:
            logger.error(f"  ❌ All scraping failed for {property_id}")
            return False
        
        # Wait a moment for Google Sheets API to process the writes
        import time
        logger.info(f"  ⏳ Waiting 5 seconds for Google Sheets to update...")
        time.sleep(5)
        
        # Verify data was saved
        logger.info(f"  🔍 Verifying data was saved...")
        try:
            raw_df = sheets.read_sheet('Raw_Scraped_Data')
            p001_data = raw_df[raw_df['Property_ID'] == property_id]
            logger.info(f"  ✅ Found {len(p001_data)} row(s) in Raw_Scraped_Data for {property_id}")
            if len(p001_data) > 0:
                platforms_found = p001_data['Platform'].unique().tolist()
                logger.info(f"  ✅ Platforms found: {platforms_found}")
        except Exception as e:
            logger.warning(f"  ⚠️ Could not verify saved data: {e}")
        
        # Step 2: Extract
        logger.info(f"\n📊 STEP 2: EXTRACTING {property_id}")
        from run_extraction_step1 import ContentExtractor
        
        extractor = ContentExtractor()
        extract_success = extractor.extract_property_content(property_id)
        
        if not extract_success:
            logger.error(f"  ❌ Extraction failed for {property_id}")
            return False
        
        logger.info(f"  ✅ Extraction complete")
        
        # Step 3: Compare
        logger.info(f"\n🔄 STEP 3: COMPARING {property_id}")
        from v0_property_comparison import V0PropertyComparison
        
        comparator = V0PropertyComparison()
        
        # Determine competitor from available data
        content_df = sheets.read_sheet('Content_Extraction')
        property_content = content_df[content_df['Property_ID'] == property_id]
        platforms = property_content['Platform'].unique().tolist()
        competitors = [p for p in platforms if p.lower() != 'amber']
        
        if not competitors:
            logger.warning(f"  ⚠️ No competitor data found for comparison")
            return True  # Extraction succeeded, just no comparison possible
        
        # Compare against each competitor
        for competitor in competitors:
            logger.info(f"  Comparing against {competitor}...")
            comparison = comparator.compare_property(property_id, competitor)
            
            if 'error' in comparison:
                logger.error(f"  ❌ Comparison failed: {comparison['error']}")
                continue
            
            # Write to sheets
            property_links = {property_id: amber_url}
            comparator.write_comparison_to_sheets([comparison], property_links, competitor)
            logger.info(f"  ✅ Comparison complete for {competitor}")
        
        logger.info(f"\n{'='*80}")
        logger.info(f"✅ FULL PIPELINE COMPLETE FOR {property_id}")
        logger.info(f"{'='*80}")
        return True
        
    except Exception as e:
        logger.error(f"Error running pipeline: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """Main function"""
    import sys
    
    print("\n" + "="*80)
    print("SINGLE PROPERTY FULL PIPELINE TEST")
    print("="*80)
    print("\nThis will:")
    print("1. Clear all cached/backup data for the property")
    print("2. Clear property data from sheets")
    print("3. Reset property status to PENDING")
    print("4. Run full pipeline: Scrape → Extract → Compare")
    print("="*80)
    
    # Get property ID
    if len(sys.argv) > 1:
        property_id = sys.argv[1].upper()
    else:
        # Show available properties
        print("\n📋 Available Properties:")
        properties = get_available_properties()
        
        if not properties:
            print("  ❌ No properties found in Input_Properties sheet")
            return
        
        for i, prop in enumerate(properties, 1):
            print(f"  {i}. {prop['property_id']} - Status: {prop['status']}")
            if prop['amber_url']:
                print(f"     Amber: {prop['amber_url'][:60]}...")
            if prop['uhomes_url']:
                print(f"     UHomes: {prop['uhomes_url'][:60]}...")
        
        print("\nUsage: python3 run_single_property_test.py <Property_ID>")
        print(f"Example: python3 run_single_property_test.py {properties[0]['property_id']}")
        
        # Auto-select first property if only one
        if len(properties) == 1:
            property_id = properties[0]['property_id']
            print(f"\n✅ Auto-selecting: {property_id}")
        else:
            return
    
    # Confirm
    print(f"\n⚠️  This will clear all data for {property_id} and run fresh pipeline")
    try:
        response = input("Continue? (yes/no): ").strip().lower()
        if response not in ['yes', 'y']:
            print("\nCancelled.")
            return
    except (EOFError, KeyboardInterrupt):
        print("\n⚠️ Non-interactive mode. Proceeding...")
    
    # Step 1: Clear cache
    if not clear_property_cache(property_id):
        print("\n❌ Failed to clear cache. Stopping.")
        return
    
    # Step 2: Clear sheet data
    if not clear_property_from_sheets(property_id):
        print("\n❌ Failed to clear sheet data. Stopping.")
        return
    
    # Step 3: Run pipeline
    if not run_full_pipeline(property_id):
        print("\n❌ Pipeline failed. Check logs above.")
        return
    
    print("\n" + "="*80)
    print("✅ TEST COMPLETE!")
    print("="*80)
    print(f"\n📊 Check Google Sheets for {property_id}:")
    print("  - Raw_Scraped_Data: Scraped data")
    print("  - Content_Extraction: Extracted sections")
    print("  - V0_Amber_vs_*: Comparison results")
    print("\n🔍 Validate by checking the actual websites:")


if __name__ == '__main__':
    main()

