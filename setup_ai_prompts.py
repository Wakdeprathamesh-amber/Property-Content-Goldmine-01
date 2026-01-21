"""
Setup AI Prompts Sheet

This script creates and populates the AI_Prompts sheet in Google Sheets
with all default prompts used by the AI analyzer.

Usage:
    python setup_ai_prompts.py [--force]
    
Options:
    --force    Force recreation of sheet (deletes existing sheet)
"""

import sys
import os

# Default to DEV spreadsheet for development/testing
if not os.getenv('SPREADSHEET_NAME'):
    os.environ['SPREADSHEET_NAME'] = 'Property_Comparison_Data_DEV'

import pandas as pd
from src.sheets_manager import SheetsManager
from src.utils.ai_analyzer import AIAnalyzer
from src.utils.logger import setup_logger

logger = setup_logger("PromptSetup")


def create_prompts_sheet(sheets_manager: SheetsManager, force: bool = False):
    """
    Create and populate the AI_Prompts sheet
    
    Args:
        sheets_manager: SheetsManager instance
        force: If True, delete existing sheet and recreate
    """
    sheet_name = 'AI_Prompts'
    
    # Check if sheet exists
    try:
        existing_df = sheets_manager.read_sheet(sheet_name)
        sheet_exists = existing_df is not None and len(existing_df) > 0
    except:
        sheet_exists = False
    
    if sheet_exists and not force:
        logger.info(f"✓ Sheet '{sheet_name}' already exists with {len(existing_df)} rows")
        logger.info("  Use --force to recreate the sheet")
        return
    
    if sheet_exists and force:
        logger.info(f"Deleting existing '{sheet_name}' sheet...")
        try:
            worksheet = sheets_manager.workbook.worksheet(sheet_name)
            sheets_manager.workbook.del_worksheet(worksheet)
            import time
            time.sleep(2)
            logger.info("  ✓ Deleted")
        except Exception as e:
            logger.warning(f"  Could not delete: {e}")
    
    # Create sheet
    logger.info(f"Creating '{sheet_name}' sheet...")
    try:
        sheets_manager.create_sheet(sheet_name, rows=100, cols=10)
        import time
        time.sleep(2)
        logger.info("  ✓ Created")
    except Exception as e:
        logger.warning(f"  Sheet may already exist: {e}")
    
    # Prepare data from AIAnalyzer defaults
    prompt_data = []
    
    for prompt_id, prompt_text in AIAnalyzer.DEFAULT_PROMPTS.items():
        # Determine section and role from prompt_id
        if 'payment_cancellation' in prompt_id:
            section = 'Payment & Cancellation'
        elif 'faq_gaps' in prompt_id:
            section = 'FAQs'
        elif 'about_property' in prompt_id:
            section = 'About Property'
        elif 'amenities' in prompt_id:
            section = 'Amenities'
        else:
            section = 'Unknown'
        
        role = 'system' if 'system' in prompt_id else 'user'
        
        prompt_data.append({
            'prompt_id': prompt_id,
            'section': section,
            'role': role,
            'prompt_text': prompt_text,
            'active': 'TRUE',
            'last_updated': pd.Timestamp.now().strftime('%Y-%m-%d %H:%M:%S'),
            'notes': 'Default prompt - edit carefully, preserve {placeholders}'
        })
    
    # Create DataFrame
    df = pd.DataFrame(prompt_data)
    
    # Write to sheet
    logger.info(f"Writing {len(df)} prompts to sheet...")
    worksheet = sheets_manager.workbook.worksheet(sheet_name)
    
    # Write headers
    headers = ['prompt_id', 'section', 'role', 'prompt_text', 'active', 'last_updated', 'notes']
    worksheet.update([headers], range_name='A1:G1')
    
    # Write data
    data_rows = df[headers].values.tolist()
    if data_rows:
        worksheet.update(values=data_rows, range_name='A2')
    
    logger.info(f"✅ Successfully created '{sheet_name}' sheet with {len(df)} prompts")
    
    # Print summary
    print("\n" + "="*80)
    print("AI PROMPTS SHEET CREATED")
    print("="*80)
    print(f"\nSheet Name: {sheet_name}")
    print(f"Total Prompts: {len(df)}")
    print("\nPrompts by Section:")
    for section in df['section'].unique():
        count = len(df[df['section'] == section])
        print(f"  - {section}: {count} prompts")
    
    print("\n" + "="*80)
    print("IMPORTANT INSTRUCTIONS")
    print("="*80)
    print("""
1. DO NOT delete or rename the 'prompt_id' column - it's used to match prompts
2. DO NOT remove placeholders like {format_instructions}, {amber_amenities}, etc.
3. You CAN edit the prompt text to adjust tone, emphasis, or add instructions
4. Set 'active' to FALSE to use default prompt instead of sheet version
5. The 'notes' column is for your reference only

VALIDATION:
- System automatically validates prompts before use
- If a prompt is invalid, the default will be used automatically
- Check logs for validation errors

TESTING:
- After editing prompts, run: python v0_property_comparison.py
- Review the comparison results to ensure quality
""")
    print("="*80 + "\n")


def main():
    """Main function"""
    force = '--force' in sys.argv
    
    print("\n" + "="*80)
    print("AI PROMPTS SHEET SETUP")
    print("="*80)
    print("\nThis will create the 'AI_Prompts' sheet with all default prompts.")
    
    if force:
        print("⚠️  FORCE mode: Existing sheet will be deleted and recreated")
    
    print("\n" + "="*80 + "\n")
    
    try:
        sheets = SheetsManager()
        create_prompts_sheet(sheets, force=force)
    except Exception as e:
        logger.error(f"Error setting up prompts sheet: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()

