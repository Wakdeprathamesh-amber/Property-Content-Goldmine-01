"""
Run scraping using specialized scrapers (no Firecrawl fallback)
Supports multiple competitors with dynamic URL column detection
"""

import os
import json
import time
import random
from datetime import datetime
from typing import Dict, Any, Tuple, List, Optional
import pandas as pd
from pathlib import Path

# Default to DEV spreadsheet for development/testing
import os
if not os.getenv('SPREADSHEET_NAME'):
    os.environ['SPREADSHEET_NAME'] = 'Property_Comparison_Data_DEV'

from src.sheets_manager import SheetsManager
from src.scrapers.scraper_factory import ScraperFactory, PLATFORM_PATTERNS
from src.utils.logger import setup_logger
from src.utils.rate_limiter import AdaptiveRateLimiter
from src.utils.retry_handler import retry_with_backoff, RateLimitError

logger = setup_logger("MultiBulkScraper")

# =============================================================================
# COMPETITOR CONFIGURATION
# =============================================================================
# Maps column names to platform IDs

COMPETITOR_COLUMNS = {
    'amber': 'Amber_URL',
    'uhomes': 'Uhomes_URL',
    'universityliving': 'UniversityLiving_URL',
    'uniacco': 'UniAcco_URL',
    'casita': 'Casita_URL',
    'studentcom': 'StudentCom_URL',
    'apartments': 'Apartments_URL',
    'accommodationforstudents': 'AccommodationForStudents_URL',
}

def get_competitor_urls(row: pd.Series) -> Dict[str, str]:
    """
    Extract all competitor URLs from a row, skipping empty/null values
    
    Args:
        row: DataFrame row with competitor URL columns
        
    Returns:
        Dict mapping platform name to URL
    """
    urls = {}
    for platform, column in COMPETITOR_COLUMNS.items():
        if column in row.index:
            url = row.get(column)
            if url and pd.notna(url) and str(url).strip():
                urls[platform] = str(url).strip()
    return urls


def scrape_url_api_only(url: str, property_id: str, platform: str, sheets: SheetsManager = None) -> Tuple[bool, List[Any]]:
    """
    Wrapper function for scraping that matches the expected signature in v0_property_comparison.py
    
    Args:
        url: Property URL
        property_id: Property ID
        platform: Platform name (amber, uhomes, universityliving, etc.)
        sheets: SheetsManager instance (optional, for compatibility)
        
    Returns:
        Tuple of (success: bool, scraped_data: list)
    """
    factory = ScraperFactory(prefer_api=True)
    return scrape_url_with_factory(url, property_id, platform, factory)


def scrape_url_with_factory(url: str, property_id: str, platform: str, factory: ScraperFactory, rate_limiter: Optional[AdaptiveRateLimiter] = None) -> Tuple[bool, List[Any]]:
    """
    Scrape URL using the scraper factory (specialized scrapers, no Firecrawl)
    
    Args:
        url: Property URL
        property_id: Property ID
        platform: Platform name (amber, uhomes, universityliving, etc.)
        factory: ScraperFactory instance
        rate_limiter: Optional adaptive rate limiter
        
    Returns:
        Tuple of (success: bool, scraped_data: list)
    """
    logger.info(f"🔥 Scraping {platform} URL for {property_id}: {url}")
    
    def _scrape():
        # Use factory to get appropriate scraper
        result = factory.scrape_url(url, platform=platform, force_firecrawl=False)
        return result
    
    try:
        # Use retry handler with exponential backoff
        result = retry_with_backoff(
            _scrape,
            max_retries=2,
            initial_delay=5.0,
            max_delay=30.0,
            on_rate_limit=lambda: rate_limiter.on_rate_limit(platform) if rate_limiter else None
        )
        
        scraper_used = result.get('scraper_used', result.get('scraper', 'unknown'))
        
        if not result.get('success', False) or 'markdown' not in result:
            error_msg = result.get('error', 'Unknown error')
            logger.error(f"❌ Scraping failed for {url}: {error_msg}")
            logger.error(f"   ⚠️  No Firecrawl fallback - failing")
            
            # Check for rate limiting
            if rate_limiter and _is_rate_limit_error(error_msg):
                rate_limiter.on_rate_limit(platform=platform)
            
            return False, []
        
        # Success - notify rate limiter
        if rate_limiter:
            rate_limiter.on_success()
        
        # Extract data
        markdown = result.get('markdown', '')
        metadata = result.get('metadata', {})
        raw_json = result.get('raw_json', {})
        images = metadata.get('images', []) if metadata else []
        links = metadata.get('links', []) if metadata else []
        videos = metadata.get('videos', []) if metadata else []
        virtual_tours = metadata.get('virtual_tours', []) if metadata else []
        
        # Extract property name
        property_name = metadata.get('title', 'Unknown Property')
        
        # Extract city
        city = 'Unknown'
        if 'london' in url.lower():
            city = 'London'
        elif 'aberdeen' in url.lower():
            city = 'Aberdeen'
        elif 'birmingham' in url.lower():
            city = 'Birmingham'
        elif metadata.get('location'):
            city = metadata.get('location')
        elif metadata.get('location_details', {}).get('city'):
            city = metadata.get('location_details', {}).get('city')
        
        # Count items
        images_count = len(images) if isinstance(images, list) else 0
        videos_count = len(videos) if isinstance(videos, list) else 0
        virtual_tours_count = len(virtual_tours) if isinstance(virtual_tours, list) else 0
        links_count = len(links) if isinstance(links, list) else 0
        word_count = len(markdown.split()) if markdown else 0
        
        # Prepare markdown (truncate if needed)
        markdown_truncated = markdown[:45000] if len(markdown) > 45000 else markdown
        
        # Prepare raw JSON with safe truncation
        raw_json_str = ''
        if raw_json:
            try:
                raw_json_str = json.dumps(raw_json, ensure_ascii=False)
                if len(raw_json_str) > 45000:
                    # FIXED: Truncate at valid JSON boundaries to prevent invalid JSON
                    truncated = raw_json_str[:44700]
                    
                    # Find last valid JSON boundary (comma, closing brace, or closing bracket)
                    last_comma = truncated.rfind(',')
                    last_brace = truncated.rfind('}')
                    last_bracket = truncated.rfind(']')
                    
                    # Find the safest cut point (prefer closing structures)
                    safe_cut_points = [p for p in [last_brace, last_bracket, last_comma] if p > 40000]
                    
                    if safe_cut_points:
                        safe_cut = max(safe_cut_points)
                        truncated = truncated[:safe_cut]
                        # Ensure we close any open structures
                        if truncated.rstrip().endswith(','):
                            truncated = truncated.rstrip().rstrip(',')
                        # Add closing brace if needed
                        if not truncated.rstrip().endswith('}') and not truncated.rstrip().endswith(']'):
                            truncated += '}'
                        raw_json_str = truncated + '..."truncated":true}'
                    else:
                        # Fallback: just truncate and add marker (may create invalid JSON but won't crash)
                        raw_json_str = raw_json_str[:44700] + '..."truncated":true}'
                    
                    logger.warning(f"  ⚠️ JSON truncated to fit Google Sheets (original: {len(json.dumps(raw_json, ensure_ascii=False)):,} chars)")
            except Exception as e:
                logger.warning(f"  ⚠️ Could not serialize JSON: {e}")
                raw_json_str = json.dumps({'error': 'Could not serialize', 'type': str(type(raw_json))}, ensure_ascii=False)
        
        # Basic metadata
        basic_metadata = {
            'title': metadata.get('title', ''),
            'description': metadata.get('description', '')[:1000],
            'images': images[:10],
            'links': links[:20]
        }
        
        # Extract structured data
        hero_features = metadata.get('hero_features', {})
        payment_details = metadata.get('payment_details', {})
        offers = metadata.get('offers', [])
        nearby_properties = metadata.get('nearby_properties', [])
        room_types = metadata.get('room_types', [])
        property_metadata = metadata.get('property_metadata', {})
        reviews = result.get('reviews', {}) or metadata.get('reviews', {})  # Get reviews from result or metadata
        
        # Serialize structured data
        hero_features_json = json.dumps(hero_features, ensure_ascii=False) if hero_features else ''
        payment_details_json = json.dumps(payment_details, ensure_ascii=False) if payment_details else ''
        offers_json = json.dumps(offers, ensure_ascii=False) if offers else ''
        nearby_properties_json = json.dumps(nearby_properties, ensure_ascii=False) if nearby_properties else ''
        room_types_json = json.dumps(room_types, ensure_ascii=False) if room_types else ''
        property_metadata_json = json.dumps(property_metadata, ensure_ascii=False) if property_metadata else ''
        videos_json = json.dumps(videos, ensure_ascii=False) if videos else ''
        virtual_tours_json = json.dumps(virtual_tours, ensure_ascii=False) if virtual_tours else ''
        reviews_json = json.dumps(reviews, ensure_ascii=False) if reviews else ''
        
        # Update basic_metadata to include reviews
        if reviews and reviews.get('review_count', 0) > 0:
            basic_metadata['reviews'] = {
                'review_count': reviews.get('review_count', 0),
                'avg_score': reviews.get('avg_score'),
                'score_desc': reviews.get('score_desc')
            }
        
        # Create data row
        scraped_data = [
            property_id,
            platform,
            property_name,
            city,
            'UK',
            markdown_truncated,
            raw_json_str,
            json.dumps(basic_metadata, ensure_ascii=False),
            hero_features_json,
            payment_details_json,
            offers_json,
            nearby_properties_json,
            room_types_json,
            property_metadata_json,
            videos_json,
            virtual_tours_json,
            images_count,
            ', '.join(images[:10]) if images else '',
            videos_count,
            virtual_tours_count,
            links_count,
            word_count,
            scraper_used,
            datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        ]
        
        # Validate data before returning
        try:
            from src.utils.data_validator import DataValidator
            is_valid, errors = DataValidator.validate_scraped_data(scraped_data, expected_fields=24)
            if not is_valid:
                logger.warning(f"  ⚠️ Data validation warnings: {', '.join(errors)}")
                # Continue anyway, but log the warnings
        except Exception as validation_err:
            logger.warning(f"  ⚠️ Data validation check failed: {validation_err}")
            # Continue anyway - validation is non-blocking
        
        # Save backups
        backup_dir = Path('scraped_data_backup')
        backup_dir.mkdir(exist_ok=True)
        json_backup_dir = Path('scraped_json_backup')
        json_backup_dir.mkdir(exist_ok=True)
        
        filename = backup_dir / f"{property_id}_{platform}_full.md"
        with open(filename, 'w', encoding='utf-8') as f:
            f.write(markdown)
        
        if raw_json:
            json_filename = json_backup_dir / f"{property_id}_{platform}_raw.json"
            with open(json_filename, 'w', encoding='utf-8') as f:
                json.dump(raw_json, f, indent=2, ensure_ascii=False)
        
        logger.info(f"✅ Scraped {platform}: {property_name} ({word_count} words, {images_count} images)")
        
        return True, scraped_data
        
    except Exception as e:
        logger.error(f"❌ Error scraping {url}: {e}")
        
        # Check for rate limiting
        if rate_limiter and _is_rate_limit_error(str(e)):
            rate_limiter.on_rate_limit(platform=platform)
        
        import traceback
        traceback.print_exc()
        return False, []


def _is_rate_limit_error(error_msg: str) -> bool:
    """Check if error message indicates rate limiting"""
    error_lower = str(error_msg).lower()
    return (
        '429' in error_msg or
        'rate limit' in error_lower or
        'too many requests' in error_lower or
        'quota exceeded' in error_lower
    )


def main():
    print("\n" + "="*80)
    print("🔥 MULTI-COMPETITOR BULK PROPERTY SCRAPER")
    print("="*80)
    print("\nThis will:")
    print("1. Find all 'pending' properties in Google Sheets")
    print("2. Scrape ALL competitors with URLs (not just Amber/UHomes)")
    print("3. Use specialized scrapers (no Firecrawl fallback)")
    print("4. Save raw data to 'Raw_Scraped_Data' sheet")
    print("5. Update status based on scraping results")
    print("\n" + "="*80)
    
    try:
        sheets = SheetsManager()
        factory = ScraperFactory(prefer_api=True)
        
        # Initialize adaptive rate limiter
        # Default: 5-10 seconds, but can be overridden via DELAY_MIN/DELAY_MAX env vars
        # For safer production: Set DELAY_MIN=60, DELAY_MAX=90 for 60-90 second gaps
        delay_min = int(os.getenv('DELAY_MIN', '5'))
        delay_max = int(os.getenv('DELAY_MAX', '10'))
        rate_limiter = AdaptiveRateLimiter(
            initial_min=delay_min,
            initial_max=delay_max
        )
        
        # Show supported platforms
        print("\nSupported platforms:")
        for platform, has_scraper in factory.get_supported_platforms().items():
            status = "✅ Specialized scraper" if has_scraper else "⚠️  Firecrawl fallback"
            print(f"  {platform}: {status}")
        print()
        
        # Get pending properties
        df = sheets.read_sheet('Input_Properties')
        pending_df = df[df['Status'] == 'pending']
        
        if len(pending_df) == 0:
            print("No pending properties found")
            return
        
        print(f"\nFound {len(pending_df)} pending properties")
        
        stats = {'total': len(pending_df), 'fully_scraped': 0, 'partial': 0, 'failed': 0}
        
        for idx, row in pending_df.iterrows():
            property_id = row['Property_ID']
            
            # Get all competitor URLs for this property
            competitor_urls = get_competitor_urls(row)
            
            if not competitor_urls:
                logger.warning(f"⚠️ No URLs found for {property_id}, skipping")
                continue
            
            logger.info(f"\n{'='*80}")
            logger.info(f"Processing Property: {property_id}")
            logger.info(f"Competitors: {', '.join(competitor_urls.keys())}")
            logger.info(f"{'='*80}")
            
            # Update status to processing
            try:
                sheets.find_and_update(
                    'Input_Properties',
                    search_col='Property_ID',
                    search_value=property_id,
                    update_col='Status',
                    update_value='processing'
                )
            except Exception as e:
                logger.warning(f"Could not update status: {e}")
            
            success_count = 0
            total_competitors = len(competitor_urls)
            
            # Scrape each competitor
            for platform, url in competitor_urls.items():
                logger.info(f"  📍 Scraping {platform}: {url}")
                
                success, scraped_data = scrape_url_with_factory(url, property_id, platform, factory, rate_limiter)
                
                if success and scraped_data:
                    try:
                        # Ensure headers are set up
                        raw_scraped_headers = [
                            'Property_ID', 'Platform', 'Property_Name', 'City', 'Country',
                            'Markdown_Content', 'Raw_JSON_Data', 'Metadata_JSON',
                            'Hero_Features_JSON', 'Payment_Details_JSON', 'Offers_JSON',
                            'Nearby_Properties_JSON', 'Room_Types_JSON', 'Property_Metadata_JSON',
                            'Videos_JSON', 'Virtual_Tours_JSON',
                            'Images_Count', 'Images_URLs', 'Videos_Count', 'Virtual_Tours_Count',
                            'Links_Count', 'Word_Count', 'Scraper_Used', 'Scraped_At'
                        ]
                        sheets.append_row('Raw_Scraped_Data', scraped_data, expected_headers=raw_scraped_headers)
                        success_count += 1
                        logger.info(f"  ✅ {platform} data saved to sheet")
                    except Exception as e:
                        logger.error(f"Error writing {platform} data to sheet: {e}")
                        import traceback
                        traceback.print_exc()
                else:
                    logger.error(f"  ❌ {platform} scraping failed")
                
                # Wait between requests (except for the last one)
                if platform != list(competitor_urls.keys())[-1]:
                    delay = random.uniform(3, 7)
                    logger.info(f"  ⏳ Waiting {delay:.1f} seconds...")
                    time.sleep(delay)
            
            # Update final status
            if success_count == total_competitors:
                final_status = 'scraped'
                logger.info(f"✅ {property_id} fully scraped ({success_count}/{total_competitors} platforms)")
                stats['fully_scraped'] += 1
            elif success_count > 0:
                final_status = 'partial'
                logger.warning(f"⚠️ {property_id} partially scraped ({success_count}/{total_competitors} platforms)")
                stats['partial'] += 1
            else:
                final_status = 'failed'
                logger.error(f"❌ {property_id} scraping failed (0/{total_competitors} platforms)")
                stats['failed'] += 1
            
            try:
                sheets.find_and_update(
                    'Input_Properties',
                    search_col='Property_ID',
                    search_value=property_id,
                    update_col='Status',
                    update_value=final_status
                )
            except Exception as e:
                logger.warning(f"Could not update final status: {e}")
            
            # Wait between properties
            # This ensures we don't hit the same platform too frequently
            # Default: 5-10 seconds, but can be increased via DELAY_MIN/DELAY_MAX env vars
            if idx < len(pending_df) - 1:
                if rate_limiter:
                    rate_limiter.wait()  # Uses adaptive delays (can be 5-10s or up to 60-120s if rate limited)
                else:
                    delay = random.uniform(delay_min, delay_max)
                    logger.info(f"  ⏳ Waiting {delay:.1f} seconds before next property...")
                    time.sleep(delay)
        
        # Summary
        print("\n" + "="*80)
        print("✅ MULTI-COMPETITOR SCRAPING COMPLETE!")
        print("="*80)
        print(f"Processed: {stats['total']} properties")
        print(f"Fully Scraped: {stats['fully_scraped']} properties")
        print(f"Partial: {stats['partial']} properties")
        print(f"Failed: {stats['failed']} properties")
        
        # Print rate limiter stats
        limiter_stats = rate_limiter.get_stats()
        print(f"\nRate Limiter Stats:")
        print(f"  Current delays: {limiter_stats['delay_min']}-{limiter_stats['delay_max']}s")
        print(f"  Rate limits detected: {limiter_stats['rate_limit_count']}")
        print(f"  Rate limit rate: {limiter_stats['rate_limit_rate']:.2%}")
        
        print("="*80)
        print("\n📊 Check your Google Sheets:")
        print("   - Input_Properties (status updated)")
        print("   - Raw_Scraped_Data (new scraped content)")
        print("="*80 + "\n")
        
    except KeyboardInterrupt:
        print("\n\n⚠️ Scraping interrupted by user")
    except Exception as e:
        print(f"\n\n❌ Error occurred: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()

