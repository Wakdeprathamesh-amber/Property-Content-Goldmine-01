"""
Set up column headers for all sheets in Google Sheets
Supports multi-competitor architecture
"""

# Default to DEV spreadsheet for development/testing
import os
if not os.getenv('SPREADSHEET_NAME'):
    os.environ['SPREADSHEET_NAME'] = 'Property_Comparison_Data_DEV'

from src.sheets_manager import SheetsManager

# =============================================================================
# COMPETITOR CONFIGURATION
# =============================================================================
# Add new competitors here - the system will automatically create columns
# and comparison sheets for each competitor

COMPETITORS = [
    {'id': 'amber', 'name': 'Amber', 'column': 'Amber_URL', 'is_base': True},
    {'id': 'uhomes', 'name': 'UHomes', 'column': 'Uhomes_URL', 'is_base': False},
    {'id': 'universityliving', 'name': 'UniversityLiving', 'column': 'UniversityLiving_URL', 'is_base': False},
    {'id': 'uniacco', 'name': 'UniAcco', 'column': 'UniAcco_URL', 'is_base': False},
    {'id': 'casita', 'name': 'Casita', 'column': 'Casita_URL', 'is_base': False},
    {'id': 'studentcom', 'name': 'StudentCom', 'column': 'StudentCom_URL', 'is_base': False},
    {'id': 'apartments', 'name': 'Apartments', 'column': 'Apartments_URL', 'is_base': False},
    {'id': 'accommodationforstudents', 'name': 'AccommodationForStudents', 'column': 'AccommodationForStudents_URL', 'is_base': False},
]

def get_competitor_columns():
    """Get list of competitor URL columns for Input_Properties"""
    return [c['column'] for c in COMPETITORS]

def get_non_base_competitors():
    """Get list of competitors to compare against Amber"""
    return [c for c in COMPETITORS if not c['is_base']]


def setup_all_headers():
    """Set up headers for all sheets"""
    
    print("=" * 60)
    print("Setting up Google Sheets Headers")
    print("=" * 60)
    
    sheets = SheetsManager()
    
    # Sheet 1: Input_Properties (with all competitor columns)
    print("\n1. Setting up Input_Properties...")
    input_properties_headers = [
        'Property_ID',
        *get_competitor_columns(),  # All competitor URL columns
        'Status',
        'Created_At',
        'Last_Updated'
    ]
    sheets.setup_headers('Input_Properties', input_properties_headers)
    
    # Sheet 2: Raw_Scraped_Data
    print("\n2. Setting up Raw_Scraped_Data...")
    raw_scraped_headers = [
        'Property_ID',
        'Platform',
        'Property_Name',
        'City',
        'Country',
        'Markdown_Content',
        'Raw_JSON_Data',  # Store raw JSON from API scrapers
        'Metadata_JSON',  # Basic metadata (title, description, images, links)
        # Enhanced structured data fields (separate to avoid truncation)
        'Hero_Features_JSON',  # NEW: Hero features (360 tour, video tour, map, etc.)
        'Payment_Details_JSON',  # NEW: Payment details (installments, deposit, guarantor, etc.)
        'Offers_JSON',  # NEW: Offers/promotions list
        'Nearby_Properties_JSON',  # NEW: Nearby properties list
        'Room_Types_JSON',  # NEW: Room types (for UHomes)
        'Property_Metadata_JSON',  # NEW: Additional property metadata (for Amber)
        'Videos_JSON',  # NEW: Videos list with details
        'Virtual_Tours_JSON',  # NEW: Virtual tours list
        # Counts and summaries
        'Images_Count',
        'Images_URLs',  # First 10 image URLs
        'Videos_Count',
        'Virtual_Tours_Count',
        'Links_Count',
        'Word_Count',
        'Scraper_Used',  # Track which scraper was used (amber_api, uhomes_puppeteer, firecrawl)
        'Scraped_At'
    ]
    sheets.setup_headers('Raw_Scraped_Data', raw_scraped_headers)
    
    # Sheet 3: Content_Extraction (structured extracted data)
    print("\n3. Setting up Content_Extraction...")
    content_extraction_headers = [
        'Property_ID',
        'Platform',
        'Property_Name',
        'City',
        'Country',
        # Section-by-section extracted data
        'Hero_Images_Count',
        'Hero_Videos_Count',
        'Hero_Floor_Plans_Count',
        'Hero_Virtual_Tours_Count',
        'Has_Map',
        # About
        'Description_Word_Count',
        'What_We_Love',
        # Room Types
        'Room_Types_Count',
        'Room_Types_JSON',  # Full room type details
        # Amenities
        'Amenities_Count',
        'Amenities_JSON',
        'Rent_Includes_Count',
        'Rent_Includes_JSON',
        'Safety_Security_Count',
        'Property_Features_Count',
        'Property_Features_JSON',
        # Tags
        'Tags_JSON',
        # Offers
        'Offers_Count',
        'Offers_JSON',
        # Payment
        'Display_Price',
        'Min_Price',
        'Max_Price',
        'Payment_Type',
        'Cancellation_Policy',
        # Location
        'Location_JSON',
        'Universities_Count',
        # Rating & Stats
        'Rating',
        'Visitor_Count',
        'Wishlist_Count',
        # Intakes
        'Intakes_JSON',
        # Status
        'Is_Sold_Out',
        'Is_Hot_Pick',
        # Metadata
        'Extracted_At'
    ]
    sheets.setup_headers('Content_Extraction', content_extraction_headers)
    
    # Sheet 4+: Comparison sheets for each competitor pair
    print("\n4. Setting up Comparison Sheets...")
    setup_comparison_sheets(sheets)
    
    print("\n" + "=" * 60)
    print("✅ All headers set up successfully!")
    print("=" * 60)
    print("\nYou can now view your Google Sheet with proper column headers.")
    print("\nConfigured competitors:")
    for c in COMPETITORS:
        status = "🏠 BASE" if c['is_base'] else "📊 Competitor"
        print(f"  - {c['name']}: {status}")
    print("\nNext steps:")
    print("1. Add property URLs to Input_Properties")
    print("2. Run scraping pipeline")
    print("3. Run extraction pipeline")
    print("4. Run comparison for each competitor pair")


def setup_comparison_sheets(sheets: SheetsManager):
    """Set up comparison sheets for each competitor pair (Amber vs Competitor)
    
    NOTE: Comparison sheet headers are now managed by v0_property_comparison.py
    which creates a 3-row hierarchical header structure. This function is kept
    for backwards compatibility but skips comparison sheets to avoid overwriting
    the proper hierarchical headers.
    """
    
    print("  ⚠️  Skipping comparison sheet header setup.")
    print("     Comparison sheets use 3-row hierarchical headers managed by v0_property_comparison.py")
    print("     Run 'python run_comparison_only.py' to set up comparison sheet headers.")
    
    # Don't overwrite comparison sheets - they use 3-row hierarchical headers
    # managed by v0_property_comparison.py
    return


def get_comparison_sheet_headers():
    """
    Get headers for comparison sheets.
    Structure: Property_ID, Property_Name, then alternating Amber/Competitor columns for each metric
    """
    
    # Define sections and their metrics
    sections = [
        # Hero & Media
        ('Hero_Images', 'Hero & Media'),
        ('Hero_Videos', 'Hero & Media'),
        ('Hero_VirtualTours', 'Hero & Media'),
        ('Hero_360Tours', 'Hero & Media'),
        ('Hero_MapToggle', 'Hero & Media'),
        
        # Offers
        ('Offers_Count', 'Offers'),
        ('Offers_HasLivesBy', 'Offers'),
        
        # About Property
        ('About_WordCount', 'About Property'),
        ('About_HasDescription', 'About Property'),
        
        # Room Types
        ('Rooms_Count', 'Room Types'),
        ('Rooms_TenancyOptions', 'Room Types'),
        ('Rooms_HasPricing', 'Room Types'),
        ('Rooms_HasImages', 'Room Types'),
        
        # Amenities
        ('Amenities_Count', 'Amenities'),
        ('Amenities_HasCategories', 'Amenities'),
        
        # Bills Included
        ('Bills_Count', 'Bills Included'),
        
        # Payment & Booking
        ('Payment_HasDeposit', 'Payment'),
        ('Payment_HasInstallments', 'Payment'),
        ('Payment_HasGuarantor', 'Payment'),
        
        # Cancellation
        ('Cancellation_HasPolicy', 'Cancellation'),
        ('Cancellation_WordCount', 'Cancellation'),
        
        # FAQs
        ('FAQs_Count', 'FAQs'),
        
        # Nearby Properties
        ('Nearby_Count', 'Nearby Properties'),
        
        # University Links
        ('Universities_Count', 'University Links'),
    ]
    
    # Build headers: Property_ID, Property_Name, then Amber/Competitor pairs
    headers = ['Property_ID', 'Property_Name', 'City']
    
    for metric, section in sections:
        headers.append(f"{metric}_Amber")
        headers.append(f"{metric}_Competitor")
        headers.append(f"{metric}_Diff")  # Difference (Competitor - Amber)
    
    # Summary columns
    headers.extend([
        'Total_Amber_Score',
        'Total_Competitor_Score',
        'Overall_Diff',
        'Winner',
        'Compared_At'
    ])
    
    return headers


def setup_dev_sheet():
    """Quick setup for development sheet only"""
    import os
    
    # Ensure we're using dev sheet
    current = os.getenv('SPREADSHEET_NAME', '')
    if 'DEV' not in current:
        print("⚠️  Warning: SPREADSHEET_NAME doesn't contain 'DEV'")
        print(f"   Current: {current or '(not set)'}")
        print("   Run: export SPREADSHEET_NAME='Property_Comparison_Data_DEV'")
        return
    
    setup_all_headers()


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == '--dev':
        setup_dev_sheet()
    else:
        setup_all_headers()



