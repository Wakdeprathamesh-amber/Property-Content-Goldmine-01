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

# Default to DEV spreadsheet for development/testing
import os
if not os.getenv('SPREADSHEET_NAME'):
    os.environ['SPREADSHEET_NAME'] = 'Property_Comparison_Data_DEV'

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
        
        # Price matching (within tolerance) - FIXED: Add zero check
        if uhomes_price > 0 and amber_price > 0:
            max_price = max(uhomes_price, amber_price)
            if max_price > 0:  # Additional safety check
                price_diff = abs(uhomes_price - amber_price) / max_price
                if price_diff > price_tolerance:
                    continue
            else:
                # Both prices are 0, consider it a match for price
                pass
        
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
            max_price = max(uhomes_price, amber_price)
            if max_price > 0:  # Safety check to prevent division by zero
                price_diff = abs(uhomes_price - amber_price) / max_price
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
    
    def compare_property(self, property_id: str, competitor: str = 'uhomes') -> Dict[str, Any]:
        """
        Compare a single property between Amber and a competitor
        
        Args:
            property_id: Property ID (e.g., 'P001')
            competitor: Competitor platform (e.g., 'uhomes', 'universityliving')
            
        Returns:
            Comparison dictionary
        """
        logger.info(f"\n{'='*80}")
        logger.info(f"Comparing Property: {property_id} (Amber vs {competitor})")
        logger.info(f"{'='*80}")
        
        try:
            # Read extracted content
            content_df = self.sheets.read_sheet('Content_Extraction')
            
            # Handle empty sheet
            if len(content_df) == 0:
                logger.error(f"Content_Extraction sheet is empty")
                return {'error': 'Content_Extraction sheet is empty'}
            
            # Check required columns
            required_cols = ['Property_ID', 'Platform', 'Property_Name']
            missing_cols = [col for col in required_cols if col not in content_df.columns]
            if missing_cols:
                logger.error(f"Content_Extraction sheet missing columns: {missing_cols}")
                return {'error': f'Missing columns: {missing_cols}'}
            
            property_content = content_df[content_df['Property_ID'] == property_id]
            
            if len(property_content) == 0:
                logger.error(f"No content found for {property_id}")
                return {'error': 'No content found'}
            
            # Get property name
            property_name = property_content.iloc[0]['Property_Name']
            
            # Normalize platform names to lowercase for consistent comparison
            property_content_normalized = property_content.copy()
            property_content_normalized['Platform'] = property_content_normalized['Platform'].astype(str).str.lower()
            competitor_lower = str(competitor).lower()
            
            # Separate by platform (case-insensitive)
            amber_content = property_content_normalized[property_content_normalized['Platform'] == 'amber']
            competitor_content = property_content_normalized[property_content_normalized['Platform'] == competitor_lower]
            
            if len(amber_content) == 0:
                logger.error(f"Missing Amber data for {property_id} in Content_Extraction sheet")
                return {'error': 'Missing Amber data'}
            
            if len(competitor_content) == 0:
                logger.error(f"Missing {competitor} data for {property_id} in Content_Extraction sheet")
                return {'error': f'Missing {competitor} data'}
            
            # Log available sections for debugging
            amber_sections = amber_content['Section_Name'].unique().tolist()
            comp_sections = competitor_content['Section_Name'].unique().tolist()
            logger.debug(f"Amber sections found: {amber_sections}")
            logger.debug(f"{competitor} sections found: {comp_sections}")
            
            # Build comparison
            comparison = {
                'property_id': property_id,
                'property_name': property_name,
                'competitor': competitor,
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
                    comp_payment = competitor_content[competitor_content['Section_Name'] == 'Payment']
                    amber_cancellation = amber_content[amber_content['Section_Name'] == 'Cancellation']
                    comp_cancellation = competitor_content[competitor_content['Section_Name'] == 'Cancellation']
                    
                    # Pass property_id explicitly so policy utilities can read the correct rows
                    section_comparison = self._compare_payment_cancellation_combined(
                        property_id,
                        amber_payment,
                        comp_payment,
                        amber_cancellation,
                        comp_cancellation,
                        competitor,
                    )
                else:
                    amber_section = amber_content[amber_content['Section_Name'] == section_name]
                    comp_section = competitor_content[competitor_content['Section_Name'] == section_name]
                    
                    section_comparison = self._compare_section(
                        section_name, amber_section, comp_section, competitor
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
                        competitor_section: pd.DataFrame,
                        competitor: str = 'uhomes') -> Dict[str, Any]:
        """Compare a single section between Amber and a competitor"""
        
        # Get data
        amber_data = {}
        competitor_data = {}
        
        if len(amber_section) > 0:
            amber_row = amber_section.iloc[0]
            amber_json = amber_row.get('Content_JSON', '{}')
            try:
                amber_data = json.loads(amber_json) if amber_json else {}
            except json.JSONDecodeError as e:
                logger.warning(f"Failed to parse Amber {section_name} Content_JSON: {e}")
                amber_data = {}
            except Exception as e:
                logger.warning(f"Error parsing Amber {section_name} Content_JSON: {e}")
                amber_data = {}
        
        if len(competitor_section) > 0:
            competitor_row = competitor_section.iloc[0]
            competitor_json = competitor_row.get('Content_JSON', '{}')
            try:
                competitor_data = json.loads(competitor_json) if competitor_json else {}
            except json.JSONDecodeError as e:
                logger.warning(f"Failed to parse {competitor} {section_name} Content_JSON: {e}")
                competitor_data = {}
            except Exception as e:
                logger.warning(f"Error parsing {competitor} {section_name} Content_JSON: {e}")
                competitor_data = {}
        
        # Competitor display name for messages
        comp_name = competitor.replace('universityliving', 'University Living').replace('uhomes', 'UHomes').title()
        
        # Extract key metrics based on section
        comparison = {
            'section': section_name,
            'amber': {},
            'competitor': {},
            'competitor_name': comp_name,
            'differences': [],
            'improvement_needed': [],  # Where competitor does better (Amber needs to improve)
            'competitor_better_count': 0  # Count of metrics where competitor is better
        }
        
        if section_name == 'Hero & Media':
            comparison['amber'] = {
                'has_content': amber_data.get('has_content', False),
                'image_count': amber_data.get('image_count', 0),
                'video_count': amber_data.get('video_count', 0),
                'virtual_tour_count': amber_data.get('virtual_tour_count', 0),
                'live_count': amber_data.get('live_count', 0),
                'by_tenant_count': amber_data.get('by_tenant_count', 0),
                'has_map': amber_data.get('has_map', False)
            }
            comparison['competitor'] = {
                'has_content': competitor_data.get('has_content', False),
                'image_count': competitor_data.get('image_count', 0),
                'video_count': competitor_data.get('video_count', 0),
                'virtual_tour_count': competitor_data.get('virtual_tour_count', 0),
                'live_count': competitor_data.get('live_count', 0),
                'by_tenant_count': competitor_data.get('by_tenant_count', 0),
                'has_map': competitor_data.get('has_map', False)
            }
            
            # Find differences and track improvement needed
            if comparison['amber']['image_count'] != comparison['competitor']['image_count']:
                comparison['differences'].append(
                    f"Images: Amber has {comparison['amber']['image_count']}, "
                    f"{comp_name} has {comparison['competitor']['image_count']}"
                )
                if comparison['competitor']['image_count'] > comparison['amber']['image_count']:
                    comparison['improvement_needed'].append('Images')
                    comparison['competitor_better_count'] += 1
            
            if comparison['amber']['video_count'] != comparison['competitor']['video_count']:
                comparison['differences'].append(
                    f"Videos: Amber has {comparison['amber']['video_count']}, "
                    f"{comp_name} has {comparison['competitor']['video_count']}"
                )
                if comparison['competitor']['video_count'] > comparison['amber']['video_count']:
                    comparison['improvement_needed'].append('Videos')
                    comparison['competitor_better_count'] += 1
            
            if comparison['amber']['virtual_tour_count'] != comparison['competitor']['virtual_tour_count']:
                comparison['differences'].append(
                    f"Virtual Tours: Amber has {comparison['amber']['virtual_tour_count']}, "
                    f"{comp_name} has {comparison['competitor']['virtual_tour_count']}"
                )
                if comparison['competitor']['virtual_tour_count'] > comparison['amber']['virtual_tour_count']:
                    comparison['improvement_needed'].append('Virtual Tours')
                    comparison['competitor_better_count'] += 1
        
        elif section_name == 'Room Types':
            # Extract room types lists
            amber_room_types = amber_data.get('room_types', [])
            comp_room_types = competitor_data.get('room_types', [])
            
            # Normalize room type names for matching
            amber_room_type_names = {normalize_room_type_name(rt.get('name', '')): rt for rt in amber_room_types if rt.get('name')}
            comp_room_type_names = {normalize_room_type_name(rt.get('name', '')): rt for rt in comp_room_types if rt.get('name')}
            
            # Find room types only in competitor
            only_comp_room_types = []
            for norm_name, rt in comp_room_type_names.items():
                if norm_name not in amber_room_type_names:
                    only_comp_room_types.append(rt.get('name', ''))
            
            # Find tenancies only in competitor (for room types that exist in both)
            only_comp_tenancies = []
            for norm_name, comp_rt in comp_room_type_names.items():
                if norm_name in amber_room_type_names:
                    amber_rt = amber_room_type_names[norm_name]
                    amber_tenancies = amber_rt.get('tenancies', [])
                    comp_tenancies = comp_rt.get('tenancies', [])
                    
                    for comp_tenancy in comp_tenancies:
                        matched = match_tenancy(comp_tenancy, amber_tenancies)
                        if not matched:
                            tenancy_info = {
                                'room_type': comp_rt.get('name', ''),
                                'price': comp_tenancy.get('rent_amount'),
                                'currency': comp_tenancy.get('rent_currency', 'GBP'),
                                'start_date': comp_tenancy.get('start_date') or comp_tenancy.get('available_from'),
                                'end_date': comp_tenancy.get('end_date'),
                                'duration': comp_tenancy.get('lease_time'),
                                'available': comp_tenancy.get('is_available', False) or comp_tenancy.get('booking_status', 0) == 1
                            }
                            only_comp_tenancies.append(tenancy_info)
            
            comparison['amber'] = {
                'has_content': amber_data.get('has_content', False),
                'room_type_count': amber_data.get('room_type_count', 0),
                'total_tenancies': amber_data.get('total_tenancies', 0),
                'total_available_tenancies': amber_data.get('total_available_tenancies', 0),
                'category_counts': amber_data.get('category_counts', {}),
                'category_tenancy_counts': amber_data.get('category_tenancy_counts', {}),
                'category_available_tenancy_counts': amber_data.get('category_available_tenancy_counts', {}),
                'total_room_images': amber_data.get('total_room_images', 0),
                'total_room_videos': amber_data.get('total_room_videos', 0),
                'room_types': amber_room_types
            }
            comparison['competitor'] = {
                'has_content': competitor_data.get('has_content', False),
                'room_type_count': competitor_data.get('room_type_count', 0),
                'total_tenancies': competitor_data.get('total_tenancies', 0),
                'total_available_tenancies': competitor_data.get('total_available_tenancies', 0),
                'category_counts': competitor_data.get('category_counts', {}),
                'category_tenancy_counts': competitor_data.get('category_tenancy_counts', {}),
                'category_available_tenancy_counts': competitor_data.get('category_available_tenancy_counts', {}),
                'total_room_images': competitor_data.get('total_room_images', 0),
                'total_room_videos': competitor_data.get('total_room_videos', 0),
                'room_types': comp_room_types,
                'only_competitor_room_types': only_comp_room_types,
                'only_competitor_tenancies': only_comp_tenancies
            }
            
            # Find differences
            if comparison['amber']['room_type_count'] != comparison['competitor']['room_type_count']:
                comparison['differences'].append(
                    f"Room Types: Amber has {comparison['amber']['room_type_count']}, "
                    f"{comp_name} has {comparison['competitor']['room_type_count']}"
                )
                if comparison['competitor']['room_type_count'] > comparison['amber']['room_type_count']:
                    comparison['improvement_needed'].append('Room Type Count')
                    comparison['competitor_better_count'] += 1
            
            # Compare total tenancies
            if comparison['amber']['total_tenancies'] != comparison['competitor']['total_tenancies']:
                comparison['differences'].append(
                    f"Total Tenancies: Amber has {comparison['amber']['total_tenancies']}, "
                    f"{comp_name} has {comparison['competitor']['total_tenancies']}"
                )
                if comparison['competitor']['total_tenancies'] > comparison['amber']['total_tenancies']:
                    comparison['improvement_needed'].append('Total Tenancies')
                    comparison['competitor_better_count'] += 1
            
            # Compare available tenancies
            # Some scrapers may leave these as None; coalesce to 0 before comparisons
            amber_available = comparison['amber'].get('total_available_tenancies') or 0
            comp_available = comparison['competitor'].get('total_available_tenancies') or 0
            if amber_available != comp_available:
                comparison['differences'].append(
                    f"Available Tenancies: Amber has {amber_available}, {comp_name} has {comp_available}"
                )
                if comp_available > amber_available:
                    comparison['improvement_needed'].append('Available Tenancies')
                    comparison['competitor_better_count'] += 1
            
            # Compare categories
            amber_cats = comparison['amber']['category_counts']
            comp_cats = comparison['competitor']['category_counts']
            for cat in ['Studio', 'Ensuite', 'Non Ensuite']:
                amber_count = amber_cats.get(cat, 0)
                comp_count = comp_cats.get(cat, 0)
                if amber_count != comp_count:
                    comparison['differences'].append(
                        f"{cat} Room Types: Amber has {amber_count}, {comp_name} has {comp_count}"
                    )
                    if comp_count > amber_count:
                        comparison['improvement_needed'].append(f'{cat} Room Type Count')
                        comparison['competitor_better_count'] += 1
            
            # Compare tenancy counts per category
            amber_tenancy_cats = comparison['amber']['category_tenancy_counts']
            comp_tenancy_cats = comparison['competitor']['category_tenancy_counts']
            for cat in ['Studio', 'Ensuite', 'Non Ensuite']:
                amber_tenancy = amber_tenancy_cats.get(cat, 0)
                comp_tenancy = comp_tenancy_cats.get(cat, 0)
                if amber_tenancy != comp_tenancy:
                    comparison['differences'].append(
                        f"{cat} Total Tenancies: Amber has {amber_tenancy}, {comp_name} has {comp_tenancy}"
                    )
                    if comp_tenancy > amber_tenancy:
                        comparison['improvement_needed'].append(f'{cat} Total Tenancy Count')
                        comparison['competitor_better_count'] += 1
            
            # Compare available tenancy counts per category
            amber_available_cats = comparison['amber']['category_available_tenancy_counts']
            comp_available_cats = comparison['competitor']['category_available_tenancy_counts']
            for cat in ['Studio', 'Ensuite', 'Non Ensuite']:
                amber_available = amber_available_cats.get(cat, 0)
                comp_available = comp_available_cats.get(cat, 0)
                if amber_available != comp_available:
                    comparison['differences'].append(
                        f"{cat} Available Tenancies: Amber has {amber_available}, {comp_name} has {comp_available}"
                    )
                    if comp_available > amber_available:
                        comparison['improvement_needed'].append(f'{cat} Available Tenancy Count')
                        comparison['competitor_better_count'] += 1
        
        elif section_name == 'Amenities':
            # Only use property-level amenities (what's shown on website)
            amber_amenities = amber_data.get('amenities', []) or []
            comp_amenities = competitor_data.get('amenities', []) or []

            comparison['amber'] = {
                'has_content': amber_data.get('has_content', False),
                'amenity_count': amber_data.get('amenity_count', len(amber_amenities)),
                'amenities': amber_amenities
            }
            comparison['competitor'] = {
                'has_content': competitor_data.get('has_content', False),
                'amenity_count': competitor_data.get('amenity_count', len(comp_amenities)),
                'amenities': comp_amenities
            }
            
            # Simple rule-based count comparison
            if comparison['amber']['amenity_count'] != comparison['competitor']['amenity_count']:
                comparison['differences'].append(
                    f"Amenities: Amber has {comparison['amber']['amenity_count']}, "
                    f"{comp_name} has {comparison['competitor']['amenity_count']}"
                )
                if comparison['competitor']['amenity_count'] > comparison['amber']['amenity_count']:
                    comparison['improvement_needed'].append('Amenity Count')
                    comparison['competitor_better_count'] += 1
            
            # Use AI to find semantic overlaps and unique amenities with error handling
            try:
                ai_amenity_analysis = self.ai_analyzer.analyze_amenity_gaps(
                    amber_amenities=amber_amenities,
                    competitor_amenities=comp_amenities,  # Pass competitor amenities (generic parameter)
                    competitor_name=comp_name  # Pass competitor name for context
                )
                # Validate result
                if not ai_amenity_analysis or not isinstance(ai_amenity_analysis, dict):
                    raise ValueError("AI amenity analysis returned invalid result")
            except Exception as e:
                logger.warning(f"  ⚠️ AI amenity analysis failed: {e} - using rule-based fallback")
                # Return safe defaults
                ai_amenity_analysis = {
                    'matched_pairs': [],
                    'uhomes_unique': [],
                    'competitor_unique': [],
                    'amber_unique': [],
                    'summary': f'AI analysis unavailable: {str(e)[:200]}'
                }

            # Get unique amenities using generic field name (works for any competitor)
            # The analyzer now returns both competitor_unique and uhomes_unique for compatibility
            comp_unique = ai_amenity_analysis.get('competitor_unique', []) or ai_amenity_analysis.get('uhomes_unique', []) or []

            # If AI returns nothing but we have data, fall back to normalized rule-based unique detection
            if not comp_unique and (amber_amenities or comp_amenities):
                import re

                def normalize_amenity(amenity):
                    """Normalize amenity name for comparison (fallback)"""
                    if not amenity:
                        return ''
                    normalized = re.sub(r'[^a-z0-9\s]', '', str(amenity).lower())
                    return ' '.join(normalized.split())

                amber_norm = {normalize_amenity(a): a for a in amber_amenities if a and str(a).strip()}
                comp_norm = {normalize_amenity(u): u for u in comp_amenities if u and str(u).strip()}

                amber_keys = set(amber_norm.keys())
                comp_keys = set(comp_norm.keys())
                only_comp_keys = comp_keys - amber_keys
                comp_unique = sorted([comp_norm[k] for k in only_comp_keys])

            # Store list for sheet output
            comparison['competitor']['only_competitor_amenities'] = sorted(comp_unique)
            comparison['only_competitor_count'] = len(comp_unique)

            if comp_unique:
                comparison['differences'].append(
                    f"Only in {comp_name}: {', '.join(list(comparison['competitor']['only_competitor_amenities'])[:5])}"
                )
                comparison['improvement_needed'].append(f'Unique Amenities ({len(comp_unique)} more)')
                comparison['competitor_better_count'] += 1
        
        elif section_name == 'Offers':
            comparison['amber'] = {
                'has_content': amber_data.get('has_content', False),
                'offer_count': amber_data.get('offer_count', 0),
                'offers': amber_data.get('offers', [])
            }
            comparison['competitor'] = {
                'has_content': competitor_data.get('has_content', False),
                'offer_count': competitor_data.get('offer_count', 0),
                'offers': competitor_data.get('offers', [])
            }
            
            if comparison['amber']['offer_count'] != comparison['competitor']['offer_count']:
                comparison['differences'].append(
                    f"Offers: Amber has {comparison['amber']['offer_count']}, "
                    f"{comp_name} has {comparison['competitor']['offer_count']}"
                )
                if comparison['competitor']['offer_count'] > comparison['amber']['offer_count']:
                    comparison['improvement_needed'].append('Offer Count')
                    comparison['competitor_better_count'] += 1
        
        elif section_name == 'About Property':
            # Get content for AI analysis
            amber_content = amber_data.get('content', '')
            comp_content = competitor_data.get('content', '')
            amber_all_desc = amber_data.get('all_descriptions', {})
            comp_all_desc = competitor_data.get('all_descriptions', {})
            amber_highlights = amber_data.get('highlights', [])
            comp_highlights = competitor_data.get('highlights', [])
            
            # Use AI to analyze content differences with error handling
            try:
                ai_analysis = self.ai_analyzer.analyze_about_property(
                    amber_content, 
                    comp_content,
                    amber_all_desc,
                    comp_all_desc,
                    amber_highlights,
                    comp_highlights,
                    competitor_name=comp_name  # Pass competitor name for context
                )
                # Validate result
                if not ai_analysis or not isinstance(ai_analysis, dict):
                    raise ValueError("AI about property analysis returned invalid result")
            except Exception as e:
                logger.warning(f"  ⚠️ AI about property analysis failed: {e} - using rule-based comparison only")
                # Return safe defaults
                ai_analysis = {
                    'competitor_strengths': [],
                    'uhomes_strengths': [],
                    'amber_gaps': [],
                    'improvement_needed': [],
                    'summary': f'AI analysis unavailable: {str(e)[:200]}'
                }
            
            # Ensure both field names exist for backward compatibility
            # New model uses competitor_strengths, but we keep uhomes_strengths for legacy
            if 'competitor_strengths' in ai_analysis and 'uhomes_strengths' not in ai_analysis:
                ai_analysis['uhomes_strengths'] = ai_analysis['competitor_strengths']
            elif 'uhomes_strengths' in ai_analysis and 'competitor_strengths' not in ai_analysis:
                ai_analysis['competitor_strengths'] = ai_analysis['uhomes_strengths']
            
            comparison['amber'] = {
                'has_content': amber_data.get('has_content', False),
                'word_count': amber_data.get('word_count', 0)
            }
            comparison['competitor'] = {
                'has_content': competitor_data.get('has_content', False),
                'word_count': competitor_data.get('word_count', 0)
            }
            comparison['ai_analysis'] = ai_analysis
            
            if comparison['amber']['word_count'] != comparison['competitor']['word_count']:
                diff = abs(comparison['amber']['word_count'] - comparison['competitor']['word_count'])
                comparison['differences'].append(
                    f"Word count: Amber has {comparison['amber']['word_count']}, "
                    f"{comp_name} has {comparison['competitor']['word_count']} (difference: {diff})"
                )
                if comparison['competitor']['word_count'] > comparison['amber']['word_count']:
                    comparison['improvement_needed'].append('Word Count')
                    comparison['competitor_better_count'] += 1
            
            # Add AI-identified improvements
            if ai_analysis.get('improvement_needed'):
                comparison['competitor_better_count'] += len(ai_analysis['improvement_needed'])
        
        elif section_name == 'FAQs':
            # Get FAQ lists for AI analysis
            amber_faqs = amber_data.get('faqs', [])
            comp_faqs = competitor_data.get('faqs', [])
            
            # Use AI to identify missing FAQs with error handling
            try:
                ai_analysis = self.ai_analyzer.analyze_faq_gaps(amber_faqs, comp_faqs, competitor_name=comp_name)
                # Validate result
                if not ai_analysis or not isinstance(ai_analysis, dict):
                    raise ValueError("AI FAQ analysis returned invalid result")
            except Exception as e:
                logger.warning(f"  ⚠️ AI FAQ analysis failed: {e} - using rule-based comparison only")
                # Return safe defaults
                ai_analysis = {
                    'missing_faqs': [],
                    'unique_topics': [],
                    'summary': f'AI analysis unavailable: {str(e)[:200]}'
                }
            
            comparison['amber'] = {
                'has_content': amber_data.get('has_content', False),
                'faq_count': amber_data.get('faq_count', 0),
                'faqs': amber_faqs
            }
            comparison['competitor'] = {
                'has_content': competitor_data.get('has_content', False),
                'faq_count': competitor_data.get('faq_count', 0),
                'faqs': comp_faqs,
                'missing_faqs_in_amber': ai_analysis.get('missing_faqs', [])
            }
            
            # Rule-based count comparison
            if comparison['amber']['faq_count'] != comparison['competitor']['faq_count']:
                comparison['differences'].append(
                    f"FAQs: Amber has {comparison['amber']['faq_count']}, "
                    f"{comp_name} has {comparison['competitor']['faq_count']}"
                )
                if comparison['competitor']['faq_count'] > comparison['amber']['faq_count']:
                    comparison['improvement_needed'].append('FAQ Count')
                    comparison['competitor_better_count'] += 1
            
            # AI-based gap analysis
            missing_faqs = ai_analysis.get('missing_faqs', [])
            if missing_faqs:
                comparison['differences'].append(
                    f"Missing FAQs in Amber: {len(missing_faqs)} FAQs"
                )
                comparison['improvement_needed'].append(f'Missing FAQs ({len(missing_faqs)} FAQs)')
                comparison['competitor_better_count'] += 1
            
            comparison['ai_analysis'] = {
                'missing_faqs': missing_faqs,
                'unique_topics': ai_analysis.get('unique_topics', []),
                'summary': ai_analysis.get('summary', '')
            }
        
        elif section_name == 'Reviews':
            comparison['amber'] = {
                'has_content': amber_data.get('has_reviews', False),
                'review_count': amber_data.get('review_count', 0)
            }
            comparison['competitor'] = {
                'has_content': competitor_data.get('has_reviews', False),
                'review_count': competitor_data.get('review_count', 0)
            }
            
            if comparison['amber']['review_count'] != comparison['competitor']['review_count']:
                comparison['differences'].append(
                    f"Reviews: Amber has {comparison['amber']['review_count']}, "
                    f"{comp_name} has {comparison['competitor']['review_count']}"
                )
                if comparison['competitor']['review_count'] > comparison['amber']['review_count']:
                    comparison['improvement_needed'].append('Review Count')
                    comparison['competitor_better_count'] += 1
        
        return comparison
    
    def _compare_payment_cancellation_combined(
        self,
        property_id: str,
        amber_payment: pd.DataFrame,
        comp_payment: pd.DataFrame,
        amber_cancellation: pd.DataFrame,
        comp_cancellation: pd.DataFrame,
        competitor: str = 'uhomes'
    ) -> Dict[str, Any]:
        """
        Compare Payment & Cancellation sections combined using AI analysis
        
        Args:
            amber_payment: Amber payment section DataFrame
            comp_payment: Competitor payment section DataFrame
            amber_cancellation: Amber cancellation section DataFrame
            comp_cancellation: Competitor cancellation section DataFrame
            competitor: Competitor name
            
        Returns:
            Comparison dictionary with AI analysis
        """
        # Extract data from DataFrames
        amber_payment_data = {}
        comp_payment_data = {}
        amber_cancellation_data = {}
        comp_cancellation_data = {}
        
        if len(amber_payment) > 0:
            amber_json = amber_payment.iloc[0].get('Content_JSON', '{}')
            try:
                amber_payment_data = json.loads(amber_json) if amber_json else {}
            except:
                amber_payment_data = {}
        
        if len(comp_payment) > 0:
            comp_json = comp_payment.iloc[0].get('Content_JSON', '{}')
            try:
                comp_payment_data = json.loads(comp_json) if comp_json else {}
            except:
                comp_payment_data = {}
        
        if len(amber_cancellation) > 0:
            amber_json = amber_cancellation.iloc[0].get('Content_JSON', '{}')
            try:
                amber_cancellation_data = json.loads(amber_json) if amber_json else {}
            except:
                amber_cancellation_data = {}
        
        if len(comp_cancellation) > 0:
            comp_json = comp_cancellation.iloc[0].get('Content_JSON', '{}')
            try:
                comp_cancellation_data = json.loads(comp_json) if comp_json else {}
            except:
                comp_cancellation_data = {}
        
        # Competitor display name
        comp_name = competitor.replace('universityliving', 'University Living').replace('uhomes', 'UHomes').title()
        
        # Use AI to analyze payment & cancellation with comprehensive error handling
        try:
            ai_analysis = self.ai_analyzer.analyze_payment_cancellation(
                amber_payment_data,
                comp_payment_data,
                amber_cancellation_data,
                comp_cancellation_data,
                competitor_name=comp_name  # Pass competitor name for context
            )
            
            # Validate AI analysis result
            if not ai_analysis or not isinstance(ai_analysis, dict):
                raise ValueError("AI analysis returned invalid result")
                
        except Exception as e:
            # CRITICAL: AI analysis failure should not break comparison
            logger.warning(f"  ⚠️ AI payment/cancellation analysis failed: {e}")
            logger.warning(f"  ⚠️ Continuing with rule-based comparison only")
            import traceback
            logger.debug(f"  ⚠️ AI analysis traceback: {traceback.format_exc()}")
            
            # Return safe defaults that match expected structure
            ai_analysis = {
                'payment_gaps': [],
                'cancellation_gaps': [],
                'other_policy_gaps': [],
                'summary': {
                    'executive_summary': f'AI analysis unavailable: {str(e)[:200]}',
                    'key_gaps': [],
                    'total_gaps': 0,
                    'high_priority_gaps': 0
                },
                'actionable_recommendations': [],
                # Legacy fields for backward compatibility
                'uhomes_only': [],
                'improvement_needed': [],
                'summary_text': f'AI analysis unavailable: {str(e)[:200]}'
            }

        # ------------------------------------------------------------------
        # Structured policy stats (backend only – counts & diffs from flags)
        # Use improved policy comparison utilities
        # ------------------------------------------------------------------
        try:
            from src.utils.policy_comparison import (
                get_policies_with_fallback,
                compute_policy_stats,
                validate_policy_structure
            )
            
            # Read policies with robust fallback logic
            amber_policies, amber_source = get_policies_with_fallback(
                self.sheets,
                property_id,
                'amber',
                amber_payment_data
            )
            
            comp_policies, comp_source = get_policies_with_fallback(
                self.sheets,
                property_id,
                competitor.lower(),
                comp_payment_data
            )
            
            # Log source information
            logger.debug(f"Amber policies source: {amber_source}")
            logger.debug(f"Competitor policies source: {comp_source}")
            
            # Validate policy structures (log warnings but continue)
            amber_valid, amber_errors = validate_policy_structure(amber_policies)
            if not amber_valid:
                logger.warning(f"Amber policies structure validation errors: {amber_errors}")
            
            comp_valid, comp_errors = validate_policy_structure(comp_policies)
            if not comp_valid:
                logger.warning(f"Competitor policies structure validation errors: {comp_errors}")
            
            # Compute policy stats with validation
            policy_stats = compute_policy_stats(amber_policies, comp_policies, validate=True)
            
        except ImportError:
            # Fallback to legacy implementation if new utilities not available
            logger.warning("Policy comparison utilities not available, using legacy implementation")
            
            def _compute_policy_stats_legacy(
                amber_policies: Optional[Dict[str, Any]],
                comp_policies: Optional[Dict[str, Any]],
            ) -> Dict[str, Dict[str, Any]]:
                section_names = [
                    'payment_policies',
                    'cancellation_policies',
                    'other_fees',
                    'house_rules',
                ]
                stats: Dict[str, Dict[str, Any]] = {}

                for section in section_names:
                    amber_section = (amber_policies or {}).get(section, {}) if isinstance(amber_policies, dict) else {}
                    comp_section = (comp_policies or {}).get(section, {}) if isinstance(comp_policies, dict) else {}

                    def _count_true(section_dict: Dict[str, Any]) -> int:
                        return sum(
                            1
                            for v in section_dict.values()
                            if isinstance(v, dict) and v.get('present') is True
                        )

                    amber_true = _count_true(amber_section)
                    comp_true = _count_true(comp_section)

                    diff_keys: List[str] = []
                    for key, comp_flag in comp_section.items():
                        if not isinstance(comp_flag, dict):
                            continue
                        if not comp_flag.get('present'):
                            continue
                        amber_flag = amber_section.get(key, {})
                        if not isinstance(amber_flag, dict) or not amber_flag.get('present'):
                            diff_keys.append(key)

                    stats[section] = {
                        'amber_true_count': amber_true,
                        'competitor_true_count': comp_true,
                        'diff_count': len(diff_keys),
                        'diff_keys': diff_keys,
                    }

                return stats
            
            # Read policies (legacy method)
            amber_policies = None
            comp_policies = None
            
            try:
                content_df = self.sheets.read_sheet('Content_Extraction')
                amber_policies_row = content_df[
                    (content_df['Property_ID'] == property_id) &
                    (content_df['Platform'].str.lower() == 'amber') &
                    (content_df['Section_Name'] == 'Policies')
                ]
                if len(amber_policies_row) > 0:
                    amber_policies_json = amber_policies_row.iloc[0].get('Content_JSON', '{}')
                    amber_policies_data = json.loads(amber_policies_json) if amber_policies_json else {}
                    amber_policies = amber_policies_data.get('policies', {})
                
                comp_policies_row = content_df[
                    (content_df['Property_ID'] == property_id) &
                    (content_df['Platform'].str.lower() == competitor.lower()) &
                    (content_df['Section_Name'] == 'Policies')
                ]
                if len(comp_policies_row) > 0:
                    comp_policies_json = comp_policies_row.iloc[0].get('Content_JSON', '{}')
                    comp_policies_data = json.loads(comp_policies_json) if comp_policies_json else {}
                    comp_policies = comp_policies_data.get('policies', {})
            except Exception as e:
                logger.warning(f"  ⚠️ Could not read from Policies section: {e}, falling back to Payment section")
            
            # Fallback: Read from Payment section
            if not amber_policies:
                amber_policies = amber_payment_data.get('policies') if isinstance(amber_payment_data, dict) else None
            if not comp_policies:
                comp_policies = comp_payment_data.get('policies') if isinstance(comp_payment_data, dict) else None
            
            # Ensure policies dicts exist
            if not amber_policies or not isinstance(amber_policies, dict):
                from src.rule_based_extractor import _build_empty_policies
                amber_policies = _build_empty_policies()
                logger.warning("  ⚠️ Amber policies missing, using empty structure")
            if not comp_policies or not isinstance(comp_policies, dict):
                from src.rule_based_extractor import _build_empty_policies
                comp_policies = _build_empty_policies()
                logger.warning("  ⚠️ Competitor policies missing, using empty structure")
            
            policy_stats = _compute_policy_stats_legacy(amber_policies, comp_policies)
        
        except Exception as e:
            # Last resort: Use empty stats
            logger.error(f"Error computing policy stats: {e}")
            policy_stats = {
                'payment_policies': {'amber_true_count': 0, 'competitor_true_count': 0, 'diff_count': 0, 'diff_keys': []},
                'cancellation_policies': {'amber_true_count': 0, 'competitor_true_count': 0, 'diff_count': 0, 'diff_keys': []},
                'other_fees': {'amber_true_count': 0, 'competitor_true_count': 0, 'diff_count': 0, 'diff_keys': []},
                'house_rules': {'amber_true_count': 0, 'competitor_true_count': 0, 'diff_count': 0, 'diff_keys': []},
            }
        
        # Backwards-compatible helpers
        # New structured schema: payment_gaps, cancellation_gaps, other_policy_gaps, summary, actionable_recommendations
        summary_block = ai_analysis.get("summary", {}) if isinstance(ai_analysis, dict) else {}
        high_priority_gaps = summary_block.get("high_priority_gaps")
        total_gaps = summary_block.get("total_gaps")
        executive_summary = summary_block.get("executive_summary", "")
        # Legacy-style lists for backward compatibility (may not exist with new schema)
        legacy_improvements = ai_analysis.get("improvement_needed", []) if isinstance(ai_analysis, dict) else []
        legacy_competitor_only = ai_analysis.get("competitor_only", []) or ai_analysis.get("uhomes_only", [])

        comparison = {
            'section': 'Payment & Cancellation',
            'amber': {
                'has_content': amber_payment_data.get('has_content', False) or amber_cancellation_data.get('has_cancellation_policy', False)
            },
            'competitor': {
                'has_content': comp_payment_data.get('has_content', False) or comp_cancellation_data.get('has_cancellation_policy', False)
            },
            'competitor_name': comp_name,
            'differences': [],
            # Legacy fields for compatibility – may be empty when using new schema
            'improvement_needed': legacy_improvements,
            # For scoring, prefer structured summary.high_priority_gaps, fall back to len(legacy_improvements)
            'competitor_better_count': (
                high_priority_gaps
                if isinstance(high_priority_gaps, int)
                else len(legacy_improvements)
            ),
            'ai_analysis': {
                # New structured analysis (if present)
                'summary': summary_block,
                'payment_gaps': ai_analysis.get('payment_gaps', []) if isinstance(ai_analysis, dict) else [],
                'cancellation_gaps': ai_analysis.get('cancellation_gaps', []) if isinstance(ai_analysis, dict) else [],
                'other_policy_gaps': ai_analysis.get('other_policy_gaps', []) if isinstance(ai_analysis, dict) else [],
                'actionable_recommendations': ai_analysis.get('actionable_recommendations', []) if isinstance(ai_analysis, dict) else [],
                # Aggregated policy stats derived from Policies_JSON (backend use)
                'policy_stats': policy_stats,
                # Full policies snapshot for debug/visibility in sheets
                'policies_debug': {
                    'amber': amber_policies,
                    'competitor': comp_policies,
                },
                # Legacy-style fields for backward compatibility with existing sheets / tooling
                'competitor_only': legacy_competitor_only,
                'improvement_needed': legacy_improvements,
                'summary_text': executive_summary or ai_analysis.get('summary', '') if isinstance(ai_analysis, dict) else ''
            }
        }
        
        # Add differences from AI analysis
        if legacy_competitor_only:
            comparison['differences'].append(
                f"{comp_name} only features: {len(legacy_competitor_only)} items"
            )
        if legacy_improvements:
            comparison['differences'].extend(
                [f"Improvement: {item}" for item in legacy_improvements[:5]]
            )
        # Also surface top structured gaps (for text report) if available
        top_structured_gaps = []
        for gap in (ai_analysis.get('payment_gaps', []) if isinstance(ai_analysis, dict) else []):
            desc = gap.get('gap') or gap.get('policy_area')
            if desc:
                top_structured_gaps.append(desc)
            if len(top_structured_gaps) >= 3:
                break
        if top_structured_gaps:
            comparison['differences'].append(
                f"Key policy gaps: {', '.join(top_structured_gaps)}"
            )
        
        return comparison
    
    def _get_hierarchical_headers(self, competitor: str = 'UHomes') -> tuple:
        """
        Get 3-row hierarchical headers for Sheets
        
        Args:
            competitor: Name of competitor platform (e.g., 'UHomes', 'UniversityLiving')
        
        Returns:
            Tuple of (row1_sections, row2_subsections, row3_platforms, merge_ranges, row2_merge_ranges)
            merge_ranges: List of dicts with merge info for section headers (row 1)
            row2_merge_ranges: List of dicts with merge info for sub-section headers (row 2)
        """
        # Normalize competitor name for display
        # Handle specific platform names first, then apply title case
        comp_display = competitor.replace('universityliving', 'University Living').replace('uhomes', 'UHomes').replace('_', ' ').title()
        
        # Row 1: Section names (will be merged)
        row1 = ['Property_ID', 'Property_Name', 'Link']
        
        # Row 2: Sub-section names
        row2 = ['', '', '']  # First 3 columns empty (for Property_ID, Name, Link)
        
        # Row 3: Platform names (Amber | Competitor)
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
            row2.extend([sub, ''])  # Sub-section name, empty (for competitor)
            row3.extend(['Amber', comp_display])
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
        row3.extend(['Amber', comp_display])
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
        row3.extend(['Amber', comp_display])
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
            row3.extend(['Amber', comp_display])
            row2_merge_ranges.append({
                'subsection': sub,
                'start_col': sub_start + 1,
                'end_col': sub_start + 2,
                'row': 2
            })
            current_col += 2
        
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
        row3.extend(['Amber', comp_display])
        row2_merge_ranges.append({
            'subsection': 'Count',
            'start_col': sub_start + 1,
            'end_col': sub_start + 2,
            'row': 2
        })
        current_col += 2
        # Unique to competitor count (single column)
        row2.append(f'Unique to {comp_display}')
        row3.append('Count')
        current_col += 1
        # Only in competitor (JSON List) - single column
        row2.append(f'Only in {comp_display}')
        row3.append('(JSON List)')
        current_col += 1
        merge_ranges.append({
            'section': 'Amenities',
            'start_col': section_start + 1,
            'end_col': current_col,
            'row': 1
        })
        row1.extend(['Amenities'] * (current_col - section_start))
        
        # Policies section (policy stats + optional debug JSON)
        section_start = current_col
        # Policy stats – Payment Policies (4 columns under one header)
        sub_start = current_col
        row2.extend(['Payment Policies'] * 4)
        row3.extend(['Amber_Count', f'{comp_display}_Count', 'Diff_Count', 'Diff_Keys'])
        row2_merge_ranges.append({
            'subsection': 'Payment Policies',
            'start_col': sub_start + 1,
            'end_col': sub_start + 4,
            'row': 2
        })
        current_col += 4
        # Policy stats – Cancellation Policies
        sub_start = current_col
        row2.extend(['Cancellation Policies'] * 4)
        row3.extend(['Amber_Count', f'{comp_display}_Count', 'Diff_Count', 'Diff_Keys'])
        row2_merge_ranges.append({
            'subsection': 'Cancellation Policies',
            'start_col': sub_start + 1,
            'end_col': sub_start + 4,
            'row': 2
        })
        current_col += 4
        # Policy stats – Other Fees
        sub_start = current_col
        row2.extend(['Other Fees'] * 4)
        row3.extend(['Amber_Count', f'{comp_display}_Count', 'Diff_Count', 'Diff_Keys'])
        row2_merge_ranges.append({
            'subsection': 'Other Fees',
            'start_col': sub_start + 1,
            'end_col': sub_start + 4,
            'row': 2
        })
        current_col += 4
        # Policy stats – House Rules
        sub_start = current_col
        row2.extend(['House Rules'] * 4)
        row3.extend(['Amber_Count', f'{comp_display}_Count', 'Diff_Count', 'Diff_Keys'])
        row2_merge_ranges.append({
            'subsection': 'House Rules',
            'start_col': sub_start + 1,
            'end_col': sub_start + 4,
            'row': 2
        })
        current_col += 4
        merge_ranges.append({
            'section': 'Policies',
            'start_col': section_start + 1,  # 1-indexed
            'end_col': current_col,
            'row': 1
        })
        row1.extend(['Policies'] * (current_col - section_start))
        
        # FAQs section
        section_start = current_col
        # Sub-headers: Count (Amber/Competitor), FAQ Summary (AI), Missing FAQs (AI)
        # Count spans 2 columns (Amber/Competitor)
        row2.extend(['Count', ''])
        row3.extend(['Amber', comp_display])
        row2_merge_ranges.append({
            'subsection': 'Count',
            'start_col': section_start + 1,  # 1-indexed
            'end_col': section_start + 2,    # 1-indexed
            'row': 2
        })
        current_col += 2
        # FAQ summary (AI) – single text column
        row2.append('FAQ Summary (AI)')
        row3.append('(Text)')
        current_col += 1
        # Missing FAQs (AI) – JSON list column
        row2.append('Missing FAQs (AI)')
        row3.append('(JSON List)')
        current_col += 1
        # Section spans from section_start to current_col-1 (0-indexed) → 1-indexed end_col = current_col
        merge_ranges.append({
            'section': 'FAQs',
            'start_col': section_start + 1,  # 1-indexed: first column of FAQs
            'end_col': current_col,
            'row': 1
        })
        row1.extend(['FAQs'] * (current_col - section_start))
        
        # Reviews section
        section_start = current_col
        sub_start = current_col
        row2.extend(['Count', ''])
        row3.extend(['Amber', comp_display])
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
        
        # Debug section – single column JSON with full policy snapshot per property
        debug_start = current_col
        row2.append('Policies JSON')
        row3.append('(JSON)')
        current_col += 1
        merge_ranges.append({
            'section': 'Debug',
            'start_col': debug_start + 1,
            'end_col': debug_start + 1,
            'row': 1,
            'single_column': True,  # Skip merge logic for single column
        })
        row1.extend(['Debug'] * (current_col - debug_start))
        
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
    
    def _get_sheets_headers(self, competitor: str = 'UHomes') -> List[str]:
        """Get flat column headers (for backward compatibility)"""
        _, row2, row3, _, _ = self._get_hierarchical_headers(competitor)
        # Return row3 (platform names) as the actual column headers
        return row3
    
    def _generate_sheets_row(self, comparison: Dict[str, Any], property_link: str = '', competitor: str = 'uhomes') -> List[Any]:
        """Generate a flat row for Sheets from comparison data
        
        Args:
            comparison: Comparison dictionary
            property_link: URL to the property
            competitor: Competitor platform name (e.g., 'uhomes', 'universityliving')
        """
        sections = comparison.get('sections', {})
        # Note: comparison stores competitor data under 'competitor' key, not the platform name
        
        # Helper to get values safely
        def get_section_value(section_name: str, key: str, platform: str, default=0):
            section = sections.get(section_name, {})
            # Map 'amber' to 'amber', everything else to 'competitor'
            data_key = 'amber' if platform == 'amber' else 'competitor'
            platform_data = section.get(data_key, {})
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
        
        # Calculate total improvement areas (check both competitor and uhomes for backward compatibility)
        total_improvement = sum(
            section.get('competitor_better_count', 0) or section.get('uhomes_better_count', 0)
            for section in sections.values()
        )

        # Policies section stats (from AI analysis - still stored under 'Payment & Cancellation' key in comparison dict)
        pc_section = sections.get('Payment & Cancellation', {}) or {}
        pc_ai = pc_section.get('ai_analysis', {}) or {}
        policy_stats = pc_ai.get('policy_stats', {}) or {}
        policies_debug = pc_ai.get('policies_debug', {}) or {}

        def _ps(section_name: str, key: str, default=0):
            s = policy_stats.get(section_name, {}) or {}
            return s.get(key, default)

        def _ps_keys(section_name: str) -> str:
            s = policy_stats.get(section_name, {}) or {}
            keys = s.get('diff_keys') or []
            if not isinstance(keys, list):
                return ''
            # Format as semicolon-separated, truncate to 500 chars if needed
            keys_str = '; '.join(str(k) for k in keys)
            if len(keys_str) > 500:
                # Truncate and add count of remaining
                remaining = len(keys) - keys_str[:500].count(';') - 1
                return keys_str[:500] + f"... ({remaining} more)"
            return keys_str

        # Build row
        row = [
            comparison.get('property_id', ''),
            comparison.get('property_name', ''),
            property_link,
            # Hero & Media (SIMPLIFIED: 5 columns only)
            get_section_value('Hero & Media', 'image_count', 'amber', 0),
            get_section_value('Hero & Media', 'image_count', 'competitor', 0),
            get_section_value('Hero & Media', 'video_count', 'amber', 0),  # Total videos (includes video tours)
            get_section_value('Hero & Media', 'video_count', 'competitor', 0),
            get_section_value('Hero & Media', 'virtual_tour_count', 'amber', 0),  # Total virtual tours (includes 360° and 3D)
            get_section_value('Hero & Media', 'virtual_tour_count', 'competitor', 0),
            get_section_value('Hero & Media', 'live_count', 'amber', 0),  # Lives (competitor only)
            get_section_value('Hero & Media', 'live_count', 'competitor', 0),
            get_section_value('Hero & Media', 'by_tenant_count', 'amber', 0),  # By Tenants (competitor only)
            get_section_value('Hero & Media', 'by_tenant_count', 'competitor', 0),
            # Offers
            get_section_value('Offers', 'offer_count', 'amber', 0),
            get_section_value('Offers', 'offer_count', 'competitor', 0),
            # About Property
            get_section_value('About Property', 'word_count', 'amber', 0),
            get_section_value('About Property', 'word_count', 'competitor', 0),
            # About Property AI Analysis
            json.dumps(sections.get('About Property', {}).get('ai_analysis', {}), ensure_ascii=False),
            # Room Types
            get_section_value('Room Types', 'room_type_count', 'amber', 0),
            get_section_value('Room Types', 'room_type_count', 'competitor', 0),
            # Category-wise room type counts
            get_category_count('Studio', 'amber'),
            get_category_count('Studio', 'competitor'),
            get_category_count('Ensuite', 'amber'),
            get_category_count('Ensuite', 'competitor'),
            get_category_count('Non Ensuite', 'amber'),
            get_category_count('Non Ensuite', 'competitor'),
            # Available tenancies (matches website display)
            get_section_value('Room Types', 'total_available_tenancies', 'amber', 0) if get_section_value('Room Types', 'total_available_tenancies', 'amber', None) is not None else get_section_value('Room Types', 'total_tenancies', 'amber', 0),
            get_section_value('Room Types', 'total_available_tenancies', 'competitor', 0) if get_section_value('Room Types', 'total_available_tenancies', 'competitor', None) is not None else get_section_value('Room Types', 'total_tenancies', 'competitor', 0),
            # Total tenancies (all inventory including sold out)
            get_section_value('Room Types', 'total_tenancies', 'amber', 0),
            get_section_value('Room Types', 'total_tenancies', 'competitor', 0),
            # Available tenancy counts per category (matches website)
            get_category_available_tenancies('Studio', 'amber'),
            get_category_available_tenancies('Studio', 'competitor'),
            get_category_available_tenancies('Ensuite', 'amber'),
            get_category_available_tenancies('Ensuite', 'competitor'),
            get_category_available_tenancies('Non Ensuite', 'amber'),
            get_category_available_tenancies('Non Ensuite', 'competitor'),
            # Amenities (property-level only)
            get_section_value('Amenities', 'amenity_count', 'amber', 0),
            get_section_value('Amenities', 'amenity_count', 'competitor', 0),
            # Unique to competitor count - check both naming conventions
            sections.get('Amenities', {}).get('only_competitor_count', 0) or sections.get('Amenities', {}).get('only_uhomes_count', 0),
            # Only in competitor (JSON list)
            json.dumps(sections.get('Amenities', {}).get('competitor', {}).get('only_competitor_amenities', []) or
                      sections.get('Amenities', {}).get('competitor', {}).get('only_uhomes_amenities', [])),
            # Policies section (policy stats only - removed old AI summary columns)
            # Payment policy stats
            _ps('payment_policies', 'amber_true_count', 0),
            _ps('payment_policies', 'competitor_true_count', 0),
            _ps('payment_policies', 'diff_count', 0),
            _ps_keys('payment_policies'),
            # Cancellation policy stats
            _ps('cancellation_policies', 'amber_true_count', 0),
            _ps('cancellation_policies', 'competitor_true_count', 0),
            _ps('cancellation_policies', 'diff_count', 0),
            _ps_keys('cancellation_policies'),
            # Other Fees policy stats
            _ps('other_fees', 'amber_true_count', 0),
            _ps('other_fees', 'competitor_true_count', 0),
            _ps('other_fees', 'diff_count', 0),
            _ps_keys('other_fees'),
            # House Rules policy stats
            _ps('house_rules', 'amber_true_count', 0),
            _ps('house_rules', 'competitor_true_count', 0),
            _ps('house_rules', 'diff_count', 0),
            _ps_keys('house_rules'),
            # FAQs
            get_section_value('FAQs', 'faq_count', 'amber', 0),
            get_section_value('FAQs', 'faq_count', 'competitor', 0),
            # FAQ Summary (AI)
            sections.get('FAQs', {}).get('ai_analysis', {}).get('summary', ''),
            # Missing FAQs in Amber (AI analysis)
            json.dumps(sections.get('FAQs', {}).get('competitor', {}).get('missing_faqs_in_amber', []) or
                      sections.get('FAQs', {}).get('missing_faqs_in_amber', []), ensure_ascii=False),
            # Reviews
            get_section_value('Reviews', 'review_count', 'amber', 0),
            get_section_value('Reviews', 'review_count', 'competitor', 0),
            # Total Improvement Areas
            total_improvement,
            # Debug: full policies JSON snapshot (Amber + Competitor)
            json.dumps(policies_debug, ensure_ascii=False),
        ]
        
        return row
    
    def _calculate_summary(self, sections: Dict[str, Dict]) -> Dict[str, Any]:
        """Calculate summary metrics"""
        summary = {
            'total_sections': len(sections),
            'sections_with_differences': 0,
            'sections_with_content_amber': 0,
            'sections_with_content_competitor': 0,
            'key_differences': [],
            'total_competitor_better': 0
        }
        
        for section_name, section_data in sections.items():
            amber_has = section_data.get('amber', {}).get('has_content', False)
            # Check both 'competitor' and 'uhomes' for backward compatibility
            comp_data = section_data.get('competitor', {}) or section_data.get('uhomes', {})
            comp_has = comp_data.get('has_content', False)
            
            if amber_has:
                summary['sections_with_content_amber'] += 1
            if comp_has:
                summary['sections_with_content_competitor'] += 1
            
            differences = section_data.get('differences', [])
            if differences:
                summary['sections_with_differences'] += 1
                summary['key_differences'].extend(differences[:2])  # Top 2 per section
            
            # Count competitor better (check both field names)
            better_count = section_data.get('competitor_better_count', 0) or section_data.get('uhomes_better_count', 0)
            summary['total_competitor_better'] += better_count
        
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
    
    def compare_all_properties(self, write_to_sheets: bool = True) -> Dict[str, List[Dict[str, Any]]]:
        """
        Compare all properties against all available competitors and optionally write to Sheets
        
        Args:
            write_to_sheets: If True, write results to V0_Amber_vs_{Competitor} sheets
            
        Returns:
            Dictionary mapping competitor -> list of comparison dictionaries
        """
        logger.info("\n" + "="*80)
        logger.info("COMPARING ALL PROPERTIES (Multi-Competitor)")
        logger.info("="*80)
        
        try:
            # Get all properties that have completed scraping (SCRAPED or DONE status)
            input_df = self.sheets.read_sheet('Input_Properties')
            status_series = input_df['Status'].fillna('').astype(str).str.upper().str.strip()
            ready_mask = status_series.isin(['DONE', 'SCRAPED', 'EXTRACTED'])
            scraped_df = input_df[ready_mask]
            
            if len(scraped_df) == 0:
                logger.info("No completed properties found for comparison (Status not in [DONE, SCRAPED, EXTRACTED])")
                return {}
            
            logger.info(f"Found {len(scraped_df)} properties to compare")
            
            # Get all available competitors from Content_Extraction
            content_df = self.sheets.read_sheet('Content_Extraction')
            all_platforms = content_df['Platform'].unique().tolist() if 'Platform' in content_df.columns else []
            
            # Filter to only non-amber platforms (competitors)
            competitors = [p for p in all_platforms if p.lower() != 'amber']
            logger.info(f"Found competitors: {competitors}")
            
            if not competitors:
                logger.warning("No competitor data found in Content_Extraction")
                return {}
            
            all_comparisons = {}  # competitor -> list of comparisons
            property_links = {}  # Store links for each property
            
            for idx, row in scraped_df.iterrows():
                property_id = row['Property_ID']
                property_links[property_id] = row.get('Amber_URL', '')  # Use Amber URL as link
            
            # Compare each property against each available competitor
            for competitor in competitors:
                logger.info(f"\n{'='*60}")
                logger.info(f"Comparing against {competitor.upper()}")
                logger.info(f"{'='*60}")
                
                comparisons = []
                
                for idx, row in scraped_df.iterrows():
                    property_id = row['Property_ID']
                    
                    # Check if this property has data for this competitor
                    property_content = content_df[content_df['Property_ID'] == property_id]
                    has_competitor_data = len(property_content[property_content['Platform'] == competitor]) > 0
                    
                    if not has_competitor_data:
                        logger.info(f"  Skipping {property_id} - no {competitor} data")
                        continue
                    
                    logger.info(f"  Comparing {property_id} vs {competitor}...")
                    comparison = self.compare_property(property_id, competitor)
                    if 'error' not in comparison:
                        comparisons.append(comparison)
                
                if comparisons:
                    all_comparisons[competitor] = comparisons
                    logger.info(f"\n✅ Compared {len(comparisons)} properties against {competitor}")
                    
                    # Write to Sheets if requested
                    if write_to_sheets:
                        self.write_comparison_to_sheets(comparisons, property_links, competitor)
            
            return all_comparisons
            
        except Exception as e:
            logger.error(f"Error comparing all properties: {e}")
            import traceback
            traceback.print_exc()
            return {}
    
    def write_comparison_to_sheets(self, comparisons: List[Dict[str, Any]], property_links: Dict[str, str], competitor: str = 'UHomes'):
        """
        Write comparison results to Google Sheets
        
        Args:
            comparisons: List of comparison dictionaries
            property_links: Dictionary mapping property_id to link
            competitor: Competitor platform name (e.g., 'UHomes', 'UniversityLiving')
        """
        logger.info("\n" + "="*80)
        logger.info(f"WRITING COMPARISON RESULTS TO SHEETS (Amber vs {competitor})")
        logger.info("="*80)
        
        # Normalize competitor name for sheet name
        # First normalize common competitor names, then clean up formatting
        comp_normalized = competitor.lower().strip()
        if comp_normalized == 'universityliving':
            comp_name = 'UniversityLiving'
        elif comp_normalized == 'uhomes':
            comp_name = 'UHomes'
        else:
            comp_name = competitor.replace('_', '').replace(' ', '').title()
        sheet_name = f'V0_Amber_vs_{comp_name}'
        
        try:
            # Get hierarchical headers with competitor name
            row1_sections, row2_subsections, row3_platforms, merge_ranges, row2_merge_ranges = self._get_hierarchical_headers(competitor)
            
            # Check if sheet exists (try various casing options)
            worksheet = None
            actual_sheet_name = sheet_name  # Track actual sheet name used
            
            # Try to find existing sheet with various name formats
            existing_sheets = self.sheets.get_sheet_names()
            existing_sheet_lower = {s.lower(): s for s in existing_sheets}
            
            sheet_is_new = False
            if sheet_name.lower() in existing_sheet_lower:
                # Sheet exists - append to it instead of deleting
                actual_sheet_name = existing_sheet_lower[sheet_name.lower()]
                logger.info(f"Sheet '{actual_sheet_name}' exists, will append new data to existing sheet")
                try:
                    worksheet = self.sheets.workbook.worksheet(actual_sheet_name)
                    logger.info(f"   Opened existing sheet '{actual_sheet_name}'")
                except Exception as get_err:
                    logger.warning(f"   Could not open existing sheet: {get_err}")
                    worksheet = None
            else:
                # Sheet doesn't exist - create new
                logger.info(f"Sheet '{sheet_name}' does not exist, creating fresh sheet")
                sheet_is_new = True
                try:
                    worksheet = self.sheets.workbook.add_worksheet(title=sheet_name, rows=1000, cols=len(row3_platforms))
                    actual_sheet_name = sheet_name
                    logger.info(f"✅ Created sheet '{sheet_name}'")
                except Exception as create_err:
                    logger.warning(f"Could not create sheet: {create_err}")
                    worksheet = None
            
            if worksheet is None:
                logger.error(f"Could not create or find sheet '{sheet_name}'")
                return
            
            # Check if headers already exist (only set up headers for new sheets)
            import time
            time.sleep(1)  # Wait for sheet operations
            existing_values = worksheet.get_all_values()
            headers_exist = False
            
            if len(existing_values) >= 3:
                # Check if first 3 rows look like headers (non-empty row 1)
                if existing_values[0] and any(str(v).strip() for v in existing_values[0] if v):
                    headers_exist = True
                    logger.info(f"   Headers already exist in sheet '{actual_sheet_name}', skipping header setup")
            
            # Only set up headers if this is a new sheet or headers don't exist
            if sheet_is_new or not headers_exist:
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
                
                # Write headers with retry logic to handle race conditions
                max_write_retries = 3
                write_success = False
                for write_attempt in range(max_write_retries):
                    try:
                        worksheet.update(values=headers, range_name=f'A1:{range_end}')
                        # Verify write completed by reading back
                        time.sleep(0.5)  # Reduced wait time
                        verify_values = worksheet.get_all_values()
                        if verify_values and len(verify_values) >= 3:
                            # Check if headers were written correctly
                            if len(verify_values[0]) == max_len:
                                write_success = True
                                break
                        if write_attempt < max_write_retries - 1:
                            time.sleep(1)  # Wait before retry
                    except Exception as write_err:
                        if write_attempt < max_write_retries - 1:
                            logger.warning(f"   Write attempt {write_attempt + 1} failed: {write_err}, retrying...")
                            time.sleep(1)
                        else:
                            logger.error(f"   Failed to write headers after {max_write_retries} attempts: {write_err}")
                            raise
                
                if not write_success:
                    raise Exception("Failed to verify header write completion")
                
                # Merge cells for section headers (row 1)
                time.sleep(0.5)  # Reduced wait time
                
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
            else:
                logger.info(f"   Using existing headers, will append data")
            
            # Generate rows
            rows = []
            for comparison in comparisons:
                property_id = comparison.get('property_id', '')
                link = property_links.get(property_id, '')
                row = self._generate_sheets_row(comparison, link, competitor.lower())
                rows.append(row)
            
            # Write data rows starting from first empty row after headers
            # Re-fetch worksheet to get latest data (in case headers were just written)
            worksheet = self.sheets.workbook.worksheet(actual_sheet_name)
            existing_values = worksheet.get_all_values()
            
            # Find the first empty row after headers (row 4 or after last data row)
            if len(existing_values) <= 3:
                # Only headers exist, start from row 4
                start_row = 4
            else:
                # Find last non-empty row (skip header rows 1-3)
                last_data_row = 3  # Start after headers
                for i in range(3, len(existing_values)):
                    # Check if row has any non-empty values (skip completely empty rows)
                    if any(str(v).strip() for v in existing_values[i] if v):
                        last_data_row = i + 1  # +1 because row numbers are 1-indexed
                
                start_row = last_data_row + 1  # Start from next row after last data
            
            logger.info(f"   Found {len(existing_values)} total rows in sheet, will append from row {start_row}")
            
            if rows:
                from gspread import utils
                end_row = start_row + len(rows) - 1
                end_col = len(row3_platforms)
                range_start = utils.rowcol_to_a1(start_row, 1)
                range_end = utils.rowcol_to_a1(end_row, end_col)
                worksheet.update(values=rows, range_name=f'{range_start}:{range_end}')
            
            logger.info(f"✅ Written {len(rows)} properties to '{actual_sheet_name}' sheet (appended from row {start_row})")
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
        
        # Mark all pending as SCRAPING (unified lifecycle) - ATOMIC UPDATE to prevent race conditions
        # Only update if status is still PENDING (prevents duplicate processing)
        marked_count = 0
        for idx, row in pending_df.iterrows():
            property_id = row["Property_ID"]
            sheet_row = idx + 2
            
            # Atomic update: only mark as SCRAPING if status is still PENDING
            # This prevents race conditions when multiple processes run simultaneously
            success = sheets.find_and_update(
                'Input_Properties',
                search_col='Property_ID',
                search_value=property_id,
                update_col='Status',
                update_value='SCRAPING',
                condition_col='Status',  # Only update if current status is PENDING
                condition_value='PENDING'
            )
            
            if success:
                marked_count += 1
                logger.debug(f"  ✅ Atomically marked {property_id} as SCRAPING")
            else:
                # Status was already changed by another process, skip this property
                logger.warning(f"  ⚠️ {property_id} status is no longer PENDING, skipping (likely being processed by another instance)")
                # Remove from pending_df to avoid processing
                pending_df = pending_df[pending_df['Property_ID'] != property_id]
        
        logger.info(f"Atomically marked {marked_count} properties as SCRAPING (skipped {len(pending_df) - marked_count} already in progress)")
        
        # Re-check if we have any properties left to process
        if len(pending_df) == 0:
            logger.info("No properties available for processing (all were already in progress)")
            return {"processed": 0, "failed": 0, "message": "No properties available (all already in progress)"}
        
        # Ensure required sheets have proper headers set up
        logger.info("Ensuring sheet headers are set up...")
        try:
            # Check/Setup Raw_Scraped_Data headers
            raw_scraped_headers = [
                'Property_ID', 'Platform', 'Property_Name', 'City', 'Country',
                'Markdown_Content', 'Raw_JSON_Data', 'Metadata_JSON',
                'Hero_Features_JSON', 'Payment_Details_JSON', 'Offers_JSON',
                'Nearby_Properties_JSON', 'Room_Types_JSON', 'Property_Metadata_JSON',
                'Videos_JSON', 'Virtual_Tours_JSON',
                'Images_Count', 'Images_URLs', 'Videos_Count', 'Virtual_Tours_Count',
                'Links_Count', 'Word_Count', 'Scraper_Used', 'Scraped_At'
            ]
            try:
                raw_df = sheets.read_sheet('Raw_Scraped_Data')
                existing_headers = list(raw_df.columns)
                if existing_headers != raw_scraped_headers:
                    logger.warning(f"Raw_Scraped_Data headers mismatch. Updating...")
                    sheets.setup_headers('Raw_Scraped_Data', raw_scraped_headers)
                    logger.info("✅ Raw_Scraped_Data headers updated")
            except (ValueError, Exception) as e:
                # Sheet doesn't exist or is empty, create it
                logger.info("Setting up Raw_Scraped_Data sheet...")
                sheets.setup_headers('Raw_Scraped_Data', raw_scraped_headers)
                logger.info("✅ Raw_Scraped_Data sheet created")
        except Exception as e:
            logger.warning(f"Could not verify Raw_Scraped_Data headers: {e}")
        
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
            sheet_row = idx + 2
            
            # Track processing start time for stuck process detection
            processing_start_time = datetime.now()
            
            try:
                logger.info(f"\n{'=' * 60}")
                logger.info(f"PROCESSING: {property_id}")
                logger.info(f"{'=' * 60}")
                
                # Store link
                property_links[property_id] = amber_url
                
                # ========== STEP 1: SCRAPE (Amber + All Competitors in parallel) ==========
                logger.info(f"\n📥 STEP 1: SCRAPING {property_id}")
                # Status should already be SCRAPING from atomic update above, but update to ensure consistency
                worksheet.update_cell(sheet_row, status_col_idx, 'SCRAPING')
                
                # Get all competitor URLs using the same logic as run_scraper_api_only.py
                from run_scraper_api_only import get_competitor_urls
                competitor_urls = get_competitor_urls(row)
                
                # Amber is required
                if not amber_url:
                    raise Exception("Amber_URL is required but missing")
                
                # Combine Amber + competitors
                all_urls = {'amber': amber_url}
                all_urls.update(competitor_urls)
                
                logger.info(f"  Found {len(all_urls)} platform(s) to scrape: {', '.join(all_urls.keys())}")
                
                scrape_results: Dict[str, Any] = {}
                
                def _scrape_platform(platform: str, url: str):
                    if not url:
                        return
                    logger.info(f"  Scraping {platform.capitalize()}: {url}")
                    success, data = scrape_url_api_only(url, property_id, platform, sheets)
                    scrape_results[platform] = (success, data)
                
                threads = []
                # Scrape all platforms in parallel
                for platform, url in all_urls.items():
                    if url and str(url).strip():
                        t = threading.Thread(target=_scrape_platform, args=(platform, url))
                        threads.append(t)
                        t.start()
                
                # Wait for all scrapes to finish
                for t in threads:
                    t.join()

                scrape_success = 0
                scrape_failed = []

                # Ensure Raw_Scraped_Data headers are set up before writing
                raw_scraped_headers = [
                    'Property_ID', 'Platform', 'Property_Name', 'City', 'Country',
                    'Markdown_Content', 'Raw_JSON_Data', 'Metadata_JSON',
                    'Hero_Features_JSON', 'Payment_Details_JSON', 'Offers_JSON',
                    'Nearby_Properties_JSON', 'Room_Types_JSON', 'Property_Metadata_JSON',
                    'Videos_JSON', 'Virtual_Tours_JSON',
                    'Images_Count', 'Images_URLs', 'Videos_Count', 'Virtual_Tours_Count',
                    'Links_Count', 'Word_Count', 'Scraper_Used', 'Scraped_At'
                ]
                
                # Persist scrape results to Raw_Scraped_Data sheet (sequential writes)
                for platform, url in all_urls.items():
                    if not url or not str(url).strip():
                        continue
                    
                    result = scrape_results.get(platform)
                    if result:
                        success, data = result
                        if success and data:
                            try:
                                sheets.append_row("Raw_Scraped_Data", data, expected_headers=raw_scraped_headers)
                                scrape_success += 1
                                logger.info(f"  ✅ {platform.capitalize()} scraped and saved")
                            except Exception as e:
                                logger.error(f"  ❌ Error saving {platform} data: {e}")
                                import traceback
                                traceback.print_exc()
                                scrape_failed.append(platform)
                        else:
                            logger.error(f"  ❌ {platform.capitalize()} scraping failed")
                            scrape_failed.append(platform)
                    else:
                        logger.error(f"  ❌ {platform.capitalize()} scraping failed (no result)")
                        scrape_failed.append(platform)

                # Require at least Amber to succeed
                if 'amber' in scrape_failed or scrape_success == 0:
                    raise Exception(f"Amber scraping failed - cannot proceed without Amber data")
                
                # Warn if competitors failed, but continue
                if scrape_failed:
                    failed_competitors = [p for p in scrape_failed if p != 'amber']
                    if failed_competitors:
                        logger.warning(f"  ⚠️ Some competitors failed: {', '.join(failed_competitors)}")
                        logger.info(f"  ✅ Continuing with {scrape_success} successful scrape(s)")
                
                # Small pause before extraction to be gentle on Sheets/API
                time.sleep(1)
                
                # ========== STEP 2: EXTRACT ==========
                logger.info(f"\n📊 STEP 2: EXTRACTING {property_id}")
                worksheet.update_cell(sheet_row, status_col_idx, 'EXTRACTING')
                
                # Use same initialization as command line (hybrid approach with AI validation)
                extractor = ContentExtractor(use_ai_validation=True)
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
                # Detect which competitor(s) are available for this property
                try:
                    # Read with expected headers to handle duplicates
                    content_headers = [
                        'Property_ID', 'Platform', 'Property_Name', 'Section_Name',
                        'Content_JSON', 'Item_Count', 'Word_Count', 'Image_Count',
                        'Video_Count', 'Virtual_Tour_Count', 'Tenancy_Count',
                        'Room_Category_Count', 'Has_Content', 'Extracted_At'
                    ]
                    content_df = sheets.read_sheet('Content_Extraction', expected_headers=content_headers)
                    # Handle empty sheet case
                    if len(content_df) == 0:
                        logger.warning(f"  ⚠️ Content_Extraction sheet is empty for {property_id}, skipping comparison")
                        worksheet.update_cell(sheet_row, status_col_idx, 'DONE')
                        if last_run_col_idx:
                            worksheet.update_cell(sheet_row, last_run_col_idx, datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
                        processed_count += 1
                        continue
                    
                    # Check if required columns exist
                    if 'Property_ID' not in content_df.columns or 'Platform' not in content_df.columns:
                        logger.error(f"  ❌ Content_Extraction sheet missing required columns (Property_ID, Platform)")
                        raise Exception("Content_Extraction sheet structure invalid")
                    
                    property_content = content_df[content_df['Property_ID'] == property_id]
                    # Normalize platform names to lowercase for consistency
                    if len(property_content) > 0:
                        available_competitors = [str(p).lower() for p in property_content['Platform'].unique() if str(p).lower() != 'amber']
                    else:
                        available_competitors = []
                except Exception as e:
                    logger.error(f"  ❌ Error reading Content_Extraction sheet: {e}")
                    raise
                
                if not available_competitors:
                    logger.warning(f"  ⚠️ No competitor data found for {property_id}, skipping comparison")
                    # Still mark as done since scraping/extraction succeeded
                    worksheet.update_cell(sheet_row, status_col_idx, 'DONE')
                    if last_run_col_idx:
                        worksheet.update_cell(sheet_row, last_run_col_idx, datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
                    processed_count += 1
                    continue
                
                # Compare against ALL available competitors (not just the first one)
                property_comparisons = []
                failed_comparisons = []
                
                for competitor in available_competitors:
                    logger.info(f"  Comparing vs {competitor}...")
                    try:
                        comparison = comparator.compare_property(property_id, competitor=competitor)
                        
                        if 'error' in comparison:
                            error_msg = comparison.get('error', 'Unknown error')
                            logger.warning(f"  ⚠️ Comparison vs {competitor} failed: {error_msg}")
                            failed_comparisons.append(competitor)
                            continue
                        
                        property_comparisons.append((comparison, competitor))
                        logger.info(f"  ✅ Comparison complete (vs {competitor})")
                    except Exception as e:
                        logger.error(f"  ❌ Exception during comparison vs {competitor}: {e}")
                        import traceback
                        traceback.print_exc()
                        failed_comparisons.append(competitor)
                
                # Warn if some comparisons failed, but continue if at least one succeeded
                if failed_comparisons:
                    logger.warning(f"  ⚠️ {len(failed_comparisons)} comparison(s) failed: {', '.join(failed_comparisons)}")
                
                if not property_comparisons:
                    # Only raise exception if ALL comparisons failed and we had competitors to compare
                    if available_competitors:
                        raise Exception(f"All competitor comparisons failed for {property_id}")
                    else:
                        logger.warning(f"  ⚠️ No competitors available for comparison")
                
                # Add all comparisons for this property
                comparisons.extend(property_comparisons)
                processed_count += 1
                
                logger.info(f"  ✅ All comparisons complete for {property_id} (vs {len(property_comparisons)} competitor(s))")
                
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
                
            except KeyboardInterrupt:
                # Handle user interruption gracefully
                logger.warning(f"\n⚠️ Processing interrupted by user for {property_id}")
                # Update status to FAILED with interruption message
                try:
                    worksheet.update_cell(sheet_row, status_col_idx, 'FAILED')
                    if last_run_col_idx:
                        worksheet.update_cell(sheet_row, last_run_col_idx, datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
                    if error_col_idx:
                        worksheet.update_cell(sheet_row, error_col_idx, 'Processing interrupted by user')
                except Exception as cleanup_err:
                    logger.error(f"Error updating status after interruption: {cleanup_err}")
                failed_count += 1
                # Re-raise to allow caller to handle
                raise
                
            except Exception as e:
                failed_count += 1
                error_msg = str(e)[:200]  # Truncate long errors
                
                # CRITICAL: Always update status to FAILED, even if there's an error
                # Use try-except to ensure we don't fail silently
                try:
                    worksheet.update_cell(sheet_row, status_col_idx, 'FAILED')
                    if last_run_col_idx:
                        worksheet.update_cell(sheet_row, last_run_col_idx, datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
                    if error_col_idx:
                        worksheet.update_cell(sheet_row, error_col_idx, error_msg)
                    logger.info(f"  ✅ Status updated to FAILED for {property_id}")
                except Exception as status_err:
                    # If we can't update status, log it but don't fail completely
                    logger.error(f"  ❌ CRITICAL: Could not update status to FAILED for {property_id}: {status_err}")
                    logger.error(f"  ⚠️ Property {property_id} may be stuck in RUNNING/SCRAPING/EXTRACTING/COMPARING state")
                    # Try one more time with a direct update
                    try:
                        sheets.find_and_update(
                            'Input_Properties',
                            search_col='Property_ID',
                            search_value=property_id,
                            update_col='Status',
                            update_value='FAILED'
                        )
                    except Exception as final_err:
                        logger.error(f"  ❌ Final attempt to update status also failed: {final_err}")
                
                logger.error(f"\n❌ {property_id} FAILED: {error_msg}")
                import traceback
                traceback.print_exc()
                
            finally:
                # CRITICAL FIX: Ensure status is never stuck in intermediate states
                # Check if processing took too long (potential stuck process)
                processing_duration = (datetime.now() - processing_start_time).total_seconds()
                max_processing_time = 3600  # 1 hour (adjust as needed)
                
                if processing_duration > max_processing_time:
                    logger.warning(
                        f"  ⚠️ {property_id} processing took {processing_duration:.0f}s (> {max_processing_time}s), "
                        f"checking if status needs cleanup"
                    )
                
                # Verify final status is in a terminal state (DONE or FAILED)
                # This is a safety check to catch any edge cases
                try:
                    current_status_cell = worksheet.cell(sheet_row, status_col_idx)
                    current_status = str(current_status_cell.value).strip().upper() if current_status_cell.value else ''
                    
                    # If status is still in an intermediate state, something went wrong
                    intermediate_states = ['SCRAPING', 'EXTRACTING', 'COMPARING', 'RUNNING', 'PROCESSING']
                    if current_status in intermediate_states:
                        logger.warning(
                            f"  ⚠️ {property_id} is still in intermediate state '{current_status}' after processing. "
                            f"Attempting to set to FAILED as safety measure."
                        )
                        try:
                            worksheet.update_cell(sheet_row, status_col_idx, 'FAILED')
                            if error_col_idx:
                                existing_error = worksheet.cell(sheet_row, error_col_idx).value or ''
                                if 'Processing incomplete' not in str(existing_error):
                                    worksheet.update_cell(
                                        sheet_row, 
                                        error_col_idx, 
                                        f"{existing_error}; Processing incomplete - status cleanup triggered".strip('; ')
                                    )
                        except Exception as cleanup_err:
                            logger.error(f"  ❌ Could not clean up stuck status: {cleanup_err}")
                except Exception as verify_err:
                    # If we can't verify status, log it but don't fail
                    logger.warning(f"  ⚠️ Could not verify final status for {property_id}: {verify_err}")
        
        # Write all successful comparisons to results sheet (grouped by competitor)
        if comparisons:
            comparator = V0PropertyComparison()
            # Group comparisons by competitor
            by_competitor = {}
            for comparison, comp_name in comparisons:
                comp_key = comp_name.lower()
                if comp_key not in by_competitor:
                    by_competitor[comp_key] = []
                by_competitor[comp_key].append(comparison)
            
            # Write separate sheet for each competitor
            for comp_key, comp_comparisons in by_competitor.items():
                comparator.write_comparison_to_sheets(comp_comparisons, property_links, competitor=comp_key)
        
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
        # Outer exception handler for any unexpected errors
        logger.error(f"Fatal error in process_pending_properties: {e}")
        import traceback
        traceback.print_exc()
        return {
            "processed": processed_count if 'processed_count' in locals() else 0,
            "failed": failed_count if 'failed_count' in locals() else 0,
            "error": str(e),
            "message": f"Fatal error: {str(e)}"
        }


def cleanup_stuck_properties(max_age_hours: int = 2) -> Dict[str, Any]:
    """
    Clean up properties that are stuck in intermediate states (SCRAPING, EXTRACTING, COMPARING, RUNNING).
    
    This function detects properties that have been in non-terminal states for too long
    and marks them as FAILED with an appropriate error message.
    
    Useful for recovering from crashes or stuck processes.
    
    Args:
        max_age_hours: Maximum age in hours before a property is considered stuck (default: 2)
        
    Returns:
        Dict with cleanup statistics
    """
    from src.sheets_manager import SheetsManager
    from datetime import timedelta
    
    logger.info("="*60)
    logger.info("CLEANUP: Checking for stuck properties")
    logger.info("="*60)
    
    try:
        sheets = SheetsManager()
        input_df = sheets.read_sheet('Input_Properties')
        
        if len(input_df) == 0:
            logger.info("No properties found")
            return {"checked": 0, "cleaned": 0, "message": "No properties to check"}
        
        # Check required columns
        required_cols = ['Property_ID', 'Status']
        missing_cols = [col for col in required_cols if col not in input_df.columns]
        if missing_cols:
            logger.error(f"Missing required columns: {missing_cols}")
            return {"checked": 0, "cleaned": 0, "error": f"Missing columns: {missing_cols}"}
        
        # Get worksheet for updates
        worksheet = sheets.workbook.worksheet('Input_Properties')
        headers = worksheet.row_values(1)
        status_col_idx = headers.index('Status') + 1
        error_col_idx = None
        last_run_col_idx = None
        
        if 'error_message' in headers:
            error_col_idx = headers.index('error_message') + 1
        if 'last_run_at' in headers:
            last_run_col_idx = headers.index('last_run_at') + 1
        
        # Intermediate states that should be terminal
        intermediate_states = ['SCRAPING', 'EXTRACTING', 'COMPARING', 'RUNNING', 'PROCESSING']
        terminal_states = ['DONE', 'FAILED', 'PENDING']
        
        # Check each property
        cleaned_count = 0
        checked_count = 0
        cutoff_time = datetime.now() - timedelta(hours=max_age_hours)
        
        for idx, row in input_df.iterrows():
            property_id = row['Property_ID']
            status = str(row.get('Status', '')).strip().upper()
            last_run = row.get('last_run_at', '')
            
            checked_count += 1
            
            # Skip if already in terminal state
            if status in terminal_states:
                continue
            
            # Check if in intermediate state
            if status in intermediate_states:
                # Try to parse last_run_at to determine age
                is_stuck = False
                stuck_reason = f"Stuck in {status} state"
                
                if last_run:
                    try:
                        # Try to parse various date formats
                        last_run_dt = None
                        for fmt in ['%Y-%m-%d %H:%M:%S', '%Y-%m-%dT%H:%M:%S', '%Y-%m-%d']:
                            try:
                                last_run_dt = datetime.strptime(str(last_run), fmt)
                                break
                            except ValueError:
                                continue
                        
                        if last_run_dt and last_run_dt < cutoff_time:
                            is_stuck = True
                            stuck_reason = f"Stuck in {status} state since {last_run} (> {max_age_hours}h ago)"
                    except Exception as e:
                        logger.debug(f"Could not parse last_run_at for {property_id}: {e}")
                        # If we can't parse, assume it's stuck if status is intermediate
                        is_stuck = True
                else:
                    # No last_run_at timestamp, assume stuck if in intermediate state
                    is_stuck = True
                
                if is_stuck:
                    sheet_row = idx + 2
                    logger.warning(f"  ⚠️ Cleaning up stuck property: {property_id} ({stuck_reason})")
                    
                    try:
                        worksheet.update_cell(sheet_row, status_col_idx, 'FAILED')
                        if error_col_idx:
                            worksheet.update_cell(sheet_row, error_col_idx, stuck_reason)
                        if last_run_col_idx:
                            worksheet.update_cell(sheet_row, last_run_col_idx, datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
                        cleaned_count += 1
                        logger.info(f"  ✅ Cleaned up {property_id}")
                    except Exception as e:
                        logger.error(f"  ❌ Could not clean up {property_id}: {e}")
        
        logger.info("="*60)
        logger.info(f"✅ CLEANUP COMPLETE")
        logger.info(f"Checked: {checked_count} properties")
        logger.info(f"Cleaned: {cleaned_count} stuck properties")
        logger.info("="*60)
        
        return {
            "checked": checked_count,
            "cleaned": cleaned_count,
            "message": f"Checked {checked_count} properties, cleaned {cleaned_count} stuck properties"
        }
        
    except Exception as e:
        logger.error(f"Error during cleanup: {e}")
        import traceback
        traceback.print_exc()
        return {"checked": 0, "cleaned": 0, "error": str(e)}
        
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
    print("V0 PROPERTY COMPARISON TOOL (Multi-Competitor)")
    print("="*80)
    print("\nCompare Amber against all available competitors")
    print("="*80 + "\n")
    
    comparator = V0PropertyComparison()
    
    if len(sys.argv) > 1:
        # Compare specific property (optionally specify competitor)
        property_id = sys.argv[1]
        competitor = sys.argv[2] if len(sys.argv) > 2 else 'uhomes'
        report = comparator.generate_report(property_id)
        print(report)
    else:
        # Compare all properties against all competitors and write to Sheets
        print("\nComparing all properties against all competitors and writing to Sheets...")
        all_comparisons = comparator.compare_all_properties(write_to_sheets=True)
        
        print("\n" + "="*80)
        print("COMPARISON SUMMARY")
        print("="*80)
        
        if all_comparisons:
            total_properties = sum(len(comps) for comps in all_comparisons.values())
            print(f"\n✅ Total comparisons: {total_properties}")
            
            for competitor, comparisons in all_comparisons.items():
                print(f"\n📊 {competitor}: {len(comparisons)} properties → 'V0_Amber_vs_{competitor.replace('_', '').title()}' sheet")
                
                # Show summary per competitor
                total_improvement_areas = sum(
                    sum(section.get('competitor_better_count', 0) or section.get('uhomes_better_count', 0) 
                        for section in comp.get('sections', {}).values())
                    for comp in comparisons
                )
                print(f"   Total improvement areas: {total_improvement_areas}")
        else:
            print("\n⚠️ No comparisons completed")

        # Legacy summary for backward compatibility
        comparisons = []
        for comps in all_comparisons.values():
            comparisons.extend(comps)
        
        if comparisons:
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

