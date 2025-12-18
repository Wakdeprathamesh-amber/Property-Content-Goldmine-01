"""
V0 Property Comparison Tool
Simple property-level comparison between Amber and UHomes

This is a V0 tool - simple, focused, and easy to understand.
Shows property-level differences without complex scoring.
"""

import json
import pandas as pd
import re
from typing import Dict, Any, List, Optional
from datetime import datetime

from src.sheets_manager import SheetsManager
from src.utils.logger import setup_logger
from src.utils.ai_analyzer import AIAnalyzer

logger = setup_logger("V0Comparison")


def normalize_room_type_name(name: str) -> str:
    """
    Normalize room type name for comparison
    - Lowercase
    - Remove special characters
    - Normalize whitespace
    """
    if not name:
        return ''
    normalized = re.sub(r'[^a-z0-9\s]', '', str(name).lower())
    return ' '.join(normalized.split())


def match_tenancy(uhomes_tenancy: Dict, amber_tenancies: List[Dict], price_tolerance: float = 0.05) -> Optional[Dict]:
    """
    Match a UHomes tenancy with an Amber tenancy
    
    Matching criteria:
    - Price within tolerance (default ±5%)
    - Lease dates overlap or are close (±7 days)
    - Lease duration matches (±2 weeks)
    
    Returns: Matched Amber tenancy or None
    """
    uhomes_price = uhomes_tenancy.get('rent_amount') or 0
    uhomes_start = uhomes_tenancy.get('start_date') or uhomes_tenancy.get('available_from')
    uhomes_end = uhomes_tenancy.get('end_date')
    uhomes_duration = uhomes_tenancy.get('lease_time') or 0
    
    for amber_tenancy in amber_tenancies:
        amber_price = amber_tenancy.get('rent_amount') or 0
        
        # Price matching (within tolerance)
        if uhomes_price > 0 and amber_price > 0:
            price_diff = abs(uhomes_price - amber_price) / max(uhomes_price, amber_price)
            if price_diff > price_tolerance:
                continue
        
        # Date matching (if dates available)
        if uhomes_start and amber_tenancy.get('start_date'):
            # Simple date comparison - if dates are close (±7 days), consider it a match
            # Note: This is a simplified check. For exact matching, parse dates properly
            try:
                # Try to match dates (format may vary: DD-MM-YYYY or YYYY-MM-DD)
                amber_start = amber_tenancy.get('start_date') or amber_tenancy.get('available_from')
                if amber_start and uhomes_start:
                    # For now, if dates are provided, check if they're similar strings
                    # More sophisticated date parsing can be added if needed
                    if str(amber_start).strip() == str(uhomes_start).strip():
                        return amber_tenancy
            except:
                pass
        
        # Duration matching (if duration available)
        if uhomes_duration > 0:
            amber_duration = amber_tenancy.get('lease_time') or 0
            if amber_duration > 0:
                duration_diff = abs(uhomes_duration - amber_duration)
                if duration_diff <= 2:  # Within 2 weeks
                    return amber_tenancy
        
        # If price matches and no date/duration mismatch, consider it a match
        if uhomes_price > 0 and amber_price > 0:
            price_diff = abs(uhomes_price - amber_price) / max(uhomes_price, amber_price)
            if price_diff <= price_tolerance:
                return amber_tenancy
    
    return None


class V0PropertyComparison:
    """
    V0 Property Comparison Tool
    
    Compares properties at property level:
    - Shows what each platform has
    - Highlights key differences
    - Simple metrics comparison
    """
    
    def __init__(self):
        self.sheets = SheetsManager()
        self.ai_analyzer = AIAnalyzer(sheets_manager=self.sheets)
        logger.info("✅ V0 Property Comparison initialized")
    
    def compare_property(self, property_id: str) -> Dict[str, Any]:
        """
        Compare a single property between Amber and UHomes
        
        Args:
            property_id: Property ID (e.g., 'P001')
            
        Returns:
            Comparison dictionary
        """
        logger.info(f"\n{'='*80}")
        logger.info(f"Comparing Property: {property_id}")
        logger.info(f"{'='*80}")
        
        try:
            # Read extracted content
            content_df = self.sheets.read_sheet('Content_Extraction')
            property_content = content_df[content_df['Property_ID'] == property_id]
            
            if len(property_content) == 0:
                logger.error(f"No content found for {property_id}")
                return {'error': 'No content found'}
            
            # Get property name
            property_name = property_content.iloc[0]['Property_Name']
            
            # Separate by platform
            amber_content = property_content[property_content['Platform'] == 'amber']
            uhomes_content = property_content[property_content['Platform'] == 'uhomes']
            
            if len(amber_content) == 0 or len(uhomes_content) == 0:
                logger.error(f"Missing platform data for {property_id}")
                return {'error': 'Missing platform data'}
            
            # Build comparison
            comparison = {
                'property_id': property_id,
                'property_name': property_name,
                'compared_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'sections': {}
            }
            
            # Compare each section (excluding Nearby Properties and University Links)
            # Payment and Cancellation are combined into one section with AI analysis
            section_names = [
                'Hero & Media',
                'Offers',
                'About Property',
                'Room Types',
                'Amenities',
                'Payment & Cancellation',  # Combined section
                'FAQs',
                'Reviews'
            ]
            
            for section_name in section_names:
                if section_name == 'Payment & Cancellation':
                    # Handle combined Payment & Cancellation section with AI
                    amber_payment = amber_content[amber_content['Section_Name'] == 'Payment']
                    uhomes_payment = uhomes_content[uhomes_content['Section_Name'] == 'Payment']
                    amber_cancellation = amber_content[amber_content['Section_Name'] == 'Cancellation']
                    uhomes_cancellation = uhomes_content[uhomes_content['Section_Name'] == 'Cancellation']
                    
                    section_comparison = self._compare_payment_cancellation_combined(
                        amber_payment, uhomes_payment, amber_cancellation, uhomes_cancellation
                    )
                else:
                    amber_section = amber_content[amber_content['Section_Name'] == section_name]
                    uhomes_section = uhomes_content[uhomes_content['Section_Name'] == section_name]
                    
                    section_comparison = self._compare_section(
                        section_name, amber_section, uhomes_section
                    )
                comparison['sections'][section_name] = section_comparison
            
            # Calculate summary metrics
            comparison['summary'] = self._calculate_summary(comparison['sections'])
            
            return comparison
            
        except Exception as e:
            logger.error(f"Error comparing {property_id}: {e}")
            import traceback
            traceback.print_exc()
            return {'error': str(e)}
    
    def _compare_section(self, section_name: str, 
                        amber_section: pd.DataFrame,
                        uhomes_section: pd.DataFrame) -> Dict[str, Any]:
        """Compare a single section between platforms"""
        
        # Get data
        amber_data = {}
        uhomes_data = {}
        
        if len(amber_section) > 0:
            amber_row = amber_section.iloc[0]
            amber_json = amber_row.get('Content_JSON', '{}')
            try:
                amber_data = json.loads(amber_json) if amber_json else {}
            except:
                amber_data = {}
        
        if len(uhomes_section) > 0:
            uhomes_row = uhomes_section.iloc[0]
            uhomes_json = uhomes_row.get('Content_JSON', '{}')
            try:
                uhomes_data = json.loads(uhomes_json) if uhomes_json else {}
            except:
                uhomes_data = {}
        
        # Extract key metrics based on section
        comparison = {
            'section': section_name,
            'amber': {},
            'uhomes': {},
            'differences': [],
            'improvement_needed': [],  # Where UHomes does better (Amber needs to improve)
            'uhomes_better_count': 0  # Count of metrics where UHomes is better
        }
        
        if section_name == 'Hero & Media':
            comparison['amber'] = {
                'has_content': amber_data.get('has_content', False),
                'image_count': amber_data.get('image_count', 0),
                'video_count': amber_data.get('video_count', 0),  # Total videos (includes video tours)
                'virtual_tour_count': amber_data.get('virtual_tour_count', 0),  # Total virtual tours (includes 360° and 3D)
                'live_count': amber_data.get('live_count', 0),
                'by_tenant_count': amber_data.get('by_tenant_count', 0),
                'has_map': amber_data.get('has_map', False)
            }
            comparison['uhomes'] = {
                'has_content': uhomes_data.get('has_content', False),
                'image_count': uhomes_data.get('image_count', 0),
                'video_count': uhomes_data.get('video_count', 0),  # Total videos (includes video tours)
                'virtual_tour_count': uhomes_data.get('virtual_tour_count', 0),  # Total virtual tours (includes 360° and 3D)
                'live_count': uhomes_data.get('live_count', 0),
                'by_tenant_count': uhomes_data.get('by_tenant_count', 0),
                'has_map': uhomes_data.get('has_map', False)
            }
            
            # Find differences and track improvement needed
            if comparison['amber']['image_count'] != comparison['uhomes']['image_count']:
                comparison['differences'].append(
                    f"Images: Amber has {comparison['amber']['image_count']}, "
                    f"UHomes has {comparison['uhomes']['image_count']}"
                )
                if comparison['uhomes']['image_count'] > comparison['amber']['image_count']:
                    comparison['improvement_needed'].append('Images')
                    comparison['uhomes_better_count'] += 1
            
            if comparison['amber']['video_count'] != comparison['uhomes']['video_count']:
                comparison['differences'].append(
                    f"Videos: Amber has {comparison['amber']['video_count']}, "
                    f"UHomes has {comparison['uhomes']['video_count']}"
                )
                if comparison['uhomes']['video_count'] > comparison['amber']['video_count']:
                    comparison['improvement_needed'].append('Videos')
                    comparison['uhomes_better_count'] += 1
            
            if comparison['amber']['virtual_tour_count'] != comparison['uhomes']['virtual_tour_count']:
                comparison['differences'].append(
                    f"Virtual Tours: Amber has {comparison['amber']['virtual_tour_count']}, "
                    f"UHomes has {comparison['uhomes']['virtual_tour_count']}"
                )
                if comparison['uhomes']['virtual_tour_count'] > comparison['amber']['virtual_tour_count']:
                    comparison['improvement_needed'].append('Virtual Tours')
                    comparison['uhomes_better_count'] += 1
        
        elif section_name == 'Room Types':
            # Extract room types lists
            amber_room_types = amber_data.get('room_types', [])
            uhomes_room_types = uhomes_data.get('room_types', [])
            
            # Normalize room type names for matching
            amber_room_type_names = {normalize_room_type_name(rt.get('name', '')): rt for rt in amber_room_types if rt.get('name')}
            uhomes_room_type_names = {normalize_room_type_name(rt.get('name', '')): rt for rt in uhomes_room_types if rt.get('name')}
            
            # Find room types only in UHomes
            only_uhomes_room_types = []
            for norm_name, rt in uhomes_room_type_names.items():
                if norm_name not in amber_room_type_names:
                    only_uhomes_room_types.append(rt.get('name', ''))
            
            # Find tenancies only in UHomes (for room types that exist in both)
            only_uhomes_tenancies = []
            for norm_name, uhomes_rt in uhomes_room_type_names.items():
                if norm_name in amber_room_type_names:
                    # Room type exists in both - compare tenancies
                    amber_rt = amber_room_type_names[norm_name]
                    amber_tenancies = amber_rt.get('tenancies', [])
                    uhomes_tenancies = uhomes_rt.get('tenancies', [])
                    
                    for uhomes_tenancy in uhomes_tenancies:
                        matched = match_tenancy(uhomes_tenancy, amber_tenancies)
                        if not matched:
                            # This tenancy is only in UHomes
                            tenancy_info = {
                                'room_type': uhomes_rt.get('name', ''),
                                'price': uhomes_tenancy.get('rent_amount'),
                                'currency': uhomes_tenancy.get('rent_currency', 'GBP'),
                                'start_date': uhomes_tenancy.get('start_date') or uhomes_tenancy.get('available_from'),
                                'end_date': uhomes_tenancy.get('end_date'),
                                'duration': uhomes_tenancy.get('lease_time'),
                                'available': uhomes_tenancy.get('is_available', False) or uhomes_tenancy.get('booking_status', 0) == 1
                            }
                            only_uhomes_tenancies.append(tenancy_info)
            
            comparison['amber'] = {
                'has_content': amber_data.get('has_content', False),
                'room_type_count': amber_data.get('room_type_count', 0),
                'total_tenancies': amber_data.get('total_tenancies', 0),
                'total_available_tenancies': amber_data.get('total_available_tenancies', 0),  # NEW: Available tenancies
                'category_counts': amber_data.get('category_counts', {}),
                'category_tenancy_counts': amber_data.get('category_tenancy_counts', {}),
                'category_available_tenancy_counts': amber_data.get('category_available_tenancy_counts', {}),  # NEW: Available by category
                'total_room_images': amber_data.get('total_room_images', 0),
                'total_room_videos': amber_data.get('total_room_videos', 0),
                'room_types': amber_room_types  # Store full list for comparison
            }
            comparison['uhomes'] = {
                'has_content': uhomes_data.get('has_content', False),
                'room_type_count': uhomes_data.get('room_type_count', 0),
                'total_tenancies': uhomes_data.get('total_tenancies', 0),
                'total_available_tenancies': uhomes_data.get('total_available_tenancies', 0),  # NEW: Available tenancies
                'category_counts': uhomes_data.get('category_counts', {}),
                'category_tenancy_counts': uhomes_data.get('category_tenancy_counts', {}),
                'category_available_tenancy_counts': uhomes_data.get('category_available_tenancy_counts', {}),  # NEW: Available by category
                'total_room_images': uhomes_data.get('total_room_images', 0),
                'total_room_videos': uhomes_data.get('total_room_videos', 0),
                'room_types': uhomes_room_types,  # Store full list for comparison
                'only_uhomes_room_types': only_uhomes_room_types,  # Room types only in UHomes
                'only_uhomes_tenancies': only_uhomes_tenancies  # Tenancies only in UHomes (for matching room types)
            }
            
            # Find differences and track improvement needed
            if comparison['amber']['room_type_count'] != comparison['uhomes']['room_type_count']:
                comparison['differences'].append(
                    f"Room Types: Amber has {comparison['amber']['room_type_count']}, "
                    f"UHomes has {comparison['uhomes']['room_type_count']}"
                )
                if comparison['uhomes']['room_type_count'] > comparison['amber']['room_type_count']:
                    comparison['improvement_needed'].append('Room Type Count')
                    comparison['uhomes_better_count'] += 1
            
            # Compare total tenancies (all including sold out)
            if comparison['amber']['total_tenancies'] != comparison['uhomes']['total_tenancies']:
                comparison['differences'].append(
                    f"Total Tenancies: Amber has {comparison['amber']['total_tenancies']}, "
                    f"UHomes has {comparison['uhomes']['total_tenancies']}"
                )
                if comparison['uhomes']['total_tenancies'] > comparison['amber']['total_tenancies']:
                    comparison['improvement_needed'].append('Total Tenancies')
                    comparison['uhomes_better_count'] += 1
            
            # Compare available tenancies (NEW: matches what website shows)
            amber_available = comparison['amber']['total_available_tenancies']
            uhomes_available = comparison['uhomes']['total_available_tenancies']
            if amber_available != uhomes_available:
                comparison['differences'].append(
                    f"Available Tenancies: Amber has {amber_available}, UHomes has {uhomes_available}"
                )
                if uhomes_available > amber_available:
                    comparison['improvement_needed'].append('Available Tenancies')
                    comparison['uhomes_better_count'] += 1
            
            # Compare categories (room type counts)
            amber_cats = comparison['amber']['category_counts']
            uhomes_cats = comparison['uhomes']['category_counts']
            for cat in ['Studio', 'Ensuite', 'Non Ensuite']:
                amber_count = amber_cats.get(cat, 0)
                uhomes_count = uhomes_cats.get(cat, 0)
                if amber_count != uhomes_count:
                    comparison['differences'].append(
                        f"{cat} Room Types: Amber has {amber_count}, UHomes has {uhomes_count}"
                    )
                    if uhomes_count > amber_count:
                        comparison['improvement_needed'].append(f'{cat} Room Type Count')
                        comparison['uhomes_better_count'] += 1
            
            # Compare total tenancy counts per category (all tenancies)
            amber_tenancy_cats = comparison['amber']['category_tenancy_counts']
            uhomes_tenancy_cats = comparison['uhomes']['category_tenancy_counts']
            for cat in ['Studio', 'Ensuite', 'Non Ensuite']:
                amber_tenancy = amber_tenancy_cats.get(cat, 0)
                uhomes_tenancy = uhomes_tenancy_cats.get(cat, 0)
                if amber_tenancy != uhomes_tenancy:
                    comparison['differences'].append(
                        f"{cat} Total Tenancies: Amber has {amber_tenancy}, UHomes has {uhomes_tenancy}"
                    )
                    if uhomes_tenancy > amber_tenancy:
                        comparison['improvement_needed'].append(f'{cat} Total Tenancy Count')
                        comparison['uhomes_better_count'] += 1
            
            # Compare available tenancy counts per category (NEW: matches what website shows)
            amber_available_cats = comparison['amber']['category_available_tenancy_counts']
            uhomes_available_cats = comparison['uhomes']['category_available_tenancy_counts']
            for cat in ['Studio', 'Ensuite', 'Non Ensuite']:
                amber_available = amber_available_cats.get(cat, 0)
                uhomes_available = uhomes_available_cats.get(cat, 0)
                if amber_available != uhomes_available:
                    comparison['differences'].append(
                        f"{cat} Available Tenancies: Amber has {amber_available}, UHomes has {uhomes_available}"
                    )
                    if uhomes_available > amber_available:
                        comparison['improvement_needed'].append(f'{cat} Available Tenancy Count')
                        comparison['uhomes_better_count'] += 1
        
        elif section_name == 'Amenities':
            # Only use property-level amenities (what's shown on website)
            amber_amenities = amber_data.get('amenities', []) or []
            uhomes_amenities = uhomes_data.get('amenities', []) or []

            comparison['amber'] = {
                'has_content': amber_data.get('has_content', False),
                'amenity_count': amber_data.get('amenity_count', len(amber_amenities)),
                'amenities': amber_amenities
            }
            comparison['uhomes'] = {
                'has_content': uhomes_data.get('has_content', False),
                'amenity_count': uhomes_data.get('amenity_count', len(uhomes_amenities)),
                'amenities': uhomes_amenities
            }
            
            # Simple rule-based count comparison (kept as-is)
            if comparison['amber']['amenity_count'] != comparison['uhomes']['amenity_count']:
                comparison['differences'].append(
                    f"Amenities: Amber has {comparison['amber']['amenity_count']}, "
                    f"UHomes has {comparison['uhomes']['amenity_count']}"
                )
                if comparison['uhomes']['amenity_count'] > comparison['amber']['amenity_count']:
                    comparison['improvement_needed'].append('Amenity Count')
                    comparison['uhomes_better_count'] += 1
            
            # Use AI to find semantic overlaps and unique amenities
            ai_amenity_analysis = self.ai_analyzer.analyze_amenity_gaps(
                amber_amenities=amber_amenities,
                uhomes_amenities=uhomes_amenities
            )

            uhomes_unique = ai_amenity_analysis.get('uhomes_unique', []) or []

            # If AI returns nothing but we have data, fall back to normalized rule-based unique detection
            if not uhomes_unique and (amber_amenities or uhomes_amenities):
                import re

                def normalize_amenity(amenity):
                    """Normalize amenity name for comparison (fallback)"""
                    if not amenity:
                        return ''
                    normalized = re.sub(r'[^a-z0-9\s]', '', str(amenity).lower())
                    return ' '.join(normalized.split())

                amber_norm = {normalize_amenity(a): a for a in amber_amenities if a and str(a).strip()}
                uhomes_norm = {normalize_amenity(u): u for u in uhomes_amenities if u and str(u).strip()}

                amber_keys = set(amber_norm.keys())
                uhomes_keys = set(uhomes_norm.keys())
                only_uhomes_keys = uhomes_keys - amber_keys
                uhomes_unique = sorted([uhomes_norm[k] for k in only_uhomes_keys])

            # Store list for sheet output (only unique to UHomes, AI-first, fallback to rule-based)
            comparison['uhomes']['only_uhomes_amenities'] = sorted(uhomes_unique)
            comparison['only_uhomes_count'] = len(uhomes_unique)

            if uhomes_unique:
                comparison['differences'].append(
                    f"Only in UHomes: {', '.join(list(comparison['uhomes']['only_uhomes_amenities'])[:5])}"
                )
                comparison['improvement_needed'].append(f'Unique Amenities ({len(uhomes_unique)} more)')
                comparison['uhomes_better_count'] += 1
        
        elif section_name == 'Offers':
            comparison['amber'] = {
                'has_content': amber_data.get('has_content', False),
                'offer_count': amber_data.get('offer_count', 0),
                'offers': amber_data.get('offers', [])
            }
            comparison['uhomes'] = {
                'has_content': uhomes_data.get('has_content', False),
                'offer_count': uhomes_data.get('offer_count', 0),
                'offers': uhomes_data.get('offers', [])
            }
            
            if comparison['amber']['offer_count'] != comparison['uhomes']['offer_count']:
                comparison['differences'].append(
                    f"Offers: Amber has {comparison['amber']['offer_count']}, "
                    f"UHomes has {comparison['uhomes']['offer_count']}"
                )
                if comparison['uhomes']['offer_count'] > comparison['amber']['offer_count']:
                    comparison['improvement_needed'].append('Offer Count')
                    comparison['uhomes_better_count'] += 1
        
        elif section_name == 'About Property':
            # Get content for AI analysis
            amber_content = amber_data.get('content', '')
            uhomes_content = uhomes_data.get('content', '')
            amber_all_desc = amber_data.get('all_descriptions', {})
            uhomes_all_desc = uhomes_data.get('all_descriptions', {})
            amber_highlights = amber_data.get('highlights', [])
            uhomes_highlights = uhomes_data.get('highlights', [])
            
            # Use AI to analyze content differences
            ai_analysis = self.ai_analyzer.analyze_about_property(
                amber_content, 
                uhomes_content,
                amber_all_desc,
                uhomes_all_desc,
                amber_highlights,
                uhomes_highlights
            )
            
            comparison['amber'] = {
                'has_content': amber_data.get('has_content', False),
                'word_count': amber_data.get('word_count', 0)
            }
            comparison['uhomes'] = {
                'has_content': uhomes_data.get('has_content', False),
                'word_count': uhomes_data.get('word_count', 0)
            }
            comparison['ai_analysis'] = ai_analysis
            
            if comparison['amber']['word_count'] != comparison['uhomes']['word_count']:
                diff = abs(comparison['amber']['word_count'] - comparison['uhomes']['word_count'])
                comparison['differences'].append(
                    f"Word count: Amber has {comparison['amber']['word_count']}, "
                    f"UHomes has {comparison['uhomes']['word_count']} (difference: {diff})"
                )
                if comparison['uhomes']['word_count'] > comparison['amber']['word_count']:
                    comparison['improvement_needed'].append('Word Count')
                    comparison['uhomes_better_count'] += 1
            
            # Add AI-identified improvements to uhomes_better_count
            if ai_analysis.get('improvement_needed'):
                comparison['uhomes_better_count'] += len(ai_analysis['improvement_needed'])
        
        elif section_name == 'FAQs':
            # Get FAQ lists for AI analysis
            amber_faqs = amber_data.get('faqs', [])
            uhomes_faqs = uhomes_data.get('faqs', [])
            
            # Use AI to identify missing FAQs
            ai_analysis = self.ai_analyzer.analyze_faq_gaps(amber_faqs, uhomes_faqs)
            
            comparison['amber'] = {
                'has_content': amber_data.get('has_content', False),
                'faq_count': amber_data.get('faq_count', 0),
                'faqs': amber_faqs
            }
            comparison['uhomes'] = {
                'has_content': uhomes_data.get('has_content', False),
                'faq_count': uhomes_data.get('faq_count', 0),
                'faqs': uhomes_faqs,
                'missing_faqs_in_amber': ai_analysis.get('missing_faqs', [])
            }
            
            # Rule-based count comparison
            if comparison['amber']['faq_count'] != comparison['uhomes']['faq_count']:
                comparison['differences'].append(
                    f"FAQs: Amber has {comparison['amber']['faq_count']}, "
                    f"UHomes has {comparison['uhomes']['faq_count']}"
                )
                if comparison['uhomes']['faq_count'] > comparison['amber']['faq_count']:
                    comparison['improvement_needed'].append('FAQ Count')
                    comparison['uhomes_better_count'] += 1
            
            # AI-based gap analysis
            missing_faqs = ai_analysis.get('missing_faqs', [])
            if missing_faqs:
                comparison['differences'].append(
                    f"Missing FAQs in Amber: {len(missing_faqs)} FAQs"
                )
                comparison['improvement_needed'].append(f'Missing FAQs ({len(missing_faqs)} FAQs)')
                comparison['uhomes_better_count'] += 1
            
            comparison['ai_analysis'] = {
                'missing_faqs': missing_faqs,
                'unique_topics': ai_analysis.get('unique_topics', [])
            }
        
        elif section_name == 'Reviews':
            comparison['amber'] = {
                'has_content': amber_data.get('has_reviews', False),
                'review_count': amber_data.get('review_count', 0)
            }
            comparison['uhomes'] = {
                'has_content': uhomes_data.get('has_reviews', False),
                'review_count': uhomes_data.get('review_count', 0)
            }
            
            if comparison['amber']['review_count'] != comparison['uhomes']['review_count']:
                comparison['differences'].append(
                    f"Reviews: Amber has {comparison['amber']['review_count']}, "
                    f"UHomes has {comparison['uhomes']['review_count']}"
                )
                if comparison['uhomes']['review_count'] > comparison['amber']['review_count']:
                    comparison['improvement_needed'].append('Review Count')
                    comparison['uhomes_better_count'] += 1
        
        return comparison
    
    def _compare_payment_cancellation_combined(
        self,
        amber_payment: pd.DataFrame,
        uhomes_payment: pd.DataFrame,
        amber_cancellation: pd.DataFrame,
        uhomes_cancellation: pd.DataFrame
    ) -> Dict[str, Any]:
        """
        Compare Payment & Cancellation sections combined using AI analysis
        
        Args:
            amber_payment: Amber payment section DataFrame
            uhomes_payment: UHomes payment section DataFrame
            amber_cancellation: Amber cancellation section DataFrame
            uhomes_cancellation: UHomes cancellation section DataFrame
            
        Returns:
            Comparison dictionary with AI analysis
        """
        # Extract data from DataFrames
        amber_payment_data = {}
        uhomes_payment_data = {}
        amber_cancellation_data = {}
        uhomes_cancellation_data = {}
        
        if len(amber_payment) > 0:
            amber_json = amber_payment.iloc[0].get('Content_JSON', '{}')
            try:
                amber_payment_data = json.loads(amber_json) if amber_json else {}
            except:
                amber_payment_data = {}
        
        if len(uhomes_payment) > 0:
            uhomes_json = uhomes_payment.iloc[0].get('Content_JSON', '{}')
            try:
                uhomes_payment_data = json.loads(uhomes_json) if uhomes_json else {}
            except:
                uhomes_payment_data = {}
        
        if len(amber_cancellation) > 0:
            amber_json = amber_cancellation.iloc[0].get('Content_JSON', '{}')
            try:
                amber_cancellation_data = json.loads(amber_json) if amber_json else {}
            except:
                amber_cancellation_data = {}
        
        if len(uhomes_cancellation) > 0:
            uhomes_json = uhomes_cancellation.iloc[0].get('Content_JSON', '{}')
            try:
                uhomes_cancellation_data = json.loads(uhomes_json) if uhomes_json else {}
            except:
                uhomes_cancellation_data = {}
        
        # Use AI to analyze payment & cancellation
        ai_analysis = self.ai_analyzer.analyze_payment_cancellation(
            amber_payment_data,
            uhomes_payment_data,
            amber_cancellation_data,
            uhomes_cancellation_data
        )
        
        comparison = {
            'section': 'Payment & Cancellation',
            'amber': {
                'has_content': amber_payment_data.get('has_content', False) or amber_cancellation_data.get('has_cancellation_policy', False)
            },
            'uhomes': {
                'has_content': uhomes_payment_data.get('has_content', False) or uhomes_cancellation_data.get('has_cancellation_policy', False)
            },
            'differences': [],
            'improvement_needed': ai_analysis.get('improvement_needed', []),
            'uhomes_better_count': len(ai_analysis.get('improvement_needed', [])),
            'ai_analysis': {
                'uhomes_only': ai_analysis.get('uhomes_only', []),
                'improvement_needed': ai_analysis.get('improvement_needed', []),
                'summary': ai_analysis.get('summary', '')
            }
        }
        
        # Add differences from AI analysis
        if ai_analysis.get('uhomes_only'):
            comparison['differences'].append(
                f"UHomes only features: {len(ai_analysis['uhomes_only'])} items"
            )
        if ai_analysis.get('improvement_needed'):
            comparison['differences'].extend([
                f"Improvement: {item}" for item in ai_analysis['improvement_needed'][:5]
            ])
        
        return comparison
    
    def _get_hierarchical_headers(self) -> tuple:
        """
        Get 3-row hierarchical headers for Sheets
        
        Returns:
            Tuple of (row1_sections, row2_subsections, row3_platforms, merge_ranges, row2_merge_ranges)
            merge_ranges: List of dicts with merge info for section headers (row 1)
            row2_merge_ranges: List of dicts with merge info for sub-section headers (row 2)
        """
        # Row 1: Section names (will be merged)
        row1 = ['Property_ID', 'Property_Name', 'Link']
        
        # Row 2: Sub-section names
        row2 = ['', '', '']  # First 3 columns empty (for Property_ID, Name, Link)
        
        # Row 3: Platform names (Amber | UHomes)
        row3 = ['', '', '']  # First 3 columns empty
        
        # Track merge ranges: {section_name: (start_col, end_col)}
        merge_ranges = []
        row2_merge_ranges = []  # Track merges for row 2 sub-sections
        current_col = 3  # Start after Property_ID, Property_Name, Link (0-indexed: 0,1,2)
        
        # Hero & Media section (SIMPLIFIED: 5 columns only)
        section_start = current_col
        subsections = ['Images', 'Videos', 'Virtual Tours', 'Lives', 'By Tenants']
        for sub in subsections:
            sub_start = current_col
            row2.extend([sub, ''])  # Sub-section name, empty (for UHomes)
            row3.extend(['Amber', 'UHomes'])
            # Track merge for this sub-section (spans 2 columns)
            row2_merge_ranges.append({
                'subsection': sub,
                'start_col': sub_start + 1,  # 1-indexed
                'end_col': sub_start + 2,
                'row': 2
            })
            current_col += 2
        merge_ranges.append({
            'section': 'Hero & Media',
            'start_col': section_start + 1,  # 1-indexed for Sheets API
            'end_col': current_col,  # current_col is already at the next position (0-indexed)
            'row': 1
        })
        row1.extend(['Hero & Media'] * (current_col - section_start))
        
        # Offers section
        section_start = current_col
        sub_start = current_col
        row2.extend(['Count', ''])
        row3.extend(['Amber', 'UHomes'])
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
        row3.extend(['Amber', 'UHomes'])
        row2_merge_ranges.append({
            'subsection': 'Word Count',
            'start_col': sub_start + 1,
            'end_col': sub_start + 2,
            'row': 2
        })
        current_col += 2
        # AI Analysis column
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
            row3.extend(['Amber', 'UHomes'])
            row2_merge_ranges.append({
                'subsection': sub,
                'start_col': sub_start + 1,
                'end_col': sub_start + 2,
                'row': 2
            })
            current_col += 2
        
        # Room types only in UHomes (single column)
        row2.append('Room Types Only in UHomes')
        row3.append('(JSON List)')
        current_col += 1
        
        # Tenancies only in UHomes (single column)
        row2.append('Tenancies Only in UHomes')
        row3.append('(JSON List)')
        current_col += 1
        
        merge_ranges.append({
            'section': 'Room Types',
            'start_col': section_start + 1,
            'end_col': current_col,
            'row': 1
        })
        row1.extend(['Room Types'] * (current_col - section_start))
        
        # Amenities section (property-level only)
        section_start = current_col
        # Count sub-section (spans 2 columns)
        sub_start = current_col
        row2.extend(['Count', ''])
        row3.extend(['Amber', 'UHomes'])
        row2_merge_ranges.append({
            'subsection': 'Count',
            'start_col': sub_start + 1,
            'end_col': sub_start + 2,
            'row': 2
        })
        current_col += 2
        # Unique to UHomes count (single column)
        row2.append('Unique to UHomes')
        row3.append('Count')
        current_col += 1
        # Only in UHomes (JSON List) - single column
        row2.append('Only in UHomes')
        row3.append('(JSON List)')
        current_col += 1
        merge_ranges.append({
            'section': 'Amenities',
            'start_col': section_start + 1,
            'end_col': current_col,
            'row': 1
        })
        row1.extend(['Amenities'] * (current_col - section_start))
        
            # Payment & Cancellation section (combined, AI analysis only)
        section_start = current_col
        # AI Analysis Summary (single column)
        row2.append('AI Analysis')
        row3.append('(JSON)')
        current_col += 1
        # Single column section - no merge needed, but add to merge_ranges for tracking
        merge_ranges.append({
            'section': 'Payment/Cancellation',
            'start_col': section_start + 1,  # 1-indexed
            'end_col': section_start + 1,  # Same as start for single column (1-indexed)
            'row': 1,
            'single_column': True  # Flag to skip merging
        })
        row1.append('Payment/Cancellation')  # Single column, no need to repeat
        
        # FAQs section
        section_start = current_col
        # Sub-headers: Count (Amber/UHomes), Missing FAQs (AI)
        row2.extend(['Count', ''])  # Count spans 2 columns (Amber/UHomes)
        row3.extend(['Amber', 'UHomes'])
        row2_merge_ranges.append({
            'subsection': 'Count',
            'start_col': section_start + 1,  # 1-indexed
            'end_col': section_start + 2,  # 1-indexed
            'row': 2
        })
        current_col += 2
        row2.append('Missing FAQs (AI)')
        row3.append('(JSON List)')
        current_col += 1
        # Section spans from section_start to current_col-1 (0-indexed)
        # In 1-indexed: from section_start+1 to current_col
        merge_ranges.append({
            'section': 'FAQs',
            'start_col': section_start + 1,  # 1-indexed: first column of FAQs
            'end_col': current_col,  # 1-indexed: current_col in 0-indexed is current_col+1 in 1-indexed, but we want current_col-1+1=current_col
            'row': 1
        })
        row1.extend(['FAQs'] * (current_col - section_start))
        
        # Reviews section
        section_start = current_col
        sub_start = current_col
        row2.extend(['Count', ''])
        row3.extend(['Amber', 'UHomes'])
        row2_merge_ranges.append({
            'subsection': 'Count',
            'start_col': sub_start + 1,
            'end_col': sub_start + 2,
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
        
        # Total Improvement Areas (single column, spans all 3 rows)
        row1.append('Total Improvement Areas')
        row2.append('')
        row3.append('')
        merge_ranges.append({
            'section': 'Total Improvement Areas',
            'start_col': current_col + 1,
            'end_col': current_col + 1,
            'row': 1,
            'span_rows': True  # Merge across 3 rows
        })
        
        return row1, row2, row3, merge_ranges, row2_merge_ranges
    
    def _get_sheets_headers(self) -> List[str]:
        """Get flat column headers (for backward compatibility)"""
        _, row2, row3, _, _ = self._get_hierarchical_headers()
        # Return row3 (platform names) as the actual column headers
        return row3
    
    def _generate_sheets_row(self, comparison: Dict[str, Any], property_link: str = '') -> List[Any]:
        """Generate a flat row for Sheets from comparison data"""
        sections = comparison.get('sections', {})
        
        # Helper to get values safely
        def get_section_value(section_name: str, key: str, platform: str, default=0):
            section = sections.get(section_name, {})
            platform_data = section.get(platform, {})
            return platform_data.get(key, default)
        
        def get_bool_value(value):
            return 'Yes' if value else 'No'
        
        # Helper to get list length
        def get_list_length(section_name: str, key: str, platform: str):
            value = get_section_value(section_name, key, platform, [])
            return len(value) if isinstance(value, list) else 0

        def get_category_count(category: str, platform: str) -> int:
            """Safe getter for category-wise room type counts"""
            counts = get_section_value('Room Types', 'category_counts', platform, {})
            return counts.get(category, 0) if isinstance(counts, dict) else 0

        def get_category_available_tenancies(category: str, platform: str) -> int:
            """Safe getter for category-wise available tenancies with fallback"""
            available_counts = get_section_value('Room Types', 'category_available_tenancy_counts', platform, {})
            if isinstance(available_counts, dict):
                return available_counts.get(category, 0)
            tenancy_counts = get_section_value('Room Types', 'category_tenancy_counts', platform, {})
            return tenancy_counts.get(category, 0) if isinstance(tenancy_counts, dict) else 0
        
        # Calculate total improvement areas
        total_improvement = sum(
            section.get('uhomes_better_count', 0) 
            for section in sections.values()
        )
        
        # Build row
        row = [
            comparison.get('property_id', ''),
            comparison.get('property_name', ''),
            property_link,
            # Hero & Media (SIMPLIFIED: 5 columns only)
            get_section_value('Hero & Media', 'image_count', 'amber', 0),
            get_section_value('Hero & Media', 'image_count', 'uhomes', 0),
            get_section_value('Hero & Media', 'video_count', 'amber', 0),  # Total videos (includes video tours)
            get_section_value('Hero & Media', 'video_count', 'uhomes', 0),
            get_section_value('Hero & Media', 'virtual_tour_count', 'amber', 0),  # Total virtual tours (includes 360° and 3D)
            get_section_value('Hero & Media', 'virtual_tour_count', 'uhomes', 0),
            get_section_value('Hero & Media', 'live_count', 'amber', 0),  # Lives (UHomes only)
            get_section_value('Hero & Media', 'live_count', 'uhomes', 0),
            get_section_value('Hero & Media', 'by_tenant_count', 'amber', 0),  # By Tenants (UHomes only)
            get_section_value('Hero & Media', 'by_tenant_count', 'uhomes', 0),
            # Offers
            get_section_value('Offers', 'offer_count', 'amber', 0),
            get_section_value('Offers', 'offer_count', 'uhomes', 0),
            # About Property
            get_section_value('About Property', 'word_count', 'amber', 0),
            get_section_value('About Property', 'word_count', 'uhomes', 0),
            # About Property AI Analysis
            json.dumps(sections.get('About Property', {}).get('ai_analysis', {}), ensure_ascii=False),
            # Room Types
            get_section_value('Room Types', 'room_type_count', 'amber', 0),
            get_section_value('Room Types', 'room_type_count', 'uhomes', 0),
            # Category-wise room type counts
            get_category_count('Studio', 'amber'),
            get_category_count('Studio', 'uhomes'),
            get_category_count('Ensuite', 'amber'),
            get_category_count('Ensuite', 'uhomes'),
            get_category_count('Non Ensuite', 'amber'),
            get_category_count('Non Ensuite', 'uhomes'),
            # Available tenancies (matches website display)
            get_section_value('Room Types', 'total_available_tenancies', 'amber', 0) if get_section_value('Room Types', 'total_available_tenancies', 'amber', None) is not None else get_section_value('Room Types', 'total_tenancies', 'amber', 0),
            get_section_value('Room Types', 'total_available_tenancies', 'uhomes', 0) if get_section_value('Room Types', 'total_available_tenancies', 'uhomes', None) is not None else get_section_value('Room Types', 'total_tenancies', 'uhomes', 0),
            # Total tenancies (all inventory including sold out)
            get_section_value('Room Types', 'total_tenancies', 'amber', 0),
            get_section_value('Room Types', 'total_tenancies', 'uhomes', 0),
            # Available tenancy counts per category (matches website)
            get_category_available_tenancies('Studio', 'amber'),
            get_category_available_tenancies('Studio', 'uhomes'),
            get_category_available_tenancies('Ensuite', 'amber'),
            get_category_available_tenancies('Ensuite', 'uhomes'),
            get_category_available_tenancies('Non Ensuite', 'amber'),
            get_category_available_tenancies('Non Ensuite', 'uhomes'),
            # Room types only in UHomes (JSON list)
            json.dumps(sections.get('Room Types', {}).get('uhomes', {}).get('only_uhomes_room_types', []), ensure_ascii=False),
            # Tenancies only in UHomes (JSON list)
            json.dumps(sections.get('Room Types', {}).get('uhomes', {}).get('only_uhomes_tenancies', []), ensure_ascii=False),
            # Amenities (property-level only)
            get_section_value('Amenities', 'amenity_count', 'amber', 0),
            get_section_value('Amenities', 'amenity_count', 'uhomes', 0),
            # Unique to UHomes count
            sections.get('Amenities', {}).get('only_uhomes_count', 0),
            # Only in UHomes (JSON list)
            json.dumps(sections.get('Amenities', {}).get('uhomes', {}).get('only_uhomes_amenities', [])),
            # Payment & Cancellation (combined, AI analysis only)
            json.dumps(sections.get('Payment & Cancellation', {}).get('ai_analysis', {}), ensure_ascii=False),
            # FAQs
            get_section_value('FAQs', 'faq_count', 'amber', 0),
            get_section_value('FAQs', 'faq_count', 'uhomes', 0),
            # Missing FAQs in Amber (AI analysis)
            json.dumps(sections.get('FAQs', {}).get('uhomes', {}).get('missing_faqs_in_amber', []), ensure_ascii=False),
            # Reviews
            get_section_value('Reviews', 'review_count', 'amber', 0),
            get_section_value('Reviews', 'review_count', 'uhomes', 0),
            # Total Improvement Areas
            total_improvement
        ]
        
        return row
    
    def _calculate_summary(self, sections: Dict[str, Dict]) -> Dict[str, Any]:
        """Calculate summary metrics"""
        summary = {
            'total_sections': len(sections),
            'sections_with_differences': 0,
            'sections_with_content_amber': 0,
            'sections_with_content_uhomes': 0,
            'key_differences': []
        }
        
        for section_name, section_data in sections.items():
            amber_has = section_data.get('amber', {}).get('has_content', False)
            uhomes_has = section_data.get('uhomes', {}).get('has_content', False)
            
            if amber_has:
                summary['sections_with_content_amber'] += 1
            if uhomes_has:
                summary['sections_with_content_uhomes'] += 1
            
            differences = section_data.get('differences', [])
            if differences:
                summary['sections_with_differences'] += 1
                summary['key_differences'].extend(differences[:2])  # Top 2 per section
        
        return summary
    
    def generate_report(self, property_id: str, output_format: str = 'text') -> str:
        """
        Generate a human-readable comparison report
        
        Args:
            property_id: Property ID
            output_format: 'text' or 'json'
            
        Returns:
            Report string
        """
        comparison = self.compare_property(property_id)
        
        if 'error' in comparison:
            return f"Error: {comparison['error']}"
        
        if output_format == 'json':
            return json.dumps(comparison, indent=2, ensure_ascii=False)
        
        # Text format
        report_lines = []
        report_lines.append("="*80)
        report_lines.append(f"PROPERTY COMPARISON REPORT")
        report_lines.append("="*80)
        report_lines.append(f"Property ID: {comparison['property_id']}")
        report_lines.append(f"Property Name: {comparison['property_name']}")
        report_lines.append(f"Compared At: {comparison['compared_at']}")
        report_lines.append("")
        
        # Summary
        summary = comparison['summary']
        report_lines.append("SUMMARY")
        report_lines.append("-"*80)
        report_lines.append(f"Total Sections: {summary['total_sections']}")
        report_lines.append(f"Sections with Content (Amber): {summary['sections_with_content_amber']}")
        report_lines.append(f"Sections with Content (UHomes): {summary['sections_with_content_uhomes']}")
        report_lines.append(f"Sections with Differences: {summary['sections_with_differences']}")
        report_lines.append("")
        
        if summary['key_differences']:
            report_lines.append("KEY DIFFERENCES")
            report_lines.append("-"*80)
            for diff in summary['key_differences'][:10]:  # Top 10
                report_lines.append(f"  • {diff}")
            report_lines.append("")
        
        # Section details
        report_lines.append("SECTION DETAILS")
        report_lines.append("-"*80)
        
        for section_name, section_data in comparison['sections'].items():
            report_lines.append(f"\n{section_name}")
            report_lines.append("-"*40)
            
            amber = section_data.get('amber', {})
            uhomes = section_data.get('uhomes', {})
            differences = section_data.get('differences', [])
            
            # Show key metrics (SIMPLIFIED)
            if section_name == 'Hero & Media':
                report_lines.append(f"  Amber: {amber.get('image_count', 0)} images, "
                                  f"{amber.get('video_count', 0)} videos, "
                                  f"{amber.get('virtual_tour_count', 0)} virtual tours")
                report_lines.append(f"  UHomes: {uhomes.get('image_count', 0)} images, "
                                  f"{uhomes.get('video_count', 0)} videos, "
                                  f"{uhomes.get('virtual_tour_count', 0)} virtual tours, "
                                  f"{uhomes.get('live_count', 0)} lives, "
                                  f"{uhomes.get('by_tenant_count', 0)} by tenants")
            
            elif section_name == 'Room Types':
                report_lines.append(f"  Amber: {amber.get('room_type_count', 0)} room types, "
                                  f"{amber.get('total_tenancies', 0)} tenancies")
                report_lines.append(f"  UHomes: {uhomes.get('room_type_count', 0)} room types, "
                                  f"{uhomes.get('total_tenancies', 0)} tenancies")
                
                # Show categories
                amber_cats = amber.get('category_counts', {})
                uhomes_cats = uhomes.get('category_counts', {})
                if amber_cats or uhomes_cats:
                    report_lines.append(f"  Categories - Amber: {amber_cats}, UHomes: {uhomes_cats}")
            
            elif section_name == 'Amenities':
                report_lines.append(f"  Amber: {amber.get('amenity_count', 0)} amenities")
                report_lines.append(f"  UHomes: {uhomes.get('amenity_count', 0)} amenities")
            
            elif section_name == 'Payment & Cancellation':
                ai_analysis = section_data.get('ai_analysis', {})
                report_lines.append(f"  AI Analysis Summary: {ai_analysis.get('summary', 'N/A')}")
                if ai_analysis.get('improvement_needed'):
                    report_lines.append(f"  Improvements Needed: {len(ai_analysis['improvement_needed'])} items")
                    for item in ai_analysis['improvement_needed'][:5]:
                        report_lines.append(f"    • {item}")
                if ai_analysis.get('uhomes_only'):
                    report_lines.append(f"  UHomes Only Features: {len(ai_analysis['uhomes_only'])} items")
            
            elif section_name == 'FAQs':
                report_lines.append(f"  Amber: {amber.get('faq_count', 0)} FAQs")
                report_lines.append(f"  UHomes: {uhomes.get('faq_count', 0)} FAQs")
                missing_faqs = uhomes.get('missing_faqs_in_amber', [])
                if missing_faqs:
                    report_lines.append(f"  Missing FAQs in Amber: {len(missing_faqs)} FAQs")
                    for faq in missing_faqs[:3]:
                        question = faq.get('question', 'N/A')
                        report_lines.append(f"    • Q: {question[:60]}...")
            
            else:
                # Generic display
                amber_has = amber.get('has_content', False)
                uhomes_has = uhomes.get('has_content', False)
                report_lines.append(f"  Amber: {'Has content' if amber_has else 'No content'}")
                report_lines.append(f"  UHomes: {'Has content' if uhomes_has else 'No content'}")
            
            # Show differences
            if differences:
                report_lines.append(f"  Differences:")
                for diff in differences[:3]:  # Top 3 per section
                    report_lines.append(f"    • {diff}")
        
        report_lines.append("")
        report_lines.append("="*80)
        
        return "\n".join(report_lines)
    
    def compare_all_properties(self, write_to_sheets: bool = True) -> List[Dict[str, Any]]:
        """
        Compare all properties and optionally write to Sheets
        
        Args:
            write_to_sheets: If True, write results to V0_Comparison_Results sheet
            
        Returns:
            List of comparison dictionaries
        """
        logger.info("\n" + "="*80)
        logger.info("COMPARING ALL PROPERTIES")
        logger.info("="*80)
        
        try:
            # Get all properties that have completed the full pipeline
            input_df = self.sheets.read_sheet('Input_Properties')
            status_series = input_df['Status'].fillna('').astype(str).str.upper().str.strip()
            ready_mask = status_series.isin(['DONE'])
            scraped_df = input_df[ready_mask]
            
            if len(scraped_df) == 0:
                logger.info("No completed properties found for comparison (Status != DONE)")
                return []
            
            logger.info(f"Found {len(scraped_df)} properties to compare")
            
            comparisons = []
            property_links = {}  # Store links for each property
            
            for idx, row in scraped_df.iterrows():
                property_id = row['Property_ID']
                property_links[property_id] = row.get('Amber_URL', '')  # Use Amber URL as link
                logger.info(f"\nComparing {property_id}...")
                
                comparison = self.compare_property(property_id)
                if 'error' not in comparison:
                    comparisons.append(comparison)
            
            logger.info(f"\n✅ Compared {len(comparisons)} properties")
            
            # Write to Sheets if requested
            if write_to_sheets and comparisons:
                self.write_comparison_to_sheets(comparisons, property_links)
            
            return comparisons
            
        except Exception as e:
            logger.error(f"Error comparing all properties: {e}")
            import traceback
            traceback.print_exc()
            return []
    
    def write_comparison_to_sheets(self, comparisons: List[Dict[str, Any]], property_links: Dict[str, str]):
        """
        Write comparison results to Google Sheets
        
        Args:
            comparisons: List of comparison dictionaries
            property_links: Dictionary mapping property_id to link
        """
        logger.info("\n" + "="*80)
        logger.info("WRITING COMPARISON RESULTS TO SHEETS")
        logger.info("="*80)
        
        sheet_name = 'V0_Comparison_Results'
        
        try:
            # Get hierarchical headers
            row1_sections, row2_subsections, row3_platforms, merge_ranges, row2_merge_ranges = self._get_hierarchical_headers()
            
            # Check if sheet exists
            try:
                worksheet = self.sheets.workbook.worksheet(sheet_name)
                sheet_exists = True
                logger.info(f"Sheet '{sheet_name}' exists, appending new results")
            except Exception:
                sheet_exists = False
                logger.info(f"Sheet '{sheet_name}' does not exist, creating fresh sheet")
                worksheet = self.sheets.create_sheet(sheet_name, rows=1000, cols=len(row3_platforms))
            
            # If sheet is new (or was just created by us), set up headers and merges once
            if not sheet_exists:
                import time
                time.sleep(2)  # Wait for sheet creation
                
                # Ensure all rows have same length and are properly formatted
                max_len = max(len(row1_sections), len(row2_subsections), len(row3_platforms))
                
                # Pad rows to same length with empty strings
                row1_padded = list(row1_sections) + [''] * (max_len - len(row1_sections))
                row2_padded = list(row2_subsections) + [''] * (max_len - len(row2_subsections))
                row3_padded = list(row3_platforms) + [''] * (max_len - len(row3_platforms))
                
                # Ensure all values are strings (not None)
                row1_clean = [str(v) if v is not None else '' for v in row1_padded]
                row2_clean = [str(v) if v is not None else '' for v in row2_padded]
                row3_clean = [str(v) if v is not None else '' for v in row3_padded]
                
                # Write 3-row headers all at once for proper alignment
                from gspread import utils
                range_end = utils.rowcol_to_a1(3, max_len)
                headers = [row1_clean, row2_clean, row3_clean]
                
                # Verify FAQs header is present before writing
                faq_indices = [i for i, x in enumerate(row1_clean) if x == 'FAQs']
                if faq_indices:
                    logger.info(f"   FAQs header will be written at column indices: {faq_indices}")
                else:
                    logger.warning("   ⚠️ FAQs header NOT FOUND in row1_clean!")
                
                worksheet.update(values=headers, range_name=f'A1:{range_end}')
                time.sleep(2)  # Wait for write to complete
                
                # Merge cells for section headers (row 1)
                time.sleep(1)  # Wait for writes to complete before merging
                
                try:
                    merged_count = 0
                    failed_merges = []
                    
                    for merge_info in merge_ranges:
                        start_col = merge_info['start_col']
                        end_col = merge_info['end_col']
                        row = merge_info['row']
                        section_name = merge_info.get('section', 'Unknown')
                        
                        # Skip single column sections
                        if merge_info.get('single_column'):
                            logger.debug(f"   - {section_name} is single column, skipping merge")
                            continue
                        
                        try:
                            if merge_info.get('span_rows'):
                                # Merge across 3 rows (for Total Improvement Areas)
                                start_cell = utils.rowcol_to_a1(row, start_col)
                                end_cell = utils.rowcol_to_a1(row + 2, end_col)
                                worksheet.merge_cells(f'{start_cell}:{end_cell}')
                                merged_count += 1
                                logger.debug(f"   ✓ Merged {section_name} (3 rows): {start_cell}:{end_cell}")
                            else:
                                # Merge across columns in row 1 only
                                start_cell = utils.rowcol_to_a1(row, start_col)
                                end_cell = utils.rowcol_to_a1(row, end_col)
                                # Only merge if more than one column
                                if end_col > start_col:
                                    worksheet.merge_cells(f'{start_cell}:{end_cell}')
                                    merged_count += 1
                                    logger.debug(f"   ✓ Merged {section_name}: {start_cell}:{end_cell}")
                                else:
                                    # Single column section - no merge needed
                                    logger.debug(f"   - {section_name} is single column ({start_cell}), no merge needed")
                        except Exception as merge_err:
                            failed_merges.append(f"{section_name} ({start_cell}:{end_cell})")
                            logger.debug(f"   ✗ Could not merge {section_name} ({start_cell}:{end_cell}): {merge_err}")
                            # Continue with other merges
                    
                    if failed_merges:
                        logger.warning(f"   Some merges failed: {', '.join(failed_merges)}")
                    logger.info(f"   Successfully merged {merged_count}/{len(merge_ranges)} section headers (row 1)")
                    
                    # Merge cells for sub-section headers (row 2)
                    merged_row2_count = 0
                    for merge_info in row2_merge_ranges:
                        start_col = merge_info['start_col']
                        end_col = merge_info['end_col']
                        row = merge_info['row']
                        subsection_name = merge_info.get('subsection', 'Unknown')
                        
                        try:
                            # Merge across columns in row 2
                            start_cell = utils.rowcol_to_a1(row, start_col)
                            end_cell = utils.rowcol_to_a1(row, end_col)
                            worksheet.merge_cells(f'{start_cell}:{end_cell}')
                            merged_row2_count += 1
                            logger.debug(f"   ✓ Merged row 2 subsection '{subsection_name}': {start_cell}:{end_cell}")
                        except Exception as merge_err:
                            logger.debug(f"   ✗ Could not merge row 2 subsection '{subsection_name}': {merge_err}")
                    
                    logger.info(f"   Merged {merged_row2_count}/{len(row2_merge_ranges)} sub-section headers (row 2)")
                except Exception as e:
                    logger.warning(f"Error during merge process: {e}")
                
                logger.info(f"✅ Set up hierarchical headers (3 rows) in sheet '{sheet_name}'")
                logger.info(f"   Merged {len(merge_ranges)} section headers")
                time.sleep(1)
            
            # Generate rows
            rows = []
            for comparison in comparisons:
                property_id = comparison.get('property_id', '')
                link = property_links.get(property_id, '')
                row = self._generate_sheets_row(comparison, link)
                rows.append(row)
            
            # Write data rows starting from first empty row after headers
            worksheet = self.sheets.workbook.worksheet(sheet_name)
            existing_values = worksheet.get_all_values()
            start_row = max(len(existing_values) + 1, 4)  # Ensure at least row 4 (after headers)
            
            if rows:
                from gspread import utils
                end_row = start_row + len(rows) - 1
                end_col = len(row3_platforms)
                range_start = utils.rowcol_to_a1(start_row, 1)
                range_end = utils.rowcol_to_a1(end_row, end_col)
                worksheet.update(values=rows, range_name=f'{range_start}:{range_end}')
            
            logger.info(f"✅ Written {len(rows)} properties to '{sheet_name}' sheet (appended from row {start_row})")
            logger.info(f"   Columns: {len(row3_platforms)}")
            
            # Note: Conditional formatting should be set up manually in Google Sheets
            # Red: Where Amber < UHomes (improvement needed)
            # Green: Where Amber > UHomes (doing well)
            logger.info("\n📝 Note: Set up conditional formatting in Google Sheets:")
            logger.info("   - Red: Where UHomes value > Amber value (improvement needed)")
            logger.info("   - Green: Where Amber value > UHomes value (doing well)")
            logger.info("   - Freeze first 3 columns (Property_ID, Property_Name, Link)")
            
        except Exception as e:
            logger.error(f"Error writing to Sheets: {e}")
            import traceback
            traceback.print_exc()


def process_pending_properties() -> Dict[str, Any]:
    """
    Process all PENDING properties from Input_Properties sheet.
    
    This function is called by the FastAPI endpoint for on-demand runs.
    
    FULL PIPELINE:
    1. Read Input_Properties sheet
    2. Find rows with status = 'PENDING'
    3. Mark them as 'RUNNING'
    4. SCRAPE: Scrape Amber + UHomes URLs → Raw_Scraped_Data
    5. EXTRACT: Extract content → Content_Extraction
    6. COMPARE: Run V0 comparison → V0_Comparison_Results
    7. Update status to 'DONE' or 'FAILED'
    
    Returns:
        Dict with 'processed' count and 'message'
    """
    import time
    import random
    import os
    import threading
    from src.sheets_manager import SheetsManager
    
    logger.info("="*60)
    logger.info("FULL PIPELINE: SCRAPE → EXTRACT → COMPARE")
    logger.info("="*60)
    
    try:
        sheets = SheetsManager()
        
        # Read Input_Properties
        input_df = sheets.read_sheet('Input_Properties')
        
        # Get worksheet and headers for updates
        worksheet = sheets.workbook.worksheet('Input_Properties')
        headers = worksheet.row_values(1)

        # Guard: ensure required columns exist
        required_cols = {"Property_ID", "Status"}
        missing_cols = required_cols - set(headers)
        if missing_cols:
            msg = f"Input_Properties sheet is missing columns: {', '.join(sorted(missing_cols))}"
            logger.error(msg)
            return {"processed": 0, "failed": 0, "message": msg}

        property_id_col_idx = headers.index("Property_ID") + 1  # 1-indexed
        status_col_idx = headers.index("Status") + 1  # 1-indexed
        last_run_col_idx = None
        error_col_idx = None
        
        # Check if last_run_at and error_message columns exist
        if "last_run_at" in headers:
            last_run_col_idx = headers.index("last_run_at") + 1
        if "error_message" in headers:
            error_col_idx = headers.index("error_message") + 1

        # Auto-generate Property_ID for rows where it's missing/blank
        pid_series = input_df["Property_ID"].fillna("").astype(str)
        existing_ids = []
        for v in pid_series:
            s = v.strip().upper()
            if s.startswith("P") and s[1:].isdigit():
                existing_ids.append(int(s[1:]))
        current_max = max(existing_ids) if existing_ids else 0

        for idx, val in pid_series.items():
            if not str(val).strip():
                current_max += 1
                new_id = f"P{current_max:03d}"
                pid_series.loc[idx] = new_id
                input_df.at[idx, "Property_ID"] = new_id
                sheet_row = idx + 2  # +2 for header + 1-index
                worksheet.update_cell(sheet_row, property_id_col_idx, new_id)
                logger.info(f"Assigned Property_ID {new_id} to row {sheet_row}")

        # Treat blank Status as PENDING by default and update sheet
        status_series = input_df["Status"].fillna("").astype(str)
        status_upper = status_series.str.upper().str.strip()
        for idx in status_series.index:
            if status_upper.loc[idx] == "":
                # Default blank status to PENDING
                status_series.loc[idx] = "PENDING"
                input_df.at[idx, "Status"] = "PENDING"
                sheet_row = idx + 2
                worksheet.update_cell(sheet_row, status_col_idx, "PENDING")
                logger.info(f"Set Status=PENDING for row {sheet_row} (auto-default)")

        # Determine pending rows (PENDING or blank originally)
        pending_mask = status_upper.isin(["PENDING", ""])  # before we overwrote blanks
        pending_df = input_df[pending_mask]

        if len(pending_df) == 0:
            logger.info("No PENDING properties found")
            return {"processed": 0, "failed": 0, "message": "No pending properties to process"}

        # Optional safety cap to avoid very long runs (e.g. Apps Script timeout)
        max_properties = int(os.getenv("MAX_PROPERTIES_PER_RUN", "5"))
        total_pending = len(pending_df)
        if total_pending > max_properties:
            logger.info(
                f"Limiting run to first {max_properties} of {total_pending} pending properties "
                f"(set MAX_PROPERTIES_PER_RUN to adjust)"
            )
            pending_df = pending_df.head(max_properties)

        logger.info(f"Processing {len(pending_df)} PENDING properties")
        
        # Mark all pending as SCRAPING (unified lifecycle)
        for idx, row in pending_df.iterrows():
            sheet_row = idx + 2
            worksheet.update_cell(sheet_row, status_col_idx, 'SCRAPING')
        
        logger.info("Marked all pending properties as SCRAPING")
        
        # Import scraper and extractor
        from run_scraper_api_only import scrape_url_api_only
        from run_extraction_step1 import ContentExtractor
        
        # Process each property through full pipeline
        processed_count = 0
        failed_count = 0
        comparisons = []
        property_links = {}
        
        for idx, row in pending_df.iterrows():
            property_id = row["Property_ID"]
            amber_url = row.get("Amber_URL", "")
            uhomes_url = row.get("Uhomes_URL", "") or row.get("UHomes_URL", "")
            sheet_row = idx + 2
            
            try:
                logger.info(f"\n{'=' * 60}")
                logger.info(f"PROCESSING: {property_id}")
                logger.info(f"{'=' * 60}")
                
                # Store link
                property_links[property_id] = amber_url
                
                # ========== STEP 1: SCRAPE (Amber + UHomes in parallel) ==========
                logger.info(f"\n📥 STEP 1: SCRAPING {property_id}")
                # Update status to SCRAPING for this property
                worksheet.update_cell(sheet_row, status_col_idx, 'SCRAPING')
                
                scrape_results: Dict[str, Any] = {}
                
                def _scrape_platform(platform: str, url: str):
                    if not url:
                        return
                    logger.info(f"  Scraping {platform.capitalize()}: {url}")
                    success, data = scrape_url_api_only(url, property_id, platform, sheets)
                    scrape_results[platform] = (success, data)
                
                threads = []
                if amber_url:
                    t_amber = threading.Thread(target=_scrape_platform, args=("amber", amber_url))
                    threads.append(t_amber)
                    t_amber.start()
                if uhomes_url:
                    t_uhomes = threading.Thread(target=_scrape_platform, args=("uhomes", uhomes_url))
                    threads.append(t_uhomes)
                    t_uhomes.start()
                
                # Wait for both scrapes to finish
                for t in threads:
                    t.join()

                scrape_success = 0

                # Persist scrape results to Raw_Scraped_Data sheet (sequential writes)
                amber_result = scrape_results.get("amber")
                if amber_result:
                    success_amber, amber_data = amber_result
                    if success_amber and amber_data:
                        try:
                            sheets.append_row("Raw_Scraped_Data", amber_data)
                            scrape_success += 1
                            logger.info("  ✅ Amber scraped and saved")
                        except Exception as e:
                            logger.error(f"  ❌ Error saving Amber data: {e}")
                    else:
                        logger.error("  ❌ Amber scraping failed")

                uhomes_result = scrape_results.get("uhomes")
                if uhomes_result:
                    success_uhomes, uhomes_data = uhomes_result
                    if success_uhomes and uhomes_data:
                        try:
                            sheets.append_row("Raw_Scraped_Data", uhomes_data)
                            scrape_success += 1
                            logger.info("  ✅ UHomes scraped and saved")
                        except Exception as e:
                            logger.error(f"  ❌ Error saving UHomes data: {e}")
                    else:
                        logger.error("  ❌ UHomes scraping failed")

                if scrape_success < 2:
                    # Keep unified status but capture the reason in error_message later
                    raise Exception(f"Scraping incomplete: only {scrape_success}/2 platforms succeeded")
                
                # Small pause before extraction to be gentle on Sheets/API
                time.sleep(1)
                
                # ========== STEP 2: EXTRACT ==========
                logger.info(f"\n📊 STEP 2: EXTRACTING {property_id}")
                worksheet.update_cell(sheet_row, status_col_idx, 'EXTRACTING')
                
                extractor = ContentExtractor()
                extract_success = extractor.extract_property_content(property_id)
                
                if not extract_success:
                    raise Exception("Content extraction failed")
                
                logger.info(f"  ✅ Content extracted")
                
                # Small pause before comparison
                time.sleep(1)
                
                # ========== STEP 3: COMPARE ==========
                logger.info(f"\n🔄 STEP 3: COMPARING {property_id}")
                worksheet.update_cell(sheet_row, status_col_idx, 'COMPARING')
                
                comparator = V0PropertyComparison()
                comparison = comparator.compare_property(property_id)
                
                if 'error' in comparison:
                    raise Exception(comparison['error'])
                
                comparisons.append(comparison)
                processed_count += 1
                
                logger.info(f"  ✅ Comparison complete")
                
                # Update status to DONE (full pipeline complete)
                worksheet.update_cell(sheet_row, status_col_idx, 'DONE')
                if last_run_col_idx:
                    worksheet.update_cell(sheet_row, last_run_col_idx, datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
                if error_col_idx:
                    worksheet.update_cell(sheet_row, error_col_idx, '')  # Clear any previous error
                
                logger.info(f"\n✅ {property_id} COMPLETED SUCCESSFULLY")
                
                # Wait between properties (reduced but still polite)
                if idx < len(pending_df) - 1:
                    time.sleep(random.uniform(1, 2))
                
            except Exception as e:
                failed_count += 1
                error_msg = str(e)[:200]  # Truncate long errors
                
                # Update status to FAILED
                worksheet.update_cell(sheet_row, status_col_idx, 'FAILED')
                if last_run_col_idx:
                    worksheet.update_cell(sheet_row, last_run_col_idx, datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
                if error_col_idx:
                    worksheet.update_cell(sheet_row, error_col_idx, error_msg)
                
                logger.error(f"\n❌ {property_id} FAILED: {error_msg}")
                import traceback
                traceback.print_exc()
        
        # Write all successful comparisons to results sheet
        if comparisons:
            comparator = V0PropertyComparison()
            comparator.write_comparison_to_sheets(comparisons, property_links)
        
        message = f"Processed {processed_count} properties"
        if failed_count > 0:
            message += f", {failed_count} failed"
        
        logger.info("\n" + "="*60)
        logger.info(f"PIPELINE COMPLETE: {message}")
        logger.info("="*60)
        
        return {
            "processed": processed_count,
            "failed": failed_count,
            "message": message
        }
        
    except Exception as e:
        logger.error(f"Error in process_pending_properties: {e}")
        import traceback
        traceback.print_exc()
        return {
            "processed": 0,
            "failed": 0,
            "message": f"Error: {str(e)}"
        }


def main():
    """Main function for CLI usage"""
    import sys
    
    print("\n" + "="*80)
    print("V0 PROPERTY COMPARISON TOOL")
    print("="*80)
    print("\nSimple property-level comparison between Amber and UHomes")
    print("="*80 + "\n")
    
    comparator = V0PropertyComparison()
    
    if len(sys.argv) > 1:
        # Compare specific property
        property_id = sys.argv[1]
        report = comparator.generate_report(property_id)
        print(report)
    else:
        # Compare all properties and write to Sheets
        print("\nComparing all properties and writing to Sheets...")
        comparisons = comparator.compare_all_properties(write_to_sheets=True)
        
        print("\n" + "="*80)
        print("COMPARISON SUMMARY")
        print("="*80)
        
        if comparisons:
            print(f"\n✅ Compared {len(comparisons)} properties")
            print(f"📊 Results written to 'V0_Comparison_Results' sheet")
            
            # Show summary
            total_improvement_areas = sum(
                sum(section.get('uhomes_better_count', 0) for section in comp.get('sections', {}).values())
                for comp in comparisons
            )
            properties_with_issues = sum(
                1 for comp in comparisons
                if sum(section.get('uhomes_better_count', 0) for section in comp.get('sections', {}).values()) > 0
            )
            
            print(f"\n📈 Summary:")
            print(f"   Properties with improvement areas: {properties_with_issues}/{len(comparisons)}")
            print(f"   Total improvement areas found: {total_improvement_areas}")
            
            # Show top 5 properties needing most improvement
            properties_with_counts = [
                (comp['property_id'], comp['property_name'], 
                 sum(section.get('uhomes_better_count', 0) for section in comp.get('sections', {}).values()))
                for comp in comparisons
            ]
            properties_with_counts.sort(key=lambda x: x[2], reverse=True)
            
            if properties_with_counts:
                print(f"\n🔴 Top 5 Properties Needing Most Improvement:")
                for prop_id, prop_name, count in properties_with_counts[:5]:
                    if count > 0:
                        print(f"   {prop_id}: {prop_name} - {count} improvement areas")
        else:
            print("\n⚠️ No properties compared")
        
        print("\n" + "="*80)
        print("✅ Comparison complete!")
        print("="*80 + "\n")


if __name__ == "__main__":
    main()

