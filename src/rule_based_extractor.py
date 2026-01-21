"""
Rule-Based Data Extractor
Extracts counts and structured data from JSON/markdown WITHOUT AI
Used for accurate counting before semantic AI analysis
"""

import json
import re
import requests
from typing import Dict, Any, Optional, List
from src.utils.logger import setup_logger


def _build_empty_policies() -> Dict[str, Dict[str, Dict[str, Optional[str]]]]:
    """
    Build an empty Policies_JSON structure with all known flags set to present=False.
    This is a backend structure – Sheets will only see aggregated counts/diffs.
    """
    def _flags(keys: List[str]) -> Dict[str, Dict[str, Optional[str]]]:
        return {key: {'present': False, 'details': None} for key in keys}

    cancellation_keys = [
        'no_visa_no_pay',
        'no_place_no_pay',
        'cooling_off_period',
        'course_cancelled',
        'covid_19_policy',
        'deferring_studies',
        'early_termination',
        'extenuating_circumstances',
        'replacement_tenant_found',
        'travel_restrictions',
        'university_intake_delayed',
        'cancellation_others',
        'refund_guarantees_time_limit',
    ]

    payment_keys = [
        'booking_deposit',
        'guarantor_requirement',
        'payment_instalment_plan',
        'mode_of_payment',
        'security_deposit',
        'advance_rent',
    ]

    other_fee_keys = [
        'gym_fees',
        'amenities_fees',
        'application_fee',
        'pet_fee',
        'lease_guarantee_service_fee',
        'utility_package_fee',
        'administration_fee',
        'renters_insurance',
        'premium_fee',
        'parking_fee',
        'utility_new_account_fee',
        'other_fees',
        'double_occupancy_fee',
        'pet_rent',
    ]

    house_rule_keys = [
        'subletting_policy',
        'pet_policy',
        'renewal_policy',
        'early_move_in_policy',
        'refund_policy',
        'room_assignment_policy',
        'room_change_policy',
        'termination_policy',
        'smoking_policy',
        'check_in_guide',
        'check_out_guide',
        'double_occupancy_policy',
    ]

    return {
        'cancellation_policies': _flags(cancellation_keys),
        'payment_policies': _flags(payment_keys),
        'other_fees': _flags(other_fee_keys),
        'house_rules': _flags(house_rule_keys),
    }


def _set_policy_flag(policies: Dict[str, Any], section: str, key: str, 
                     details: Optional[str] = None,
                     confidence: Optional[float] = None,
                     source: Optional[str] = None):
    """
    Safely set a policy flag to present=True with optional details, confidence, and source.
    
    Args:
        policies: Policies dict
        section: Section name (payment_policies, cancellation_policies, etc.)
        key: Policy key
        details: Policy details text
        confidence: Confidence score (0.0-1.0)
        source: Detection source ('tag', 'structured', 'keyword', 'ai')
    """
    section_dict = policies.get(section)
    if not isinstance(section_dict, dict):
        return
    flag = section_dict.get(key)
    if not isinstance(flag, dict):
        return
    flag['present'] = True
    # Keep details short to avoid sheet size issues when embedded in Content_JSON
    if details:
        flag['details'] = details[:600]
    # Add confidence and source if provided
    if confidence is not None:
        flag['confidence'] = round(confidence, 2)
    if source:
        flag['source'] = source


def _find_sentence(text: str, keyword: str) -> str:
    """
    Best-effort: return the first sentence in `text` that contains `keyword`.
    Used only for human-readable details; robustness is not critical.
    """
    if not text:
        return ""
    lowered = text.lower()
    idx = lowered.find(keyword.lower())
    if idx == -1:
        return ""
    # Rough sentence boundary: extend to nearest preceding / following period or newline.
    start = text.rfind('.', 0, idx)
    start_nl = text.rfind('\n', 0, idx)
    if start_nl > start:
        start = start_nl
    start = 0 if start == -1 else start + 1

    end_dot = text.find('.', idx)
    end_nl = text.find('\n', idx)
    candidates = [p for p in [end_dot, end_nl] if p != -1]
    end = max(len(text), idx + 1) if not candidates else min(candidates) + 1
    snippet = text[start:end].strip()
    return snippet or text[max(0, idx - 40): idx + 160]


class RuleBasedExtractor:
    """
    Extracts structured data using rule-based methods (no AI)
    Provides accurate counts for scoring and comparison
    
    Now uses unified policy detection with confidence scores
    """
    
    def __init__(self):
        self.logger = setup_logger(self.__class__.__name__)
        # Initialize unified policy detector
        try:
            from src.utils.policy_detector import UnifiedPolicyDetector
            self.policy_detector = UnifiedPolicyDetector()
            self.use_unified_detector = True
        except ImportError:
            self.logger.warning("Unified policy detector not available, using legacy detection")
            self.policy_detector = None
            self.use_unified_detector = False
    
    def calculate_policy_confidence(self, policies: Dict[str, Any], platform: str, api_data: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Calculate confidence score for rule-based policy extraction
        
        Returns:
            Dict with:
            - overall_confidence: float (0.0-1.0)
            - low_confidence_reasons: List[str]
            - section_confidences: Dict[str, float]
            - needs_ai_validation: bool
        """
        if not policies or not isinstance(policies, dict):
            return {
                'overall_confidence': 0.0,
                'low_confidence_reasons': ['No policies dict found'],
                'section_confidences': {},
                'needs_ai_validation': True
            }
        
        section_confidences = {}
        low_confidence_reasons = []
        
        # Expected minimum counts per section (platform-specific)
        expected_minimums = {
            'amber': {
                'payment_policies': 3,
                'cancellation_policies': 3,
                'other_fees': 1,
                'house_rules': 5
            },
            'uhomes': {
                'payment_policies': 2,
                'cancellation_policies': 4,
                'other_fees': 2,
                'house_rules': 8
            },
            'universityliving': {
                'payment_policies': 2,
                'cancellation_policies': 2,
                'other_fees': 1,
                'house_rules': 3
            },
            'apartments': {
                'payment_policies': 1,
                'cancellation_policies': 1,
                'other_fees': 2,
                'house_rules': 3
            }
        }
        
        platform_key = platform.lower() if platform else 'amber'
        expected = expected_minimums.get(platform_key, expected_minimums['amber'])
        
        # Check each policy section
        for section_name in ['payment_policies', 'cancellation_policies', 'other_fees', 'house_rules']:
            section = policies.get(section_name, {})
            if not isinstance(section, dict):
                section_confidences[section_name] = 0.0
                low_confidence_reasons.append(f"{section_name}: Invalid structure")
                continue
            
            # Count policies with present=True
            present_count = sum(
                1 for v in section.values()
                if isinstance(v, dict) and v.get('present') is True
            )
            
            expected_min = expected.get(section_name, 1)
            
            # FIXED: Ensure expected_min is never 0 to prevent edge cases
            if expected_min <= 0:
                expected_min = 1
                self.logger.warning(f"  ⚠️ Expected minimum for {section_name} was 0 or negative, defaulting to 1")
            
            # Calculate confidence: higher if we found more policies
            if expected_min > 0 and present_count >= expected_min:
                confidence = 0.9  # High confidence
            elif expected_min > 0 and present_count >= expected_min * 0.5:
                confidence = 0.6  # Medium confidence
            elif present_count > 0:
                confidence = 0.3  # Low confidence
            else:
                confidence = 0.1  # Very low confidence
            
            section_confidences[section_name] = confidence
            
            # Flag low confidence
            if present_count < expected_min:
                low_confidence_reasons.append(
                    f"{section_name}: Found {present_count}, expected at least {expected_min}"
                )
        
        # Overall confidence (average of sections, weighted by importance)
        weights = {
            'payment_policies': 0.25,
            'cancellation_policies': 0.25,
            'other_fees': 0.20,
            'house_rules': 0.30
        }
        
        overall_confidence = sum(
            section_confidences.get(section, 0.0) * weights.get(section, 0.25)
            for section in section_confidences.keys()
        )
        
        # Check for unusual patterns that might indicate missing data
        if api_data:
            # Check if we have substantial text but low policy counts
            text_fields = []
            if platform == 'amber':
                descriptions = api_data.get('data', {}).get('description', [])
                text_fields = [d.get('value', '') + ' ' + d.get('short_text', '') for d in descriptions]
            elif platform == 'uhomes':
                rules = api_data.get('rules', [])
                text_fields = [str(r.get('policy_text', '')) for r in rules]
            elif platform == 'universityliving':
                description = api_data.get('description', '')
                text_fields = [description] if description else []
            elif platform == 'apartments':
                # Some scraped apartments data may not include fees_and_policy; guard against None
                fees_obj = api_data.get('fees_and_policy') if isinstance(api_data, dict) else {}
                if isinstance(fees_obj, dict):
                    fees_text = str(fees_obj.get('pet_policy', ''))
                else:
                    fees_text = ''
                text_fields = [fees_text] if fees_text else []
            
            total_text_length = sum(len(t) for t in text_fields)
            if total_text_length > 2000 and overall_confidence < 0.5:
                low_confidence_reasons.append(
                    f"Substantial text found ({total_text_length} chars) but low policy counts - may have missed policies"
                )
                overall_confidence = min(overall_confidence, 0.4)  # Lower confidence
        
        # Determine if AI validation is needed
        needs_ai_validation = (
            overall_confidence < 0.6 or  # Low overall confidence
            len(low_confidence_reasons) >= 2 or  # Multiple issues
            any(conf < 0.4 for conf in section_confidences.values())  # Any section very low
        )
        
        return {
            'overall_confidence': round(overall_confidence, 2),
            'low_confidence_reasons': low_confidence_reasons,
            'section_confidences': section_confidences,
            'needs_ai_validation': needs_ai_validation
        }
    
    def fetch_all_ul_rooms(self, property_slug: str) -> List[Dict[str, Any]]:
        """
        Fetch ALL rooms from University Living API
        
        Args:
            property_slug: Property slug from URL (e.g., 'chapter-spitalfields')
            
        Returns:
            List of all room dictionaries with tenancies
        """
        api_url = f"https://api-prod.universityliving.com/v1/properties/{property_slug}/all-rooms"
        
        # Use rotating user agent
        from src.utils.user_agent_rotator import get_random_user_agent
        headers = {
            'User-Agent': get_random_user_agent(),
            'Accept': 'application/json',
            'Referer': 'https://www.universityliving.com/',
        }
        
        try:
            self.logger.info(f"Fetching all rooms from UL API: {api_url}")
            response = requests.get(api_url, headers=headers, timeout=30)
            
            if response.status_code == 200:
                data = response.json()
                if isinstance(data, list):
                    self.logger.info(f"✅ Fetched {len(data)} rooms from UL API")
                    return data
                elif isinstance(data, dict) and 'rooms' in data:
                    self.logger.info(f"✅ Fetched {len(data['rooms'])} rooms from UL API")
                    return data['rooms']
            else:
                self.logger.warning(f"UL rooms API returned {response.status_code}")
                
        except Exception as e:
            self.logger.warning(f"Failed to fetch UL rooms: {e}")
        
        return []
    
    def extract_from_api_data(self, 
                             api_data: Optional[Dict[str, Any]], 
                             platform: str,
                             structured_data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Extract structured counts from API JSON data
        
        Args:
            api_data: Raw API JSON response
            platform: 'amber' or 'uhomes'
            
        Returns:
            Dictionary with rule-based extracted counts and data
        """
        extracted = {
            'source': 'api',
            'has_api_data': api_data is not None
        }
        
        if not api_data:
            return extracted
        
        if platform == 'amber':
            extracted.update(self._extract_amber_api(api_data, structured_data))
        elif platform == 'uhomes':
            extracted.update(self._extract_uhomes_api(api_data))
        elif platform == 'universityliving':
            extracted.update(self._extract_universityliving_api(api_data))
        elif platform == 'apartments':
            extracted.update(self._extract_apartments_api(api_data))
        
        return extracted
    
    def _extract_apartments_api(self, api_data: Dict[str, Any]) -> Dict[str, Any]:
        """Extract data from Apartments.com scraper output"""
        extracted = {}
        
        # Images
        photos = api_data.get('photos', [])
        if isinstance(photos, list):
            extracted['images'] = photos
            extracted['image_urls'] = photos
            extracted['image_count'] = len(photos)
        else:
            # Fallback to image_count if photos list not available
            extracted['image_count'] = api_data.get('image_count', 0)
            extracted['images'] = []
            extracted['image_urls'] = []
        
        # Videos
        extracted['video_count'] = api_data.get('video_count', 0)
        extracted['videos'] = []
        extracted['has_video_tour'] = extracted['video_count'] > 0
        
        # Virtual Tours
        virtual_tours_data = api_data.get('virtual_tours', {})
        if isinstance(virtual_tours_data, dict):
            extracted['virtual_tour_count'] = virtual_tours_data.get('count', 0)
            extracted['virtual_tours'] = virtual_tours_data.get('links', [])
        else:
            extracted['virtual_tour_count'] = api_data.get('virtual_tour_count', 0)
            extracted['virtual_tours'] = []
        extracted['has_360_tour'] = extracted['virtual_tour_count'] > 0
        extracted['has_3d_tour'] = False  # Can be enhanced later
        
        # Amenities
        amenities_data = api_data.get('amenities', {})
        if isinstance(amenities_data, dict):
            all_amenities = []
            community = amenities_data.get('community', [])
            apartment = amenities_data.get('apartment', [])
            highlights = amenities_data.get('highlights', [])
            
            if isinstance(community, list):
                all_amenities.extend([str(a) for a in community if a])
            if isinstance(apartment, list):
                all_amenities.extend([str(a) for a in apartment if a])
            if isinstance(highlights, list):
                all_amenities.extend([str(a) for a in highlights if a])
            
            extracted['amenities'] = all_amenities
            extracted['amenity_count'] = len(all_amenities)
        else:
            extracted['amenities'] = []
            extracted['amenity_count'] = api_data.get('amenities_count', 0)
        
        # FAQs
        faqs = api_data.get('frequently_asked_questions', [])
        if isinstance(faqs, list):
            extracted['faqs'] = faqs
            extracted['faq_count'] = len(faqs)
        else:
            extracted['faqs'] = []
            extracted['faq_count'] = api_data.get('faq_count', 0)
        
        # Room Types / Floor Plans
        floor_plans = api_data.get('floor_plans', [])
        if isinstance(floor_plans, list):
            extracted['room_types'] = floor_plans
            extracted['room_type_count'] = len(floor_plans)
        else:
            extracted['room_types'] = []
            extracted['room_type_count'] = api_data.get('room_type_count', 0)
        
        # Available Units / Tenancies
        available_units = api_data.get('available_units', [])
        if isinstance(available_units, list):
            extracted['tenancies'] = available_units
            extracted['tenancy_count'] = len(available_units)
        else:
            extracted['tenancies'] = []
            extracted['tenancy_count'] = api_data.get('tenancy_count', 0)
        
        # Reviews
        reviews_data = api_data.get('total_renter_reviews', {})
        if isinstance(reviews_data, dict):
            extracted['review_count'] = reviews_data.get('total_reviews', 0)
            extracted['avg_score'] = reviews_data.get('average_rating')
        else:
            extracted['review_count'] = 0
            extracted['avg_score'] = None
        extracted['has_reviews'] = extracted['review_count'] > 0
        
        # Description / About Property
        description = api_data.get('description', '')
        if description:
            extracted['about_property'] = description
            extracted['about_word_count'] = len(description.split())
        else:
            extracted['about_property'] = ''
            extracted['about_word_count'] = 0
        
        # Offers
        offers = api_data.get('offers', [])
        if isinstance(offers, list):
            extracted['offers'] = offers
            extracted['offer_count'] = len(offers)
        else:
            extracted['offers'] = []
            extracted['offer_count'] = 0
        
        # Links (not typically available in apartments.com data)
        extracted['links'] = []
        extracted['link_count'] = 0
        
        # Hero features
        extracted['has_map'] = False  # Can be enhanced if map data is available
        extracted['has_price_display'] = bool(api_data.get('pricing'))
        
        # ---------------------------------------------------------------------
        # Policies_JSON for Apartments.com
        # ---------------------------------------------------------------------
        try:
            policies = _build_empty_policies()
            
            # Extract fees and pet policy from scraper output
            # Check multiple possible locations for the data
            fees = api_data.get('fees', []) or []
            fees_and_policy = api_data.get('fees_and_policy', {}) or {}
            pet_policy = api_data.get('pet_policy') or fees_and_policy.get('pet_policy')
            fees_list = fees_and_policy.get('fees', []) or fees
            
            # Also check if fees is a dict with nested structure
            if isinstance(fees, dict):
                fees_list = fees.get('list', []) or fees.get('items', []) or []
            
            # IMPORTANT: Only use fees_and_policy section (NOT description)
            # Do NOT search in description - it's not a policy section
            # If fees_list is empty, that means there are no fees in the Fees and Policies section
            
            # Build combined text for policy extraction from fees_and_policy section ONLY
            combined_text_parts = []
            if pet_policy:
                combined_text_parts.append(str(pet_policy))
            if fees_list:
                combined_text_parts.extend([str(f) for f in fees_list if f])
            combined_text = "\n".join(combined_text_parts)
            combined_lower = combined_text.lower()
            
            # Other Fees - extract from fees list and fees_and_policy structure
            # Check if fees_and_policy has structured data
            if isinstance(fees_and_policy, dict):
                pets_data = fees_and_policy.get('pets', {})
                if isinstance(pets_data, dict):
                    # Extract pet rent and pet fee
                    for pet_type, pet_info in pets_data.items():
                        if isinstance(pet_info, dict):
                            pet_rent = pet_info.get('rent') or pet_info.get('monthly_rent')
                            pet_fee = pet_info.get('fee') or pet_info.get('one_time_fee')
                            if pet_rent:
                                _set_policy_flag(policies, 'other_fees', 'pet_rent', f"{pet_type.title()} Rent: {pet_rent}")
                            if pet_fee:
                                _set_policy_flag(policies, 'other_fees', 'pet_fee', f"{pet_type.title()} Fee: {pet_fee}")
            
            # Also check fees list and pet_policy for text-based extraction
            # Combine all fee-related text for comprehensive checking
            all_fee_text = " ".join([str(f) for f in fees_list if f])
            if pet_policy:
                all_fee_text += " " + str(pet_policy)
            all_fee_lower = all_fee_text.lower()
            
            # Pet rent - look for "$X / mo" or "$X/month" or "Dog Rent" or "Cat Rent" patterns
            # Also check for patterns like "Dog Rent $25 / mo" or "$25 / mo" in pet policy context
            pet_rent_patterns = [
                r'(?:dog|cat|pet)\s+rent[:\s]+(\$?\d+)\s*/\s*(?:mo|month)',
                r'rent[:\s]+(\$?\d+)\s*/\s*(?:mo|month).*?(?:dog|cat|pet)',
                r'(\$?\d+)\s*/\s*mo.*?(?:dog|cat|pet)',
                r'(\$?\d+)\s*/\s*month.*?(?:dog|cat|pet)',
                r'(?:dog|cat)\s+rent[:\s]+(\$?\d+)',  # Without /mo
            ]
            for pattern in pet_rent_patterns:
                pet_rent_match = re.search(pattern, all_fee_lower, re.IGNORECASE)
                if pet_rent_match:
                    amount = pet_rent_match.group(1)
                    _set_policy_flag(policies, 'other_fees', 'pet_rent', f"Pet Rent: {amount}/month")
                    break
            
            # Pet fee - look for "$X" one-time fee or "one-time pet fee"
            # Also check for "$400" mentioned with "one-time" and "pet" in context
            pet_fee_patterns = [
                r'(?:one-time|one time)\s+pet\s+fee[:\s]+(\$?\d+)',
                r'pet\s+fee[:\s]+(\$?\d+).*?(?:one-time|one time)',
                r'fee[:\s]+(\$?\d+).*?(?:dog|cat|pet).*?(?:one-time|one time)',
                r'(\$?\d+).*?(?:one-time|one time).*?(?:pet|dog|cat).*?fee',
                r'(\$?\d+).*?pet.*?fee.*?(?:one-time|one time)',
            ]
            for pattern in pet_fee_patterns:
                pet_fee_match = re.search(pattern, all_fee_lower, re.IGNORECASE)
                if pet_fee_match:
                    amount = pet_fee_match.group(1)
                    _set_policy_flag(policies, 'other_fees', 'pet_fee', f"Pet Fee: {amount} one-time")
                    break
            
            # Check individual fee items
            for fee_text in fees_list:
                if not fee_text:
                    continue
                fee_lower = str(fee_text).lower()
                
                if 'application' in fee_lower and 'pet' not in fee_lower:
                    _set_policy_flag(policies, 'other_fees', 'application_fee', str(fee_text))
                if 'parking' in fee_lower:
                    _set_policy_flag(policies, 'other_fees', 'parking_fee', str(fee_text))
                if 'gym' in fee_lower:
                    _set_policy_flag(policies, 'other_fees', 'gym_fees', str(fee_text))
                if 'utility' in fee_lower:
                    _set_policy_flag(policies, 'other_fees', 'utility_package_fee', str(fee_text))
                if 'admin' in fee_lower or 'administration' in fee_lower:
                    _set_policy_flag(policies, 'other_fees', 'administration_fee', str(fee_text))
            
            # House Rules - extract ONLY from fees_and_policy section (NOT from description)
            # IMPORTANT: Do NOT search in description - it's not a policy section
            # Build house rules text from fees_and_policy section ONLY
            house_rules_text_parts = []
            if pet_policy:
                house_rules_text_parts.append(str(pet_policy))
            if fees_list:
                house_rules_text_parts.extend([str(f) for f in fees_list if f])
            house_rules_text = " ".join(house_rules_text_parts)
            house_rules_lower = house_rules_text.lower()
            
            # Pet policy - check ONLY in fees_and_policy section (pet_policy and fees_list)
            if pet_policy:
                pet_lower = str(pet_policy).lower()
                if 'pet' in pet_lower or 'dog' in pet_lower or 'cat' in pet_lower:
                    # Extract pet restrictions (e.g., "Dogs are only allowed in Tower 4")
                    pet_details = str(pet_policy)
                    _set_policy_flag(policies, 'house_rules', 'pet_policy', pet_details)
            
            # Also check fees_and_policy for pet information
            if isinstance(fees_and_policy, dict):
                pets_data = fees_and_policy.get('pets', {})
                if pets_data:
                    pet_info_parts = []
                    for pet_type, pet_info in pets_data.items():
                        if isinstance(pet_info, dict):
                            restrictions = pet_info.get('restrictions', '')
                            comments = pet_info.get('comments', '')
                            if restrictions or comments:
                                pet_info_parts.append(f"{pet_type.title()}: {restrictions} {comments}")
                    if pet_info_parts:
                        _set_policy_flag(policies, 'house_rules', 'pet_policy', ' '.join(pet_info_parts))
            
            # Also check fees list for pet policy mentions
            for fee_text in fees_list:
                if fee_text and ('dog' in str(fee_text).lower() or 'cat' in str(fee_text).lower() or 'pet' in str(fee_text).lower()):
                    if 'only allowed' in str(fee_text).lower() or 'tower' in str(fee_text).lower() or 'restriction' in str(fee_text).lower():
                        _set_policy_flag(policies, 'house_rules', 'pet_policy', str(fee_text))
            
            # Check fees_and_policy section ONLY for other house rules (NOT description)
            if 'no smoking' in house_rules_lower or ('smoking' in house_rules_lower and ('prohibited' in house_rules_lower or 'not allowed' in house_rules_lower)):
                _set_policy_flag(policies, 'house_rules', 'smoking_policy', _find_sentence(house_rules_text, 'smoking'))
            if 'sublett' in house_rules_lower:
                _set_policy_flag(policies, 'house_rules', 'subletting_policy', _find_sentence(house_rules_text, 'sublett'))
            
            # Payment policies - Apartments.com typically doesn't expose these in detail
            # IMPORTANT: Only check fees_and_policy section (NOT description)
            # If deposit is mentioned in fees_and_policy section, extract it
            if 'deposit' in combined_lower:
                deposit_text = _find_sentence(combined_text, 'deposit')
                if deposit_text:
                    _set_policy_flag(policies, 'payment_policies', 'security_deposit', deposit_text)
            
            extracted['policies'] = policies
        except Exception as e:
            # CRITICAL: Always set empty policies dict to prevent downstream errors
            self.logger.error(f"Failed to build Apartments.com policies JSON: {e}")
            self.logger.warning("Setting empty policies structure to prevent downstream errors")
            extracted['policies'] = _build_empty_policies()
        
        return extracted
    
    def extract_from_markdown(self, markdown: str) -> Dict[str, Any]:
        """
        Extract counts from markdown using regex/pattern matching
        
        Args:
            markdown: Markdown content
            
        Returns:
            Dictionary with rule-based extracted counts
        """
        extracted = {
            'source': 'markdown',
            'word_count': len(markdown.split()) if markdown else 0,
            'char_count': len(markdown) if markdown else 0
        }
        
        # Extract images (markdown image syntax: ![alt](url))
        image_pattern = r'!\[.*?\]\((.*?)\)'
        image_matches = re.findall(image_pattern, markdown)
        extracted['images'] = image_matches  # Store URLs for deduplication
        extracted['image_count_markdown'] = len(image_matches)
        
        # Extract links (markdown link syntax: [text](url))
        link_pattern = r'\[.*?\]\((https?://.*?)\)'
        link_matches = re.findall(link_pattern, markdown)
        extracted['links'] = link_matches  # Store URLs for deduplication
        extracted['link_count_markdown'] = len(link_matches)
        
        # Count headings (markdown headings: # ## ###)
        heading_pattern = r'^#{1,6}\s+'
        headings = re.findall(heading_pattern, markdown, re.MULTILINE)
        extracted['heading_count'] = len(headings)
        
        return extracted
    
    def extract_section_data(self,
                            section_name: str,
                            api_data: Optional[Dict[str, Any]],
                            markdown: str,
                            platform: str) -> Dict[str, Any]:
        """
        Extract section-specific data using rule-based methods
        
        Args:
            section_name: Name of the section
            api_data: API JSON data
            markdown: Markdown content
            platform: 'amber' or 'uhomes'
            
        Returns:
            Dictionary with rule-based extracted data for this section
        """
        section_data = {
            'section_name': section_name,
            'rule_based_counts': {}
        }
        
        # Extract from API data first (most accurate)
        if api_data:
            api_extracted = self._extract_section_from_api(section_name, api_data, platform)
            section_data['rule_based_counts'].update(api_extracted)
        
        # Extract from markdown as supplement
        markdown_extracted = self._extract_section_from_markdown(section_name, markdown)
        section_data['rule_based_counts'].update(markdown_extracted)
        
        return section_data
    
    def _extract_amber_api(self, api_data: Dict[str, Any], structured_data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Extract data from Amber API response"""
        extracted = {}
        
        data = api_data.get('data', {})
        meta = data.get('meta', {})
        
        # Images
        images = data.get('images', [])
        extracted['images'] = images if isinstance(images, list) else []
        extracted['image_count'] = len(extracted['images'])
        # Extract image URLs from all possible fields
        image_urls = []
        for img in extracted['images']:
            url = img.get('url') or img.get('path') or img.get('base_path', '')
            if url:
                image_urls.append(url)
        extracted['image_urls'] = image_urls
        
        # Videos
        videos = data.get('videos', [])
        if isinstance(videos, list):
            extracted['videos'] = videos
            extracted['video_count'] = len(videos)
            extracted['video_urls'] = [v.get('path', '') for v in videos if v.get('path')]
            extracted['video_types'] = list(set([v.get('type', '') for v in videos if v.get('type')]))
            extracted['has_video_tour'] = len(videos) > 0
            extracted['total_videos_count'] = meta.get('total_videos_count', len(videos))
        else:
            extracted['videos'] = []
            extracted['video_count'] = 0
            extracted['has_video_tour'] = False
        
        # Virtual Tours (360°/3D)
        virtual_views = data.get('virtual_views', [])
        if isinstance(virtual_views, list):
            extracted['virtual_tours'] = virtual_views
            extracted['virtual_tour_count'] = len(virtual_views)
            extracted['virtual_tour_urls'] = [vt.get('id', '') for vt in virtual_views if vt.get('id')]
            extracted['has_360_tour'] = any('virtual' in vt.get('type', '').lower() or '360' in vt.get('type', '').lower() or 'vr' in vt.get('type', '').lower() for vt in virtual_views)
            extracted['has_3d_tour'] = any('3d' in vt.get('type', '').lower() or '3-d' in vt.get('type', '').lower() for vt in virtual_views)
            extracted['total_virtual_views_count'] = meta.get('total_virtual_views_count', len(virtual_views))
        else:
            extracted['virtual_tours'] = []
            extracted['virtual_tour_count'] = 0
            extracted['has_360_tour'] = False
            extracted['has_3d_tour'] = False
        
        # Hero Section Features
        extracted['has_map'] = meta.get('is_map_view_enabled', False)
        extracted['has_map_toggle'] = meta.get('is_map_view_enabled', False)  # Assume toggle if map exists
        extracted['has_price_display'] = bool(data.get('pricing', {}))
        
        # Links (extract from description HTML)
        import re
        from html.parser import HTMLParser
        
        class LinkExtractor(HTMLParser):
            def __init__(self):
                super().__init__()
                self.links = []
            def handle_starttag(self, tag, attrs):
                if tag == 'a':
                    for attr_name, attr_value in attrs:
                        if attr_name == 'href' and attr_value:
                            self.links.append(attr_value)
        
        descriptions = data.get('description', [])
        all_links = []
        for desc in descriptions:
            desc_value = desc.get('value', '')
            if desc_value:
                extractor = LinkExtractor()
                try:
                    extractor.feed(desc_value)
                    all_links.extend(extractor.links)
                except:
                    pass
        extracted['links'] = list(set(all_links))
        extracted['link_count'] = len(extracted['links'])
        
        # Features/Amenities
        features = data.get('features', [])
        if isinstance(features, list):
            amenities = []
            amenity_categories = {}
            for feature_group in features:
                group_name = feature_group.get('name', 'Uncategorized')
                group_values = feature_group.get('values', [])
                if isinstance(group_values, list):
                    group_amenities = [v.get('name', '') for v in group_values if v.get('name')]
                    amenities.extend(group_amenities)
                    if group_amenities:
                        amenity_categories[group_name] = group_amenities
            
            extracted['amenities'] = amenities
            extracted['amenity_count'] = len(amenities)
            extracted['amenity_categories'] = amenity_categories
            extracted['amenity_category_count'] = len(amenity_categories)
        
        # FAQs
        faqs = data.get('faqs', [])
        if isinstance(faqs, list):
            extracted['faqs'] = faqs
            extracted['faq_count'] = len(faqs)
            extracted['faq_questions'] = [f.get('question', '') for f in faqs if f.get('question')]
            extracted['faq_topics'] = list(set([f.get('category', 'General') for f in faqs if f.get('category')]))
        
        # Room Types
        room_types = data.get('room_types', [])
        if isinstance(room_types, list):
            extracted['room_types'] = room_types
            extracted['room_type_count'] = len(room_types)
            extracted['room_type_names'] = [r.get('name', '') for r in room_types if r.get('name')]
            extracted['has_room_prices'] = any(r.get('price') for r in room_types)
            extracted['has_room_sizes'] = any(r.get('size') or r.get('dimensions') for r in room_types)
        
        # Offers (from offers array + active_offers + cro_tags)
        offers = data.get('offers', [])
        active_offers = data.get('active_offers', [])
        cro_tags = meta.get('cro_tags', {})
        
        # Combine offers from array and cro_tags
        all_offers = []
        if isinstance(offers, list):
            all_offers.extend(offers)

        # Add active_offers which match UI "Offers (N)" section
        if isinstance(active_offers, list):
            all_offers.extend(active_offers)
        
        # Add cashback offer
        if cro_tags.get('cashback'):
            all_offers.append({
                'name': 'Cashback',
                'description': f"£{cro_tags.get('cashback')} cashback",
                'amount': cro_tags.get('cashback'),
                'type': 'cashback'
            })
        
        # Add amber_sale offer
        amber_sale = cro_tags.get('amber_sale', {})
        if amber_sale.get('status') == 'true' and amber_sale.get('offer'):
            all_offers.append({
                'name': 'Amber Sale',
                'description': amber_sale.get('offer'),
                'type': 'amber_sale',
                'status': amber_sale.get('status')
            })
        
        extracted['offers'] = all_offers
        extracted['offer_count'] = len(all_offers)
        extracted['offer_names'] = [o.get('name', '') for o in all_offers if o.get('name')]
        extracted['offer_types'] = list(set([o.get('type', 'general') for o in all_offers if o.get('type')]))
        
        # Payment Details
        payment_details = {
            'installment_options': [],
            'payment_methods': [],
            'guarantor_required': False,
            'holding_fee': None,
            'deposit': None
        }
        
        for desc in descriptions:
            tag = desc.get('tag', '')
            value = desc.get('value', '')
            short_text = desc.get('short_text', '')
            
            if tag == 'payment_instalment_plan':
                installment_option = desc.get('payment_installment_option', [])
                if installment_option:
                    payment_details['installment_options'] = installment_option
                elif '1, 2, 4' in short_text or '1, 2, 4' in value:
                    payment_details['installment_options'] = [1, 2, 4]
            
            if tag == 'mode_of_payment':
                if 'credit' in value.lower() or 'debit' in value.lower():
                    payment_details['payment_methods'].append('Credit/Debit Card')
                if 'bank transfer' in value.lower():
                    payment_details['payment_methods'].append('Bank Transfer')
                if 'phone' in value.lower():
                    payment_details['payment_methods'].append('Phone Payment')
            
            if tag == 'guarantor_requirement':
                payment_details['guarantor_required'] = True
            
            if tag == 'fully_refundable_holding_fee':
                fee_match = re.search(r'£(\d+)', value)
                if fee_match:
                    payment_details['holding_fee'] = {
                        'amount': int(fee_match.group(1)),
                        'currency': 'GBP',
                        'refundable': 'refundable' in value.lower()
                    }
        
        # Extract deposit from pricing
        pricing = data.get('pricing', {})
        if isinstance(pricing, dict):
            extracted['pricing'] = pricing
            extracted['has_pricing'] = bool(pricing.get('min_price') or pricing.get('max_price'))
            extracted['has_deposit'] = bool(pricing.get('deposit'))
            if pricing.get('deposit'):
                payment_details['deposit'] = {
                    'amount': pricing.get('deposit'),
                    'currency': '£' if pricing.get('currency') == 'pound' else '$'
                }
        
        extracted['payment_details'] = payment_details
        
        # Descriptions
        if isinstance(descriptions, list):
            about_desc = next((d.get('value', '') for d in descriptions if d.get('name') == 'about'), '')
            if about_desc:
                extracted['about_property'] = about_desc
                extracted['about_word_count'] = len(about_desc.split())
        
        # Nearby Properties (if available)
        nearby_properties = data.get('nearby_properties', [])
        if not nearby_properties:
            nearby_properties = meta.get('similar_properties', [])
        extracted['nearby_properties'] = nearby_properties if isinstance(nearby_properties, list) else []
        extracted['nearby_property_count'] = len(extracted['nearby_properties'])
        
        # Property Highlights
        highlights = data.get('highlights', [])
        extracted['highlights'] = highlights if isinstance(highlights, list) else []
        extracted['highlight_count'] = len(extracted['highlights'])
        
        # Tags
        tags = data.get('tags', [])
        extracted['tags'] = tags if isinstance(tags, list) else []
        extracted['tag_count'] = len(extracted['tags'])
        
        # Owner Contact
        owner = data.get('owner', {})
        extracted['owner'] = owner
        extracted['owner_emails'] = owner.get('emails', []) if isinstance(owner, dict) else []
        extracted['owner_phones'] = owner.get('phones', []) if isinstance(owner, dict) else []
        
        # Location Details
        location = data.get('location', {})
        extracted['location'] = location
        extracted['location_coordinates'] = data.get('location_coordinates', '')
        if isinstance(location, dict):
            extracted['full_address'] = location.get('primary', '') or location.get('name', '')
            extracted['postal_code'] = location.get('postal_code', {}).get('long_name', '') if isinstance(location.get('postal_code'), dict) else ''
            extracted['city'] = location.get('locality', {}).get('long_name', '') if isinstance(location.get('locality'), dict) else ''
            extracted['coordinates'] = location.get('location_coordinates', {})
        
        # Payment Types
        payment_types = data.get('payment_types', [])
        extracted['payment_types'] = payment_types if isinstance(payment_types, list) else []
        
        # Weekly Price
        extracted['weekly_price'] = data.get('weekly_price')
        
        # Property Info Tags
        property_info_tags = meta.get('property_info_tags', [])
        extracted['property_info_tags'] = property_info_tags if isinstance(property_info_tags, list) else []
        # Extract specific values
        for tag in property_info_tags:
            if isinstance(tag, dict):
                tag_type = tag.get('type', '')
                tag_value = tag.get('value', '')
                if tag_type == 'total_units':
                    extracted['unit_count'] = tag_value
                elif tag_type == 'highest_floor':
                    extracted['highest_floor'] = tag_value
                elif tag_type == 'build_in_year':
                    extracted['build_year'] = tag_value
        
        # Unit Types (from meta)
        unit_types = meta.get('unit_types', [])
        extracted['unit_types'] = unit_types if isinstance(unit_types, list) else []
        
        # Area Information
        extracted['max_area'] = meta.get('max_area')
        extracted['min_area'] = meta.get('min_area')
        extracted['area_unit'] = meta.get('area_unit', 'sqm')
        
        # Amenity Prices
        amenity_prices = meta.get('amenity_prices', {})
        extracted['amenity_prices'] = amenity_prices if isinstance(amenity_prices, dict) else {}
        
        # Facts (Community Facts)
        facts = meta.get('facts', [])
        extracted['facts'] = facts if isinstance(facts, list) else []
        extracted['fact_count'] = len(extracted['facts'])
        
        # Reviews - Check multiple possible locations
        review_count = 0
        avg_score = None
        score_desc = None
        
        # Check 1: Reviews extracted from HTML (stored in structured_data from scraper)
        if structured_data and 'reviews' in structured_data:
            html_reviews = structured_data['reviews']
            if isinstance(html_reviews, dict):
                review_count = html_reviews.get('review_count', 0)
                avg_score = html_reviews.get('avg_score')
                score_desc = html_reviews.get('score_desc')
        
        # Check 2: Direct reviews field in API data
        reviews = data.get('reviews')
        if reviews and isinstance(reviews, dict):
            review_count = reviews.get('review_count', 0)
            avg_score = reviews.get('avg_score')
            score_desc = reviews.get('score_desc')
        elif reviews and isinstance(reviews, list):
            review_count = len(reviews)
        
        # Check 3: Meta field
        if review_count == 0:
            meta_reviews = meta.get('reviews')
            if meta_reviews:
                if isinstance(meta_reviews, dict):
                    review_count = meta_reviews.get('review_count', 0)
                    avg_score = meta_reviews.get('avg_score')
                    score_desc = meta_reviews.get('score_desc')
                elif isinstance(meta_reviews, list):
                    review_count = len(meta_reviews)
        
        # Check 4: Stats field
        if review_count == 0:
            stats = data.get('stats', {})
            if isinstance(stats, dict):
                review_count = stats.get('review_count', 0) or stats.get('reviews_count', 0) or stats.get('total_reviews', 0)
                if review_count == 0:
                    # Check if there's a reviews key in stats
                    stats_reviews = stats.get('reviews')
                    if stats_reviews:
                        if isinstance(stats_reviews, dict):
                            review_count = stats_reviews.get('count', 0)
                        elif isinstance(stats_reviews, list):
                            review_count = len(stats_reviews)
        
        # Note: Reviews from HTML extraction are handled separately in extraction step
        # since they're not in the API data structure
        extracted['review_count'] = review_count
        extracted['has_reviews'] = review_count > 0
        extracted['avg_score'] = avg_score
        extracted['score_desc'] = score_desc
        
        # Additional Meta Fields
        extracted['floor'] = meta.get('floor')
        extracted['facing'] = meta.get('facing')
        extracted['types'] = meta.get('types', [])
        extracted['guarantor_required'] = meta.get('guarantor_required')
        extracted['year_of_construction'] = meta.get('year_of_construction')
        extracted['lease_duration_unit'] = meta.get('lease_duration_unit')
        
        # ---------------------------------------------------------------------
        # Policies_JSON (Amber only – standardised flags for AI & comparison)
        # ---------------------------------------------------------------------
        try:
            policies = _build_empty_policies()

            # Descriptions are the primary place for payment / cancellation / rules text
            descriptions = data.get('description', []) or []
            payment_text_parts: List[str] = []
            cancellation_text_parts: List[str] = []
            rules_text_parts: List[str] = []
            
            # Known policy tags from Amber API
            payment_tags = ['payment_instalment_plan', 'mode_of_payment', 'guarantor_requirement', 'booking_deposit', 'security_deposit', 'advance_rent']
            cancellation_tags = ['no_visa_no_pay', 'no_place_no_pay', 'cooling_off_period', 'replacement_tenant_found', 'cancellation_policy', 'refund_policy']
            house_rule_tags = ['early_check_in', 'early_move_in_policy', 'refund_policy', 'room_assignment_policy', 'room_change_policy', 
                             'subletting_policy', 'termination_policy', 'smoking_policy', 'check_in_guide', 'check_out_guide', 
                             'double_occupancy_policy', 'pet_policy', 'renewal_policy']

            for desc in descriptions:
                name = (desc.get('name') or '').lower()
                tag = (desc.get('tag') or '').lower()
                value = desc.get('value') or ''
                display_name = (desc.get('display_name') or '').lower()

                # Check by specific tag first (most accurate)
                if tag in payment_tags or tag in ['payment', 'instalment', 'installment', 'guarantor', 'deposit']:
                    payment_text_parts.append(value)
                elif tag in cancellation_tags or tag in ['cancellation', 'refund']:
                    cancellation_text_parts.append(value)
                elif tag in house_rule_tags or tag in ['house', 'rule', 'policy']:
                    rules_text_parts.append(value)
                # Fallback: check by name/display_name keywords
                elif 'payment' in name or 'payment' in display_name or 'instalment' in name or 'installment' in name:
                    payment_text_parts.append(value)
                elif 'cancellation' in name or 'cancellation' in display_name or ('refund' in name and 'policy' in name):
                    cancellation_text_parts.append(value)
                elif 'house' in name or 'rule' in name or 'house' in display_name or 'rule' in display_name:
                    rules_text_parts.append(value)
                # Also check for specific house rule keywords in name/display_name/tag
                # IMPORTANT: Check ALL descriptions for house rule keywords, not just those with 'house' or 'rule'
                elif any(keyword in (name + ' ' + display_name + ' ' + tag) for keyword in 
                        ['early check', 'early move', 'room assignment', 'room change', 'subletting', 
                         'termination', 'smoking', 'check in', 'check out', 'check-out', 'check-in',
                         'double occupancy', 'pet policy', 'renewal', 'refund']):
                    rules_text_parts.append(value)

            payment_text = "\n".join(payment_text_parts)
            cancellation_text = "\n".join(cancellation_text_parts)
            rules_text = "\n".join(rules_text_parts)
            combined_text = "\n".join([payment_text, cancellation_text, rules_text])
            combined_lower = combined_text.lower()
            
            # Also check descriptions directly by tag for more accurate policy detection
            for desc in descriptions:
                tag = (desc.get('tag') or '').lower()
                value = desc.get('value') or ''
                display_name = desc.get('display_name') or ''
                short_text = desc.get('short_text') or ''
                
                # Tag-based detection - use unified detector if available
                if self.use_unified_detector and self.policy_detector:
                    # Map tags to policy keys
                    tag_to_policy = {
                        # Payment policies
                        'payment_instalment_plan': ('payment_policies', 'payment_instalment_plan'),
                        'mode_of_payment': ('payment_policies', 'mode_of_payment'),
                        'guarantor_requirement': ('payment_policies', 'guarantor_requirement'),
                        'booking_deposit': ('payment_policies', 'booking_deposit'),
                        # Cancellation policies
                        'no_visa_no_pay': ('cancellation_policies', 'no_visa_no_pay'),
                        'no_place_no_pay': ('cancellation_policies', 'no_place_no_pay'),
                        'cooling_off_period': ('cancellation_policies', 'cooling_off_period'),
                        'replacement_tenant_found': ('cancellation_policies', 'replacement_tenant_found'),
                        'replacement_tenant': ('cancellation_policies', 'replacement_tenant_found'),
                        # House rules
                        'early_check_in': ('house_rules', 'early_move_in_policy'),
                        'early_move_in_policy': ('house_rules', 'early_move_in_policy'),
                        'room_assignment_policy': ('house_rules', 'room_assignment_policy'),
                        'room_change_policy': ('house_rules', 'room_change_policy'),
                        'subletting_policy': ('house_rules', 'subletting_policy'),
                        'termination_policy': ('house_rules', 'termination_policy'),
                        'smoking_policy': ('house_rules', 'smoking_policy'),
                        'check_out_guide': ('house_rules', 'check_out_guide'),
                        'check_out': ('house_rules', 'check_out_guide'),
                        'check_in_guide': ('house_rules', 'check_in_guide'),
                        'check_in': ('house_rules', 'check_in_guide'),
                    }
                    
                    # Check if tag matches any known policy
                    if tag in tag_to_policy:
                        section, policy_key = tag_to_policy[tag]
                        # Special handling for refund_policy (needs context check)
                        if tag == 'refund_policy' and 'house' in (desc.get('name') or '').lower():
                            section = 'house_rules'
                            policy_key = 'refund_policy'
                        
                        result = self.policy_detector.detect_policy(
                            policy_key=policy_key,
                            platform='amber',
                            api_data=api_data,
                            tag=tag
                        )
                        if result.present:
                            _set_policy_flag(
                                policies, section, policy_key,
                                details=result.details,
                                confidence=result.confidence,
                                source=result.source
                            )
                else:
                    # Legacy detection (fallback) - use original tag-based detection
                    if tag == 'payment_instalment_plan':
                        _set_policy_flag(policies, 'payment_policies', 'payment_instalment_plan', value or short_text or display_name)
                    elif tag == 'mode_of_payment':
                        _set_policy_flag(policies, 'payment_policies', 'mode_of_payment', value or short_text or display_name)
                    elif tag == 'guarantor_requirement':
                        _set_policy_flag(policies, 'payment_policies', 'guarantor_requirement', value or short_text or display_name)
                    elif tag == 'booking_deposit':
                        _set_policy_flag(policies, 'payment_policies', 'booking_deposit', value or short_text or display_name)
                    elif tag == 'no_visa_no_pay':
                        _set_policy_flag(policies, 'cancellation_policies', 'no_visa_no_pay', value or short_text or display_name)
                    elif tag == 'no_place_no_pay':
                        _set_policy_flag(policies, 'cancellation_policies', 'no_place_no_pay', value or short_text or display_name)
                    elif tag == 'cooling_off_period':
                        _set_policy_flag(policies, 'cancellation_policies', 'cooling_off_period', value or short_text or display_name)
                    elif tag == 'replacement_tenant_found' or tag == 'replacement_tenant':
                        _set_policy_flag(policies, 'cancellation_policies', 'replacement_tenant_found', value or short_text or display_name)
                    elif tag == 'early_check_in' or tag == 'early_move_in_policy':
                        _set_policy_flag(policies, 'house_rules', 'early_move_in_policy', value or short_text or display_name)
                    elif tag == 'refund_policy' and 'house' in (desc.get('name') or '').lower():
                        _set_policy_flag(policies, 'house_rules', 'refund_policy', value or short_text or display_name)
                    elif tag == 'room_assignment_policy':
                        _set_policy_flag(policies, 'house_rules', 'room_assignment_policy', value or short_text or display_name)
                    elif tag == 'room_change_policy':
                        _set_policy_flag(policies, 'house_rules', 'room_change_policy', value or short_text or display_name)
                    elif tag == 'subletting_policy':
                        _set_policy_flag(policies, 'house_rules', 'subletting_policy', value or short_text or display_name)
                    elif tag == 'termination_policy':
                        _set_policy_flag(policies, 'house_rules', 'termination_policy', value or short_text or display_name)
                    elif tag == 'smoking_policy':
                        _set_policy_flag(policies, 'house_rules', 'smoking_policy', value or short_text or display_name)
                    elif tag == 'check_out_guide' or tag == 'check_out':
                        _set_policy_flag(policies, 'house_rules', 'check_out_guide', value or short_text or display_name)
                    elif tag == 'check_in_guide' or tag == 'check_in':
                        _set_policy_flag(policies, 'house_rules', 'check_in_guide', value or short_text or display_name)

            # ----- Payment Policies -----
            pd = payment_details
            if pd.get('booking_deposit'):
                details = pd['booking_deposit'].get('details') or ''
                _set_policy_flag(policies, 'payment_policies', 'booking_deposit', details)

            if pd.get('guarantor_required') or meta.get('guarantor_required'):
                gd = pd.get('guarantor_details', {})
                details = gd.get('value') or gd.get('short_text') or ''
                _set_policy_flag(policies, 'payment_policies', 'guarantor_requirement', details)

            if pd.get('installment_options'):
                inst = ", ".join(str(x) for x in pd['installment_options'])
                inst_details = pd.get('installment_details', {})
                details = inst_details.get('value') or inst_details.get('short_text') or f"Installment options: {inst}"
                _set_policy_flag(policies, 'payment_policies', 'payment_instalment_plan', details)

            if pd.get('payment_methods'):
                methods = ", ".join(pd['payment_methods'])
                pm_details = pd.get('payment_method_details', {})
                details = pm_details.get('value') or pm_details.get('short_text') or f"Payment methods: {methods}"
                _set_policy_flag(policies, 'payment_policies', 'mode_of_payment', details)

            if pd.get('deposit'):
                dep = pd['deposit']
                amount = dep.get('amount')
                currency = dep.get('currency', '£')
                details = f"Deposit: {currency}{amount}" if amount is not None else "Deposit specified"
                _set_policy_flag(policies, 'payment_policies', 'security_deposit', details)

            # Advance rent – use unified detector if available, else keyword matching
            if self.use_unified_detector and self.policy_detector:
                result = self.policy_detector.detect_policy(
                    policy_key='advance_rent',
                    platform='amber',
                    policy_text=combined_text
                )
                if result.present:
                    _set_policy_flag(
                        policies, 'payment_policies', 'advance_rent',
                        details=result.details,
                        confidence=result.confidence,
                        source=result.source
                    )
            else:
                # Legacy keyword matching
                if any(
                    phrase in combined_lower
                    for phrase in [
                        'advance rent',
                        'first rent payment',
                        '1st rent payment',
                        'first payment by',
                        'pay 1st rent',
                        'pay first rent',
                    ]
                ):
                    details = _find_sentence(combined_text, 'rent')
                    _set_policy_flag(policies, 'payment_policies', 'advance_rent', details)

            # ----- Cancellation Policies -----
            # Use unified detector for consistent keyword matching with confidence scores
            cancellation_policy_keys = [
                'no_visa_no_pay', 'no_place_no_pay', 'cooling_off_period',
                'course_cancelled', 'covid_19_policy', 'deferring_studies',
                'early_termination', 'extenuating_circumstances', 'replacement_tenant_found',
                'travel_restrictions', 'university_intake_delayed', 'refund_guarantees_time_limit'
            ]
            
            if self.use_unified_detector and self.policy_detector:
                # Use unified detector for all cancellation policies
                for policy_key in cancellation_policy_keys:
                    result = self.policy_detector.detect_policy(
                        policy_key=policy_key,
                        platform='amber',
                        policy_text=cancellation_text
                    )
                    if result.present:
                        _set_policy_flag(
                            policies, 'cancellation_policies', policy_key,
                            details=result.details,
                            confidence=result.confidence,
                            source=result.source
                        )
            else:
                # Legacy keyword matching (fallback)
                cancel_lower = cancellation_text.lower()
                
                if 'no visa no pay' in cancel_lower or 'visa refusal' in cancel_lower or 'visa refusals' in cancel_lower:
                    _set_policy_flag(policies, 'cancellation_policies', 'no_visa_no_pay', _find_sentence(cancellation_text, 'visa'))
                
                if 'no place no pay' in cancel_lower or 'no student status' in cancel_lower:
                    _set_policy_flag(policies, 'cancellation_policies', 'no_place_no_pay', _find_sentence(cancellation_text, 'no place'))
                
                if 'cooling off' in cancel_lower or 'cooling-off' in cancel_lower:
                    _set_policy_flag(policies, 'cancellation_policies', 'cooling_off_period', _find_sentence(cancellation_text, 'cooling'))
                
                if 'course cancelled' in cancel_lower or 'course is cancelled' in cancel_lower or 'course cancellation' in cancel_lower:
                    _set_policy_flag(policies, 'cancellation_policies', 'course_cancelled', _find_sentence(cancellation_text, 'course'))
                
                if 'covid' in cancel_lower or 'covid-19' in cancel_lower or 'coronavirus' in cancel_lower:
                    _set_policy_flag(policies, 'cancellation_policies', 'covid_19_policy', _find_sentence(cancellation_text, 'covid'))
                
                if 'deferr' in cancel_lower:
                    _set_policy_flag(policies, 'cancellation_policies', 'deferring_studies', _find_sentence(cancellation_text, 'defer'))
                
                if 'early termination' in cancel_lower or 'ending your tenancy early' in cancel_lower or 'terminate early' in cancel_lower:
                    _set_policy_flag(policies, 'cancellation_policies', 'early_termination', _find_sentence(cancellation_text, 'termin'))
                
                if 'extenuating circumstances' in cancel_lower or 'exceptional circumstances' in cancel_lower:
                    _set_policy_flag(policies, 'cancellation_policies', 'extenuating_circumstances', _find_sentence(cancellation_text, 'circumstances'))
                
                if 'replacement tenant' in cancel_lower or 'find a replacement' in cancel_lower or 'relet' in cancel_lower or 'replacement tenant accepted' in cancel_lower:
                    _set_policy_flag(policies, 'cancellation_policies', 'replacement_tenant_found', _find_sentence(cancellation_text, 'replacement'))
                
                if 'travel restrictions' in cancel_lower or 'unable to travel' in cancel_lower:
                    _set_policy_flag(policies, 'cancellation_policies', 'travel_restrictions', _find_sentence(cancellation_text, 'travel'))
                
                if 'intake' in cancel_lower and 'university' in cancel_lower and 'delay' in cancel_lower:
                    _set_policy_flag(policies, 'cancellation_policies', 'university_intake_delayed', _find_sentence(cancellation_text, 'intake'))
                
                # Refund guarantees / explicit time limits
                if any(phrase in cancel_lower for phrase in ['refund within', 'cooling-off period', 'cooling off period']):
                    _set_policy_flag(policies, 'cancellation_policies', 'refund_guarantees_time_limit', _find_sentence(cancellation_text, 'refund'))

            # Generic cancellation policy exists
            if cancellation_text and not any(
                flag.get('present')
                for flag in policies['cancellation_policies'].values()
                if isinstance(flag, dict)
            ):
                _set_policy_flag(policies, 'cancellation_policies', 'cancellation_others', cancellation_text[:600])

            # ----- House Rules -----
            # Check ALL descriptions for house rules, not just those with 'house' or 'rule' in name
            # Many house rules are stored with specific tags that don't contain those words
            all_descriptions_text = ""
            for desc in descriptions:
                if isinstance(desc, dict):
                    # Collect all description text for comprehensive checking
                    desc_text = ' '.join([
                        str(desc.get('name', '')),
                        str(desc.get('display_name', '')),
                        str(desc.get('value', '')),
                        str(desc.get('short_text', ''))
                    ])
                    all_descriptions_text += desc_text + " "
            
            rules_lower = rules_text.lower()
            all_desc_lower = all_descriptions_text.lower()
            combined_lower_for_rules = combined_text.lower()
            
            # Check all text sources for house rules
            check_texts = [rules_lower, all_desc_lower, combined_lower_for_rules]
            combined_rules_text = rules_text or all_descriptions_text or combined_text
            
            # Use unified detector for house rules if available
            house_rule_keys = [
                'early_move_in_policy', 'refund_policy', 'room_assignment_policy',
                'room_change_policy', 'subletting_policy', 'termination_policy',
                'smoking_policy', 'check_out_guide', 'check_in_guide',
                'pet_policy', 'renewal_policy', 'double_occupancy_policy'
            ]
            
            if self.use_unified_detector and self.policy_detector:
                # Use unified detector for all house rules
                for policy_key in house_rule_keys:
                    result = self.policy_detector.detect_policy(
                        policy_key=policy_key,
                        platform='amber',
                        policy_text=combined_rules_text
                    )
                    if result.present:
                        # Additional context check for some policies
                        if policy_key == 'refund_policy':
                            # Only set if in house rules context (not cancellation)
                            if not any('cancellation' in t for t in check_texts):
                                _set_policy_flag(
                                    policies, 'house_rules', policy_key,
                                    details=result.details,
                                    confidence=result.confidence,
                                    source=result.source
                                )
                        elif policy_key == 'termination_policy':
                            # Only set if not cancellation context
                            if not any('cancellation' in t for t in check_texts):
                                _set_policy_flag(
                                    policies, 'house_rules', policy_key,
                                    details=result.details,
                                    confidence=result.confidence,
                                    source=result.source
                                )
                        else:
                            _set_policy_flag(
                                policies, 'house_rules', policy_key,
                                details=result.details,
                                confidence=result.confidence,
                                source=result.source
                            )
            else:
                # Legacy keyword matching (fallback)
                # Early check in / Early move in
                if any('early check' in t or 'early move' in t or 'early check-in' in t or 'early move-in' in t for t in check_texts):
                    _set_policy_flag(policies, 'house_rules', 'early_move_in_policy', 
                                   _find_sentence(combined_rules_text, 'early'))
                
                # Refund policy - check if it's in house rules context (not cancellation)
                if any('refund' in t and ('holding fee' in t or 'deposit' in t or 'room' in t or 'decision making' in t) 
                       for t in check_texts):
                    _set_policy_flag(policies, 'house_rules', 'refund_policy', 
                                   _find_sentence(combined_rules_text, 'refund'))
                
                # Room assignment
                if any('room assignment' in t or 'allocate rooms' in t or 'select a room' in t or 'select room' in t or 
                       'select by yourself' in t or 'can select' in t for t in check_texts):
                    _set_policy_flag(policies, 'house_rules', 'room_assignment_policy', 
                                   _find_sentence(combined_rules_text, 'room assignment'))
                
                # Room change
                if any('room change' in t or 'change rooms' in t or 'change room' in t or 'contact the staff' in t 
                       for t in check_texts):
                    _set_policy_flag(policies, 'house_rules', 'room_change_policy', 
                                   _find_sentence(combined_rules_text, 'room change'))
                
                # Subletting
                if any('sublett' in t or 'replacement tenant' in t and 'house' in t for t in check_texts):
                    _set_policy_flag(policies, 'house_rules', 'subletting_policy', 
                                   _find_sentence(combined_rules_text, 'sublett'))
                
                # Termination
                if any(('termination' in t or 'terminate' in t or 'end your contract' in t or 'cancelling on or after' in t) 
                       and 'cancellation' not in t for t in check_texts):
                    _set_policy_flag(policies, 'house_rules', 'termination_policy', 
                                   _find_sentence(combined_rules_text, 'termin'))
                
                # Smoking
                if any('no smoking' in t or ('smoking' in t and ('prohibited' in t or 'not allowed' in t or 'no' in t)) 
                       for t in check_texts):
                    _set_policy_flag(policies, 'house_rules', 'smoking_policy', 
                                   _find_sentence(combined_rules_text, 'smoking'))
                
                # Check out guide
                if any('check out' in t or 'move out instructions' in t or 'check-out' in t or 'checkout' in t or 
                       'last day of the tenancy' in t or 'return the room' in t for t in check_texts):
                    _set_policy_flag(policies, 'house_rules', 'check_out_guide', 
                                   _find_sentence(combined_rules_text, 'check out'))
                
                # Check in guide
                if any('check in' in t or 'move in instructions' in t or 'check-in' in t for t in check_texts):
                    _set_policy_flag(policies, 'house_rules', 'check_in_guide', 
                                   _find_sentence(combined_rules_text, 'check in'))
                
                # Pet policy
                if any('pet' in t and ('policy' in t or 'rule' in t) for t in check_texts):
                    _set_policy_flag(policies, 'house_rules', 'pet_policy', 
                                   _find_sentence(combined_rules_text, 'pet'))
                
                # Renewal policy
                if any('renewal' in t and ('policy' in t or 'rule' in t or 're-book' in t) for t in check_texts):
                    _set_policy_flag(policies, 'house_rules', 'renewal_policy', 
                                   _find_sentence(combined_rules_text, 'renewal'))
                
                # Double occupancy
                if any('double occupancy' in t or 'two people in the same room' in t for t in check_texts):
                    _set_policy_flag(policies, 'house_rules', 'double_occupancy_policy', 
                                   _find_sentence(combined_rules_text, 'double'))

            # Note: other_fees are left as False for Amber for now – can be populated later

            extracted['policies'] = policies
        except Exception as e:
            # CRITICAL: Never let policy extraction break the main pipeline
            # Always set empty policies dict to prevent downstream errors
            self.logger.error(f"Failed to build Amber policies JSON: {e}")
            self.logger.warning("Setting empty policies structure to prevent downstream errors")
            extracted['policies'] = _build_empty_policies()

        return extracted
    
    def _extract_universityliving_api(self, api_data: Dict[str, Any]) -> Dict[str, Any]:
        """Extract data from University Living __NEXT_DATA__ response"""
        extracted = {}
        
        # Get propertyDetails from __NEXT_DATA__ structure
        props = api_data.get('props', {})
        page_props = props.get('pageProps', {})
        data = page_props.get('propertyDetails', {}) or page_props.get('property', {}) or api_data
        
        # ===================
        # IMAGES - Include ALL sources
        # ===================
        images = []
        image_sources = {}
        
        # 1. Main media array
        media = data.get('media', [])
        media_images = []
        if isinstance(media, list):
            for item in media:
                if isinstance(item, dict):
                    url = item.get('url') or item.get('src') or item.get('image')
                    if url and isinstance(url, str):
                        media_images.append(url)
                elif isinstance(item, str):
                    media_images.append(item)
        images.extend(media_images)
        image_sources['media'] = len(media_images)
        
        # 2. Student approved media (user-generated property photos)
        student_media = data.get('studentApprovedMedia', [])
        student_images = []
        if isinstance(student_media, list):
            for item in student_media:
                if isinstance(item, dict):
                    url = item.get('url') or item.get('src') or item.get('image')
                    if url and isinstance(url, str):
                        student_images.append(url)
                elif isinstance(item, str):
                    student_images.append(item)
        images.extend(student_images)
        image_sources['studentApprovedMedia'] = len(student_images)
        
        # 3. Floor plans
        floor_plans = data.get('floorPlan', [])
        fp_images = []
        if isinstance(floor_plans, list):
            for fp in floor_plans:
                if isinstance(fp, dict):
                    url = fp.get('url') or fp.get('src') or fp.get('image')
                    if url and isinstance(url, str):
                        fp_images.append(url)
                elif isinstance(fp, str):
                    fp_images.append(fp)
        images.extend(fp_images)
        image_sources['floorPlan'] = len(fp_images)
        
        # 4. Room images are NOT included in total count (only property-level images)
        
        extracted['images'] = images
        extracted['image_sources'] = image_sources
        extracted['image_urls'] = images
        extracted['image_count'] = len(images)  # Only property-level images (media + studentApproved + floorPlan)
        
        # ===================
        # VIDEOS - Official property videos
        # ===================
        videos = []
        
        # Check videoUrl field (primary source)
        video_url = data.get('videoUrl')
        if video_url:
            if isinstance(video_url, str):
                videos.append(video_url)
            elif isinstance(video_url, list):
                videos.extend([v for v in video_url if isinstance(v, str)])
        
        # ALSO check if virtualTourUrl is actually a video (not just a tour link)
        # Some platforms store videos in virtualTourUrl field
        virtual_tour_url = data.get('virtualTourUrl') or data.get('virtualTour')
        if virtual_tour_url and isinstance(virtual_tour_url, str):
            # Check if it's a video URL (YouTube, Vimeo, direct video files)
            url_lower = virtual_tour_url.lower()
            is_video_url = any(domain in url_lower for domain in [
                'youtube.com', 'youtu.be', 'vimeo.com', 
                '.mp4', '.mov', '.avi', '.webm', 'video', 'watch'
            ])
            # Also check if it's NOT a typical tour platform
            is_not_tour = not any(tour_platform in url_lower for tour_platform in [
                'matterport', 'captur3d', 'kuula', 'roundme', 'tour', '360', 'vr'
            ])
            
            if is_video_url or (is_not_tour and 'http' in url_lower):
                # It's a video, add to videos list
                if virtual_tour_url not in videos:
                    videos.append(virtual_tour_url)
        
        extracted['videos'] = videos
        extracted['video_count'] = len(videos)
        extracted['has_video_tour'] = len(videos) > 0
        
        # Student approved videos (student reviews) - track separately
        student_videos = data.get('studentApprovedVideoUrl', [])
        student_video_count = len(student_videos) if isinstance(student_videos, list) else 0
        extracted['student_review_videos'] = student_video_count
        
        # ===================
        # VIRTUAL TOURS - Include tourlink field
        # ===================
        virtual_tours = []
        
        # Check virtualTourUrl and tour360Url
        virtual_tour = data.get('virtualTourUrl') or data.get('virtualTour')
        tour_360 = data.get('tour360Url') or data.get('tour360')
        if virtual_tour and isinstance(virtual_tour, str):
            # Check if it's actually a video (don't add to virtual tours if it's a video)
            url_lower = virtual_tour.lower()
            is_video = any(domain in url_lower for domain in [
                'youtube.com', 'youtu.be', 'vimeo.com', 
                '.mp4', '.mov', '.avi', '.webm', 'video', 'watch'
            ])
            # Only add to virtual tours if it's NOT a video (videos are tracked separately)
            if not is_video:
                virtual_tours.append(virtual_tour)
        if tour_360 and isinstance(tour_360, str):
            virtual_tours.append(tour_360)
        
        # IMPORTANT: Check tourlink field (Matterport, Captur3d, etc.)
        tourlink = data.get('tourlink', [])
        if isinstance(tourlink, list):
            for t in tourlink:
                if isinstance(t, str):
                    # Check if it's a video URL (don't add to virtual tours)
                    t_lower = t.lower()
                    is_video = any(domain in t_lower for domain in [
                        'youtube.com', 'youtu.be', 'vimeo.com', 
                        '.mp4', '.mov', '.avi', '.webm', 'video', 'watch'
                    ])
                    if not is_video:
                        virtual_tours.append(t)
        elif isinstance(tourlink, str):
            # Check if it's a video URL
            t_lower = tourlink.lower()
            is_video = any(domain in t_lower for domain in [
                'youtube.com', 'youtu.be', 'vimeo.com', 
                '.mp4', '.mov', '.avi', '.webm', 'video', 'watch'
            ])
            if not is_video:
                virtual_tours.append(tourlink)
        
        extracted['virtual_tours'] = virtual_tours
        extracted['virtual_tour_count'] = len(virtual_tours)
        extracted['has_360_tour'] = len(virtual_tours) > 0
        extracted['has_3d_tour'] = any('matterport' in t.lower() or 'captur3d' in t.lower() for t in virtual_tours) if virtual_tours else False
        
        # Floor Plans count (for separate display)
        fp_count = len(floor_plans) if isinstance(floor_plans, list) else 0
        extracted['floor_plan_count'] = fp_count
        
        # Hero Section Features
        coordinates = data.get('coordinates', {})
        extracted['has_map'] = bool(coordinates.get('latitude') and coordinates.get('longitude'))
        extracted['has_price_display'] = bool(data.get('displayPrice') or data.get('minPrice'))
        
        # Links (not typically available in __NEXT_DATA__)
        extracted['links'] = []
        extracted['link_count'] = 0
        
        # Amenities
        amenities = data.get('amenities', [])
        amenity_list = []
        if isinstance(amenities, list):
            for amenity in amenities:
                if isinstance(amenity, dict):
                    name = amenity.get('title') or amenity.get('name', '')
                    if name:
                        amenity_list.append(name)
                elif isinstance(amenity, str):
                    amenity_list.append(amenity)
        
        # Also get rent includes and safety/security
        rent_includes = data.get('rentIncludes', [])
        for item in rent_includes:
            if isinstance(item, dict):
                name = item.get('title') or item.get('name', '')
                if name and name not in amenity_list:
                    amenity_list.append(name)
            elif isinstance(item, str) and item not in amenity_list:
                amenity_list.append(item)
        
        safety = data.get('safetyAndSecurity', [])
        for item in safety:
            if isinstance(item, dict):
                name = item.get('title') or item.get('name', '')
                if name and name not in amenity_list:
                    amenity_list.append(name)
            elif isinstance(item, str) and item not in amenity_list:
                amenity_list.append(item)
        
        extracted['amenities'] = amenity_list
        extracted['amenity_count'] = len(amenity_list)
        extracted['all_amenities'] = amenity_list
        extracted['all_amenity_count'] = len(amenity_list)
        
        # ===================
        # FAQs - Check 'faq' field (lowercase)
        # ===================
        faqs = data.get('faq', []) or data.get('faqs', [])
        faq_list = []
        if isinstance(faqs, list):
            for faq in faqs:
                if isinstance(faq, dict):
                    question = faq.get('question', '')
                    answer = faq.get('answer', '')
                    # Clean HTML from answer
                    if answer:
                        answer = re.sub(r'<[^>]+>', ' ', str(answer))
                        answer = re.sub(r'\s+', ' ', answer).strip()
                    faq_list.append({
                        'question': question,
                        'answer': answer
                    })
        
        extracted['faqs'] = faq_list
        extracted['faq_count'] = len(faq_list)
        extracted['faq_questions'] = [f.get('question', '') for f in faq_list if f.get('question')]
        
        # ===================
        # OFFERS - Include offers array + specialOffer
        # ===================
        offers = data.get('offers', [])
        offer_list = []
        if isinstance(offers, list):
            for offer in offers:
                if isinstance(offer, dict):
                    offer_list.append({
                        'name': offer.get('title', ''),
                        'description': offer.get('description', ''),
                        'code': offer.get('code', ''),
                        'type': 'offer'
                    })
                elif isinstance(offer, str):
                    offer_list.append({'name': offer, 'type': 'offer'})
        
        # IMPORTANT: Check specialOffer object (cashback, vouchers)
        special_offer = data.get('specialOffer', {})
        if isinstance(special_offer, dict):
            cashback = special_offer.get('cashback')
            voucher = special_offer.get('ulExclusiveVoucher')
            total_offer = special_offer.get('totalCampaignOfferAmount')
            
            if cashback or voucher or total_offer:
                special_offer_parts = []
                if cashback:
                    special_offer_parts.append(f"Cashback: £{cashback}")
                if voucher:
                    special_offer_parts.append(f"UL Exclusive Voucher: £{voucher}")
                if total_offer and not (cashback and voucher):
                    special_offer_parts.append(f"Total Offer: £{total_offer}")
                
                offer_list.append({
                    'name': 'Special Offer',
                    'description': ', '.join(special_offer_parts),
                    'type': 'special_offer',
                    'cashback': cashback,
                    'voucher': voucher,
                    'total': total_offer
                })
        
        # Also check totalOfferAmount
        total_offer_amount = data.get('totalOfferAmount')
        if total_offer_amount and not any(o.get('type') == 'special_offer' for o in offer_list):
            offer_list.append({
                'name': 'Offer',
                'description': f"Total: {total_offer_amount}",
                'type': 'total_offer'
            })
        
        extracted['offers'] = offer_list
        extracted['offer_count'] = len(offer_list)
        extracted['offer_names'] = [o.get('name', '') for o in offer_list if o.get('name')]
        
        # ===================
        # ROOM TYPES - Track images, tenancies, and pagination
        # ===================
        rooms = data.get('rooms', [])
        show_more_room = data.get('showViewMoreRoom', False)
        property_slug = data.get('slug')
        
        # If rooms are paginated and we have a slug, fetch ALL rooms from API
        if show_more_room and property_slug:
            api_rooms = self.fetch_all_ul_rooms(property_slug)
            if api_rooms and len(api_rooms) > len(rooms):
                rooms = api_rooms
                self.logger.info(f"Using {len(rooms)} rooms from API (was {len(data.get('rooms', []))}) for slug: {property_slug}")
        
        room_types = []
        total_room_images = 0
        total_room_floor_plans = 0
        total_tenancies = 0
        room_tourlinks = []
        
        if isinstance(rooms, list):
            for room in rooms:
                if isinstance(room, dict):
                    # Count room images
                    room_images = room.get('images', [])
                    room_floor_plans = room.get('floorPlans', [])
                    room_rates = room.get('rates', [])
                    
                    img_count = len(room_images) if isinstance(room_images, list) else 0
                    fp_count = len(room_floor_plans) if isinstance(room_floor_plans, list) else 0
                    rate_count = len(room_rates) if isinstance(room_rates, list) else 0
                    
                    total_room_images += img_count
                    total_room_floor_plans += fp_count
                    total_tenancies += rate_count
                    
                    # Check for room-level tourlink
                    room_tour = room.get('tourlink')
                    if room_tour:
                        room_tourlinks.append(room_tour)
                    
                    room_types.append({
                        'name': room.get('title') or room.get('name', ''),
                        'category': room.get('category', ''),
                        'area': f"{room.get('area', '')} {room.get('areaUnit', '')}".strip(),
                        'description': room.get('description', ''),
                        'pricing': room_rates,
                        'image_count': img_count,
                        'floor_plan_count': fp_count,
                        'tenancy_count': rate_count,
                    })
        
        # Don't count room images separately - only track for room type details
        # Room images are not included in total property image count
        extracted['image_sources']['roomImages'] = total_room_images  # Track but don't add to total
        
        # Add room tourlinks to virtual tours OR videos (deduplicate to avoid counting same tour multiple times)
        all_tours = extracted['virtual_tours'].copy()
        all_videos = extracted['videos'].copy()
        seen_tours = set()  # Track normalized URLs for deduplication
        seen_videos = set()  # Track normalized video URLs for deduplication
        
        # Normalize existing tours
        for tour in all_tours:
            if tour and isinstance(tour, str):
                normalized = tour.strip().rstrip('/').split('?')[0]
                if normalized:
                    seen_tours.add(normalized)
        
        # Normalize existing videos
        for video in all_videos:
            if video and isinstance(video, str):
                normalized = video.strip().rstrip('/').split('?')[0]
                if normalized:
                    seen_videos.add(normalized)
        
        # Add room tourlinks (categorize as video or virtual tour, deduplicate)
        for room_tour in room_tourlinks:
            if room_tour and isinstance(room_tour, str):
                # Check if it's a video URL
                room_tour_lower = room_tour.lower()
                is_video = any(domain in room_tour_lower for domain in [
                    'youtube.com', 'youtu.be', 'vimeo.com', 
                    '.mp4', '.mov', '.avi', '.webm', 'video', 'watch'
                ])
                
                # Normalize URL for comparison (remove trailing slashes, query params)
                normalized = room_tour.strip().rstrip('/').split('?')[0]
                
                if is_video:
                    # Add to videos if not already present
                    if normalized and normalized not in seen_videos:
                        all_videos.append(room_tour)
                        seen_videos.add(normalized)
                else:
                    # Add to virtual tours if not already present
                    if normalized and normalized not in seen_tours:
                        all_tours.append(room_tour)
                        seen_tours.add(normalized)
        
        # Also check property-level tourlinks for videos (they might have been missed)
        tourlink = data.get('tourlink', [])
        if isinstance(tourlink, list):
            for t in tourlink:
                if isinstance(t, str):
                    t_lower = t.lower()
                    is_video = any(domain in t_lower for domain in [
                        'youtube.com', 'youtu.be', 'vimeo.com', 
                        '.mp4', '.mov', '.avi', '.webm', 'video', 'watch'
                    ])
                    if is_video:
                        normalized = t.strip().rstrip('/').split('?')[0]
                        if normalized and normalized not in seen_videos:
                            all_videos.append(t)
                            seen_videos.add(normalized)
        elif isinstance(tourlink, str):
            t_lower = tourlink.lower()
            is_video = any(domain in t_lower for domain in [
                'youtube.com', 'youtu.be', 'vimeo.com', 
                '.mp4', '.mov', '.avi', '.webm', 'video', 'watch'
            ])
            if is_video:
                normalized = tourlink.strip().rstrip('/').split('?')[0]
                if normalized and normalized not in seen_videos:
                    all_videos.append(tourlink)
                    seen_videos.add(normalized)
        
        extracted['virtual_tours'] = all_tours
        extracted['virtual_tour_count'] = len(all_tours)
        extracted['videos'] = all_videos
        extracted['video_count'] = len(all_videos)
        
        extracted['room_types'] = room_types
        extracted['room_type_count'] = len(room_types)
        extracted['room_type_names'] = [r.get('name', '') for r in room_types if r.get('name')]
        extracted['has_room_prices'] = any(r.get('pricing') for r in room_types)
        extracted['has_room_sizes'] = any(r.get('area') for r in room_types)
        extracted['total_tenancies'] = total_tenancies
        
        # Track pagination info - rooms_paginated will be False if we successfully fetched all via API
        total_beds = data.get('totalBeds', 0)
        initial_room_count = len(data.get('rooms', []))
        extracted['rooms_paginated'] = show_more_room and len(room_types) <= initial_room_count
        extracted['api_rooms_fetched'] = len(room_types) > initial_room_count
        extracted['total_beds_available'] = total_beds
        if show_more_room:
            extracted['room_data_note'] = f"Only {len(room_types)} rooms loaded. showViewMoreRoom=True indicates more rooms available. totalBeds={total_beds}"
        
        # Payment Details
        payment_details = {
            'installment_options': [],
            'payment_methods': [],
            'guarantor_required': data.get('localGuarantor', False),
            'deposit': data.get('deposit', ''),
            'display_price': data.get('displayPrice', ''),
            'min_price': data.get('minPrice'),
            'max_price': data.get('maxPrice'),
            'payment_type': data.get('paymentType', ''),
            'cooling_off_days': data.get('coolingOfDays'),
            'cancellation_policy': data.get('cancellationPolicySmall', ''),
            # New: store full booking procedure text if available (maps to "Payment Info" on site)
            'booking_procedure': data.get('bookingProcedure', ''),
        }
        extracted['payment_details'] = payment_details
        
        # About Property (description)
        description = data.get('description', '')
        if description:
            # Clean HTML
            clean_desc = re.sub(r'<[^>]+>', ' ', str(description))
            clean_desc = re.sub(r'\s+', ' ', clean_desc).strip()
            extracted['about_property'] = clean_desc
            extracted['about_word_count'] = len(clean_desc.split())
        
        # Also check whatWeLove
        what_we_love = data.get('whatWeLove', '')
        if what_we_love:
            clean_wwl = re.sub(r'<[^>]+>', ' ', str(what_we_love))
            clean_wwl = re.sub(r'\s+', ' ', clean_wwl).strip()
            if clean_wwl:
                about_text = extracted.get('about_property', '')
                if about_text:
                    extracted['about_property'] = f"{about_text}\n\n{clean_wwl}"
                    extracted['about_word_count'] = len(extracted['about_property'].split())
                else:
                    extracted['about_property'] = clean_wwl
                    extracted['about_word_count'] = len(clean_wwl.split())
        
        # Pricing
        extracted['pricing'] = {
            'min_price': data.get('minPrice'),
            'max_price': data.get('maxPrice'),
            'display_price': data.get('displayPrice', ''),
            'currency': data.get('baseCurrencyCode', ''),
            'price_unit': data.get('priceUnit', ''),
        }
        extracted['has_pricing'] = bool(data.get('displayPrice') or data.get('minPrice'))
        
        # Location
        extracted['location'] = {
            'address': data.get('address', ''),
            'city': data.get('city', ''),
            'country': data.get('country', ''),
            'postcode': data.get('postcode', ''),
            'coordinates': data.get('coordinates', {}),
        }
        extracted['full_address'] = data.get('address', '')
        extracted['city'] = data.get('city', '')
        
        # Universities (nearby)
        universities = data.get('universities', [])
        uni_list = []
        if isinstance(universities, list):
            for uni in universities:
                if isinstance(uni, dict):
                    uni_list.append({
                        'name': uni.get('name', ''),
                        'distance': uni.get('distance', ''),
                    })
                elif isinstance(uni, str):
                    uni_list.append({'name': uni, 'distance': ''})
        
        extracted['universities'] = uni_list
        extracted['university_count'] = len(uni_list)
        extracted['nearby_properties'] = []
        extracted['nearby_property_count'] = 0
        
        # Reviews/Rating
        rating = data.get('rating')
        total_rated = data.get('totalRated', 0)
        extracted['review_count'] = total_rated or 0
        extracted['has_reviews'] = (total_rated or 0) > 0
        extracted['avg_score'] = rating
        extracted['score_desc'] = None
        
        # Property Features (different from amenities)
        property_features = data.get('propertyFeatures', [])
        features = []
        if isinstance(property_features, list):
            for feature in property_features:
                if isinstance(feature, dict):
                    name = feature.get('title') or feature.get('name', '')
                    if name:
                        features.append(name)
                elif isinstance(feature, str):
                    features.append(feature)
        extracted['property_features'] = features
        extracted['property_feature_count'] = len(features)
        
        # Tags
        tags = data.get('tags', [])
        extracted['tags'] = [str(t) for t in tags if t] if isinstance(tags, list) else []
        extracted['tag_count'] = len(extracted['tags'])
        
        # Intakes/Tenancies
        intakes = data.get('intakes', [])
        extracted['intakes'] = [str(i) for i in intakes if i] if isinstance(intakes, list) else []
        extracted['intake_count'] = len(extracted['intakes'])
        
        # Status flags
        extracted['is_sold_out'] = data.get('isSoldOut', False)
        extracted['is_hot_pick'] = data.get('isHotPick', False)
        
        # ---------------------------------------------------------------------
        # Policies_JSON for University Living
        # ---------------------------------------------------------------------
        try:
            policies = _build_empty_policies()

            # Use payment_details + cancellation policy text from UL
            # IMPORTANT: Do NOT use about_property - it contains "What We Love" marketing content
            payment_details = extracted.get('payment_details', {})
            cancel_small = payment_details.get('cancellation_policy', '') or ''
            cancel_days = payment_details.get('cooling_off_days')

            # Build payment_info text from structured payment_details (section-specific)
            # This represents the "Payment Info" section on the webpage
            payment_info_parts = []
            # Include the raw booking_procedure text first (richest sentence-level info)
            if payment_details.get('booking_procedure'):
                payment_info_parts.append(str(payment_details['booking_procedure']))
            if payment_details.get('payment_type'):
                payment_info_parts.append(str(payment_details['payment_type']))
            if payment_details.get('installment_options'):
                inst_options = payment_details['installment_options']
                if isinstance(inst_options, list):
                    inst_str = ', '.join(str(x) for x in inst_options)
                    payment_info_parts.append(f"The rent may be paid either in full or in {inst_str} instalments")
                else:
                    payment_info_parts.append(f"Instalment options: {inst_options}")
            if payment_details.get('payment_methods'):
                methods = payment_details['payment_methods']
                if isinstance(methods, list):
                    methods_str = ', '.join(methods)
                    payment_info_parts.append(f"The rent may be paid via {methods_str}")
                else:
                    payment_info_parts.append(f"Payment methods: {methods}")
            if payment_details.get('deposit'):
                deposit = payment_details['deposit']
                deposit_str = str(deposit) if not isinstance(deposit, dict) else f"£{deposit.get('amount', deposit)}"
                payment_info_parts.append(f"A security deposit of {deposit_str} must be paid in advance to confirm the booking")
            if payment_details.get('guarantor_required') is False:
                payment_info_parts.append("without UK guarantor")
            payment_info_text = "\n".join(payment_info_parts)
            
            # For backward compatibility with existing keyword searches, keep combined_text for cancellation only
            # But exclude about_property (which contains marketing content)
            # Only use cancellation_policy section text
            cancel_lower = cancel_small.lower() if cancel_small else ''

            # Payment policies - use unified detector if available, otherwise legacy keyword matching
            # IMPORTANT: Search ONLY in payment_info section (NOT in about_property marketing content)
            property_features_lower = ' '.join(extracted.get('property_features', [])).lower()
            payment_info_lower = payment_info_text.lower()
            has_no_deposit = 'no deposit' in property_features_lower or 'no deposit required' in payment_info_lower
            has_no_guarantor = 'no guarantor' in property_features_lower or 'no guarantor required' in payment_info_lower
            
            # Use unified detector for payment policies (section-specific search)
            if self.use_unified_detector and self.policy_detector:
                payment_policy_keys = ['security_deposit', 'guarantor_requirement', 'payment_instalment_plan', 
                                      'mode_of_payment', 'advance_rent', 'booking_deposit']
                
                for policy_key in payment_policy_keys:
                    result = self.policy_detector.detect_policy(
                        policy_key=policy_key,
                        platform='universityliving',
                        structured_data={'payment_details': payment_details},
                        policy_text=payment_info_text  # Only payment_info section (NOT about_property)
                    )
                    if result.present:
                        _set_policy_flag(
                            policies, 'payment_policies', policy_key,
                            details=result.details,
                            confidence=result.confidence,
                            source=result.source
                        )
                # Fallback: if unified detector missed obvious phrases in booking_procedure,
                # apply lightweight keyword checks over payment_info_text.
                payment_info_lower = payment_info_text.lower()
                # Booking deposit / security deposit mentioned
                if 'deposit' in payment_info_lower and 'booking' in payment_info_lower:
                    flag = policies['payment_policies'].get('booking_deposit', {})
                    if not isinstance(flag, dict) or not flag.get('present'):
                        details = _find_sentence(payment_info_text, 'deposit') or payment_info_text[:200]
                        _set_policy_flag(policies, 'payment_policies', 'booking_deposit', details)
                if 'deposit' in payment_info_lower and 'required' in payment_info_lower:
                    flag = policies['payment_policies'].get('security_deposit', {})
                    if not isinstance(flag, dict) or not flag.get('present'):
                        details = _find_sentence(payment_info_text, 'deposit') or payment_info_text[:200]
                        _set_policy_flag(policies, 'payment_policies', 'security_deposit', details)
                # Mode of payment (cards / bank transfer)
                if any(k in payment_info_lower for k in ['credit card', 'credit cards', 'debit card', 'debit cards', 'bank transfer', 'bank payment']):
                    flag = policies['payment_policies'].get('mode_of_payment', {})
                    if not isinstance(flag, dict) or not flag.get('present'):
                        details = _find_sentence(payment_info_text, 'credit') or _find_sentence(payment_info_text, 'bank') or payment_info_text[:200]
                        _set_policy_flag(policies, 'payment_policies', 'mode_of_payment', details)
                # Instalment plan
                if 'instalment' in payment_info_lower or 'installment' in payment_info_lower:
                    flag = policies['payment_policies'].get('payment_instalment_plan', {})
                    if not isinstance(flag, dict) or not flag.get('present'):
                        details = _find_sentence(payment_info_text, 'instalment') or payment_info_text[:200]
                        _set_policy_flag(policies, 'payment_policies', 'payment_instalment_plan', details)
            else:
                # Legacy keyword matching (section-specific)
                # Deposit
                if payment_details.get('deposit') and not has_no_deposit:
                    dep = payment_details['deposit']
                    amount = dep if isinstance(dep, str) else dep
                    _set_policy_flag(
                        policies,
                        'payment_policies',
                        'security_deposit',
                        f"Deposit: {amount}",
                    )
                elif has_no_deposit:
                    # Explicitly no deposit required
                    _set_policy_flag(policies, 'payment_policies', 'security_deposit', 'No Deposit Required')
                
                # Guarantor - search ONLY in payment_info section
                if payment_details.get('guarantor_required') is True or (payment_details.get('guarantor_required') is None and not has_no_guarantor):
                    details = _find_sentence(payment_info_text, 'guarantor') or 'Guarantor required'
                    _set_policy_flag(policies, 'payment_policies', 'guarantor_requirement', details)
                elif has_no_guarantor or payment_details.get('guarantor_required') is False:
                    _set_policy_flag(policies, 'payment_policies', 'guarantor_requirement', 'No Guarantor Required')

                # Instalments - search ONLY in payment_info section (NOT in about_property marketing content)
                if payment_details.get('installment_options'):
                    inst_options = payment_details['installment_options']
                    if isinstance(inst_options, list):
                        details = f"Installment options: {', '.join(str(x) for x in inst_options)}"
                    else:
                        details = f"Installment options: {inst_options}"
                    _set_policy_flag(policies, 'payment_policies', 'payment_instalment_plan', details)
                elif 'instalment' in payment_info_lower or 'installment' in payment_info_lower:
                    # Extract instalment info from payment_info text only
                    instalment_patterns = [
                        r'(?:paid in|can be paid in|paid via)\s+(\d+)\s*(?:,|\s+or\s+)\s*(\d+)\s*(?:,|\s+or\s+)?\s*(\d+)?\s*instalment',
                        r'(\d+)\s*(?:,|\s+or\s+)\s*(\d+)\s*(?:,|\s+or\s+)?\s*(\d+)?\s*instalment',
                    ]
                    for pattern in instalment_patterns:
                        instalment_match = re.search(pattern, payment_info_lower, re.IGNORECASE)
                        if instalment_match:
                            instalments = [g for g in instalment_match.groups() if g]
                            details = f"Instalment options: {', '.join(instalments)}"
                            _set_policy_flag(policies, 'payment_policies', 'payment_instalment_plan', details)
                            break
                    else:
                        # Fallback: just mention instalments are available
                        _set_policy_flag(policies, 'payment_policies', 'payment_instalment_plan', _find_sentence(payment_info_text, 'instalment'))

                # Payment methods - search ONLY in payment_info section (NOT in about_property)
                if payment_details.get('payment_type') or payment_details.get('payment_methods'):
                    details = _find_sentence(payment_info_text, 'payment') or str(payment_details.get('payment_type', ''))
                    _set_policy_flag(policies, 'payment_policies', 'mode_of_payment', details)
                elif 'credit card' in payment_info_lower or 'debit card' in payment_info_lower or 'bank transfer' in payment_info_lower or 'bank payment' in payment_info_lower:
                    payment_methods_text = _find_sentence(payment_info_text, 'payment') or _find_sentence(payment_info_text, 'card') or _find_sentence(payment_info_text, 'transfer')
                    _set_policy_flag(policies, 'payment_policies', 'mode_of_payment', payment_methods_text)

                # Advance rent - search ONLY in payment_info section
                if payment_details.get('display_price') or payment_details.get('min_price'):
                    if any(phrase in payment_info_lower for phrase in ['first rent payment', 'pay 1st rent', 'advance rent']):
                        _set_policy_flag(
                            policies,
                            'payment_policies',
                            'advance_rent',
                            _find_sentence(payment_info_text, 'rent'),
                        )

            # Cancellation policies - use unified detector if available, otherwise legacy keyword matching
            # IMPORTANT: Search ONLY in cancellation_policy section (NOT in about_property marketing content)
            # Only use cancel_small (cancellation_policy section text)
            
            cancellation_policy_keys = [
                'no_visa_no_pay', 'no_place_no_pay', 'cooling_off_period',
                'course_cancelled', 'covid_19_policy', 'deferring_studies',
                'early_termination', 'extenuating_circumstances', 'replacement_tenant_found',
                'travel_restrictions', 'university_intake_delayed', 'refund_guarantees_time_limit'
            ]
            
            if self.use_unified_detector and self.policy_detector:
                # Use unified detector for all cancellation policies (section-specific search)
                for policy_key in cancellation_policy_keys:
                    result = self.policy_detector.detect_policy(
                        policy_key=policy_key,
                        platform='universityliving',
                        policy_text=cancel_small  # Only cancellation_policy section (NOT about_property)
                    )
                    if result.present:
                        _set_policy_flag(
                            policies, 'cancellation_policies', policy_key,
                            details=result.details,
                            confidence=result.confidence,
                            source=result.source
                        )
            else:
                # Legacy keyword matching (section-specific)
                # Cooling off period - check for days or text mentions in cancellation_policy section only
                if cancel_days is not None or 'cooling off' in cancel_lower or 'cooling-off' in cancel_lower or 'initial cancellation period' in cancel_lower:
                    cooling_text = _find_sentence(cancel_small, 'cooling')
                    if cancel_days:
                        cooling_text = f"{cooling_text} ({cancel_days} days)" if cooling_text else f"Cooling-off period: {cancel_days} days"
                    _set_policy_flag(
                        policies,
                        'cancellation_policies',
                        'cooling_off_period',
                        cooling_text or 'Cooling-off period available',
                    )

                # No Visa No Pay - search ONLY in cancellation_policy section
                if 'no visa no pay' in cancel_lower or 'visa refusal' in cancel_lower or 'visa refused' in cancel_lower:
                    visa_text = _find_sentence(cancel_small, 'visa')
                    _set_policy_flag(
                        policies,
                        'cancellation_policies',
                        'no_visa_no_pay',
                        visa_text or 'No Visa No Pay',
                    )

                # No Place No Pay - search ONLY in cancellation_policy section
                if 'no place no pay' in cancel_lower or 'no student status' in cancel_lower or 'declined a place' in cancel_lower:
                    place_text = _find_sentence(cancel_small, 'no place') or _find_sentence(cancel_small, 'place')
                    _set_policy_flag(
                        policies,
                        'cancellation_policies',
                        'no_place_no_pay',
                        place_text or 'No Place No Pay',
                    )

                # Replacement tenant - search ONLY in cancellation_policy section
                if any(phrase in cancel_lower for phrase in ['replacement', 'find another tenant', 'replacement resident']):
                    _set_policy_flag(
                        policies,
                        'cancellation_policies',
                        'replacement_tenant_found',
                        _find_sentence(cancel_small, 'replacement'),
                    )

                if 'covid' in cancel_lower or 'covid-19' in cancel_lower:
                    _set_policy_flag(
                        policies,
                        'cancellation_policies',
                        'covid_19_policy',
                        _find_sentence(cancel_small, 'covid'),
                    )

                if any(phrase in cancel_lower for phrase in ['refund within', 'full refund']):
                    _set_policy_flag(
                        policies,
                        'cancellation_policies',
                        'refund_guarantees_time_limit',
                        _find_sentence(cancel_small, 'refund'),
                    )

            if cancel_small and not any(
                flag.get('present')
                for flag in policies['cancellation_policies'].values()
                if isinstance(flag, dict)
            ):
                _set_policy_flag(
                    policies,
                    'cancellation_policies',
                    'cancellation_others',
                    cancel_small[:600],
                )

            # UL doesn't expose detailed named house rules consistently; leave house_rules as default for now

            extracted['policies'] = policies
        except Exception as e:
            # CRITICAL: Always set empty policies dict to prevent downstream errors
            self.logger.error(f"Failed to build University Living policies JSON: {e}")
            self.logger.warning("Setting empty policies structure to prevent downstream errors")
            extracted['policies'] = _build_empty_policies()

        return extracted
    
    def _extract_uhomes_api(self, api_data: Dict[str, Any]) -> Dict[str, Any]:
        """Extract data from UHomes API response"""
        extracted = {}
        
        switch = api_data.get('switch', {})
        house = api_data.get('house', {})
        location = api_data.get('location', {})
        tips = api_data.get('tips', {})
        
        # Images (from media array and media.images)
        all_images = []
        
        # Extract from media array (type: "image")
        media_array = api_data.get('media', [])
        for media_item in media_array:
            if media_item.get('type') == 'image' and media_item.get('items'):
                for img_item in media_item.get('items', []):
                    media_img = img_item.get('media_img', {})
                    if media_img.get('path'):
                        all_images.append(media_img)
        
        # Also check media.images for backward compatibility
        media = api_data.get('media', {})
        if isinstance(media, dict):
            images = media.get('images', [])
            if isinstance(images, list):
                all_images.extend(images)
        
        extracted['images'] = all_images
        extracted['image_count'] = len(all_images)
        # Extract image URLs from all possible fields
        image_urls = []
        for img in all_images:
            if isinstance(img, dict):
                url = img.get('url') or img.get('src') or img.get('path', '')
                if url:
                    image_urls.append(url)
        extracted['image_urls'] = image_urls
        
        # Videos (from multiple sources)
        digital_videos = tips.get('digital_human_videos', {})
        videos = []
        if digital_videos and digital_videos.get('items'):
            videos.extend(digital_videos.get('items', []))
        
        # Extract from media array
        media_array = api_data.get('media', [])
        for media_item in media_array:
            if media_item.get('type') == 'video' and media_item.get('items'):
                videos.extend(media_item.get('items', []))
        
        # Extract from room types
        room_types_data = api_data.get('room_types', {})
        room_type_items = room_types_data.get('room_type_items', [])
        for room_item in room_type_items:
            media = room_item.get('media', {})
            video_items = media.get('video', [])
            if video_items:
                videos.extend(video_items)
        
        extracted['videos'] = videos
        extracted['video_count'] = len(videos)
        extracted['video_urls'] = [v.get('video_url', '') or (v.get('media_video', {}) or {}).get('video_url', '') for v in videos if v.get('video_url') or (v.get('media_video', {}) or {}).get('video_url')]
        extracted['has_video_tour'] = bool(switch.get('is_has_video', 0)) or len(videos) > 0
        extracted['has_live_video_tour'] = bool(switch.get('is_live_video_tour', 0))
        extracted['on_site_video'] = bool(switch.get('on_site_video', 0))
        
        # Virtual Tours (360°/VR) from room types
        has_360_tour = False
        vr_link_count = 0
        for room_item in room_type_items:
            media = room_item.get('media', {})
            media_meta = media.get('meta', {})
            if media_meta.get('vr_link_count', 0) > 0:
                has_360_tour = True
                vr_link_count += media_meta.get('vr_link_count', 0)
        
        extracted['has_360_tour'] = has_360_tour
        extracted['vr_link_count'] = vr_link_count
        
        # Hero Section Features
        extracted['has_map'] = bool(house.get('staticmap_image'))
        extracted['has_map_toggle'] = bool(house.get('staticmap_image'))
        extracted['has_street_view'] = bool(location.get('street_view_lat') and location.get('street_view_lng'))
        extracted['has_price_display'] = bool(house.get('rent_amount'))
        
        # Links (extract from about text HTML)
        from html.parser import HTMLParser
        
        class LinkExtractor(HTMLParser):
            def __init__(self):
                super().__init__()
                self.links = []
            def handle_starttag(self, tag, attrs):
                if tag == 'a':
                    for attr_name, attr_value in attrs:
                        if attr_name == 'href' and attr_value:
                            self.links.append(attr_value)
        
        about = api_data.get('about', {})
        all_links = []
        if isinstance(about, dict):
            about_text = about.get('text', '')
            if about_text:
                extractor = LinkExtractor()
                try:
                    extractor.feed(about_text)
                    all_links = extractor.links
                except:
                    pass
        extracted['links'] = list(set(all_links))
        extracted['link_count'] = len(extracted['links'])
        
        # Features/Amenities
        features = api_data.get('features', [])
        if isinstance(features, list):
            # ALL amenities (no filter)
            all_amenities = []
            seen_all = set()  # Track duplicates (case-insensitive)
            for feature in features:
                name = feature.get('name', '').strip()
                if name:
                    name_lower = name.lower()
                    if name_lower not in seen_all:
                        seen_all.add(name_lower)
                        all_amenities.append(name)
            
            # Property-level amenities only (exclude room-level: Kitchen/Bedroom/Bathroom/General)
            # Property-level sub_types: 11 (Safety), 55 (Property Services), 56 (Shared Community),
            # 57 (Fitness & Recreation), 58 (Outdoor Features)
            property_level_subtypes = [11, 55, 56, 57, 58]
            amenities = []
            seen_names = set()  # Track duplicates (case-insensitive)
            
            for feature in features:
                sub_type = feature.get('sub_type')
                if sub_type in property_level_subtypes:
                    name = feature.get('name', '').strip()
                    if name:
                        name_lower = name.lower()
                        if name_lower not in seen_names:
                            seen_names.add(name_lower)
                            amenities.append(name)
            
            # Store both property-level and all amenities
            extracted['amenities'] = amenities
            extracted['amenity_count'] = len(amenities)
            extracted['all_amenities'] = all_amenities
            extracted['all_amenity_count'] = len(all_amenities)
        
        # FAQs - check multiple possible locations
        faqs = []
        # Check 'faq' key first
        if api_data.get('faq'):
            faqs = api_data.get('faq', [])
        # Check 'features_faq' if 'faq' is empty
        elif api_data.get('features_faq'):
            faqs = api_data.get('features_faq', [])
        
        if isinstance(faqs, list) and len(faqs) > 0:
            extracted['faqs'] = faqs
            extracted['faq_count'] = len(faqs)
            extracted['faq_questions'] = [
                f.get('question') or f.get('title', '') 
                for f in faqs 
                if f.get('question') or f.get('title')
            ]
        else:
            extracted['faqs'] = []
            extracted['faq_count'] = 0
            extracted['faq_questions'] = []
        
        # Offers (from promotion + media_bottom)
        promotions = api_data.get('promotion', [])
        media_bottom = tips.get('media_bottom', [])
        
        all_offers = []
        if isinstance(promotions, list):
            all_offers.extend(promotions)
        
        for offer in media_bottom:
            offer_amount = offer.get('offer_amount', {})
            all_offers.append({
                'name': offer.get('desc', 'Exclusive Offer'),
                'description': f"Up to {offer_amount.get('abbr', '£')}{offer_amount.get('amount', '')}",
                'type': offer.get('type', 'exclusive_offer')
            })
        
        extracted['offers'] = all_offers
        extracted['offer_count'] = len(all_offers)
        extracted['offer_names'] = [o.get('title') or o.get('name', '') for o in all_offers if o.get('title') or o.get('name')]
        
        # Payment Details
        fees = api_data.get('fees', {})
        installment_data = api_data.get('installment', [])
        
        payment_details = {
            'installment_options': [],
            'payment_methods': [],
            'guarantor_required': False,
            'deposit': None,
            'other_fees': []
        }
        
        # Extract installment options
        if installment_data:
            for inst in installment_data:
                inst_count = inst.get('installment_count', 0)
                if inst_count > 0 and inst_count not in payment_details['installment_options']:
                    payment_details['installment_options'].append(inst_count)
                if inst.get('guarantor', 0) > 0:
                    payment_details['guarantor_required'] = True
        
        if house.get('installment_count', 0) > 0:
            if house.get('installment_count') not in payment_details['installment_options']:
                payment_details['installment_options'].append(house.get('installment_count'))
        
        # Check cancellation/refund policy text for guarantor mentions (if not already found)
        if not payment_details['guarantor_required']:
            rules = api_data.get('rules', [])
            for rule in rules:
                # Check cancellation policies
                if rule.get('policy_type') == 'cancel':
                    policy_text_obj = rule.get('policy_text', {})
                    policy_text = policy_text_obj.get('text', '') if isinstance(policy_text_obj, dict) else (policy_text_obj if isinstance(policy_text_obj, str) else '')
                    if policy_text and 'guarantor' in policy_text.lower():
                        text_lower = policy_text.lower()
                        
                        # Check for negative phrases first
                        negative_phrases = ['no guarantor', 'guarantor not required', 'guarantor not needed', 
                                          'not require a guarantor', 'guarantor: not', 'guarantor not',
                                          'is not required', 'not required', 'does not require']
                        has_negative = any(phrase in text_lower for phrase in negative_phrases)
                        
                        if has_negative:
                            payment_details['guarantor_required'] = False
                            sentences = [s.strip() for s in policy_text.split('.') if 'guarantor' in s.lower()]
                            payment_details['guarantor_details'] = {
                                'source': 'cancellation_policy',
                                'text': '. '.join(sentences[:2]) if sentences else policy_text[:300],
                                'note': 'Explicitly states no guarantor required'
                            }
                            break
                        else:
                            # Check for positive phrases
                            positive_phrases = ['guarantor must', 'guarantor is required', 'guarantor required', 
                                               'must sign', 'guarantor and', 'guarantor will']
                            has_positive = any(phrase in text_lower for phrase in positive_phrases)
                            
                            if has_positive:
                                payment_details['guarantor_required'] = True
                                sentences = [s.strip() for s in policy_text.split('.') if 'guarantor' in s.lower()]
                                payment_details['guarantor_details'] = {
                                    'source': 'cancellation_policy',
                                    'text': '. '.join(sentences[:3]) if sentences else policy_text[:500],
                                    'note': 'Extracted from cancellation policy text'
                                }
                                break
                            else:
                                # Mentioned but unclear
                                payment_details['guarantor_required'] = None
                                sentences = [s.strip() for s in policy_text.split('.') if 'guarantor' in s.lower()]
                                payment_details['guarantor_details'] = {
                                    'source': 'cancellation_policy',
                                    'text': '. '.join(sentences[:2]) if sentences else policy_text[:300],
                                    'note': 'Guarantor mentioned but requirement unclear - needs review'
                                }
                                break
                
                # Check refund policies (if separate)
                if rule.get('policy_type') == 'refund':
                    policy_text_obj = rule.get('policy_text', {})
                    policy_text = policy_text_obj.get('text', '') if isinstance(policy_text_obj, dict) else (policy_text_obj if isinstance(policy_text_obj, str) else '')
                    if policy_text and 'guarantor' in policy_text.lower():
                        text_lower = policy_text.lower()
                        negative_phrases = ['no guarantor', 'guarantor not required', 'guarantor not needed']
                        positive_phrases = ['guarantor must', 'guarantor is required', 'guarantor required']
                        
                        has_negative = any(phrase in text_lower for phrase in negative_phrases)
                        has_positive = any(phrase in text_lower for phrase in positive_phrases)
                        
                        if has_negative:
                            payment_details['guarantor_required'] = False
                            break
                        elif has_positive:
                            payment_details['guarantor_required'] = True
                            sentences = [s.strip() for s in policy_text.split('.') if 'guarantor' in s.lower()]
                            payment_details['guarantor_details'] = {
                                'source': 'refund_policy',
                                'text': '. '.join(sentences[:3]) if sentences else policy_text[:500]
                            }
                            break
        
        payment_details['payment_method_ids'] = house.get('payment_method', [])
        
        # Extract deposit
        if fees.get('deposit'):
            deposit = fees['deposit'].get('amount', {})
            if deposit:
                payment_details['deposit'] = {
                    'amount': deposit.get('amount', ''),
                    'currency': deposit.get('abbr', '£')
                }
        
        # Extract other fees
        other_fees = fees.get('other_fees', [])
        for fee in other_fees:
            fee_amount = fee.get('amount', {})
            payment_details['other_fees'].append({
                'title': fee.get('title', ''),
                'amount': fee_amount.get('amount', '') if isinstance(fee_amount, dict) else '',
                'currency': fee_amount.get('abbr', '£') if isinstance(fee_amount, dict) else '£'
            })
        
        extracted['payment_details'] = payment_details
        
        # About
        if isinstance(about, dict):
            about_text = about.get('text_strip_html', '')
            if about_text:
                extracted['about_property'] = about_text
                extracted['about_word_count'] = len(about_text.split())
        
        # House/Pricing
        if isinstance(house, dict):
            rent_amount = house.get('rent_amount', {})
            if isinstance(rent_amount, dict):
                extracted['pricing'] = rent_amount
                extracted['has_pricing'] = bool(rent_amount.get('amount'))
        
        # Rules
        rules = api_data.get('rules', [])
        if isinstance(rules, list):
            extracted['property_rules'] = rules
            extracted['rule_count'] = len(rules)
        
        # Nearby
        nearby = api_data.get('nearby', [])
        if isinstance(nearby, list):
            extracted['nearby_properties'] = nearby
            extracted['nearby_count'] = len(nearby)
        
        # Nearby Properties (also check tips)
        nearby_props = api_data.get('nearby_properties', [])
        if not nearby_props:
            nearby_props = tips.get('similar_properties', [])
        extracted['nearby_properties'] = nearby_props if isinstance(nearby_props, list) else []
        extracted['nearby_property_count'] = len(extracted['nearby_properties'])
        
        # Room Types (from room_type_items)
        room_types_list = []
        for room_item in room_type_items:
            room_type = room_item.get('room_type', {})
            media = room_item.get('media', {})
            media_meta = media.get('meta', {})
            
            room_types_list.append({
                'name': room_type.get('name', ''),
                'type_id': room_type.get('type_id', ''),
                'price': room_type.get('rent_amount', {}).get('amount', ''),
                'currency': room_type.get('rent_amount', {}).get('abbr', '£'),
                'area_sqm': room_type.get('area_sqm', {}),
                'bed_count': room_type.get('bed_count', ''),
                'bathroom_count': room_type.get('bathroom_count', ''),
                'has_360_tour': media_meta.get('vr_link_count', 0) > 0,
                'image_count': media_meta.get('image_count', 0),
                'video_count': media_meta.get('video_count', 0)
            })
        
        extracted['room_types'] = room_types_list
        extracted['room_type_count'] = len(room_types_list)
        extracted['room_type_names'] = [r.get('name', '') for r in room_types_list if r.get('name')]
        extracted['has_room_prices'] = any(r.get('price') for r in room_types_list)
        extracted['has_room_sizes'] = any(r.get('area_sqm') for r in room_types_list)
        
        # Reviews
        reviews = api_data.get('reviews', {})
        if isinstance(reviews, dict) and reviews.get('review_count') is not None:
            extracted['review_count'] = reviews.get('review_count', 0)
            extracted['has_reviews'] = extracted['review_count'] > 0
            extracted['avg_score'] = reviews.get('avg_score')
            extracted['score_desc'] = reviews.get('score_desc')
        else:
            extracted['review_count'] = 0
            extracted['has_reviews'] = False
        
        # ---------------------------------------------------------------------
        # Policies_JSON for UHomes
        # ---------------------------------------------------------------------
        try:
            policies = _build_empty_policies()

            # Payment-side signals
            pd = extracted.get('payment_details', {})
            rules = api_data.get('rules', []) or []

            # Build section-specific policy text for payment and cancellation policies
            # IMPORTANT: Use section-specific search (not combined all rules) for better accuracy
            combined_policy_text_parts: List[str] = []
            payment_rules_text_parts: List[str] = []  # Section-specific for payment policies
            
            for rule in rules:
                policy_type = rule.get('policy_type', '').lower()
                policy_text_obj = rule.get('policy_text', {})
                if isinstance(policy_text_obj, dict):
                    txt = policy_text_obj.get('text', '')
                else:
                    txt = policy_text_obj if isinstance(policy_text_obj, str) else ''
                if txt:
                    combined_policy_text_parts.append(txt)
                    # For payment policies, prefer rules with policy_type='payment' or rules from Fees section
                    # If no policy_type, include all rules (backward compatibility)
                    if not policy_type or policy_type in ['payment', 'fee', 'fees']:
                        payment_rules_text_parts.append(txt)
            
            combined_policy_text = "\n".join(combined_policy_text_parts)
            payment_rules_text = "\n".join(payment_rules_text_parts) if payment_rules_text_parts else combined_policy_text
            combined_lower = combined_policy_text.lower()
            payment_rules_lower = payment_rules_text.lower()

            # Payment policies - use unified detector if available
            # IMPORTANT: Search in payment-specific rules (Fees section) when available, fallback to all rules
            if self.use_unified_detector and self.policy_detector:
                # Use unified detector for payment policies
                payment_policy_keys = ['security_deposit', 'guarantor_requirement', 'payment_instalment_plan', 
                                      'mode_of_payment', 'advance_rent', 'booking_deposit']
                
                for policy_key in payment_policy_keys:
                    result = self.policy_detector.detect_policy(
                        policy_key=policy_key,
                        platform='uhomes',
                        structured_data={'payment_details': pd},
                        policy_text=payment_rules_text  # Section-specific: Fees section rules only
                    )
                    if result.present:
                        _set_policy_flag(
                            policies, 'payment_policies', policy_key,
                            details=result.details,
                            confidence=result.confidence,
                            source=result.source
                        )
            else:
                # Legacy detection (fallback)
                if pd.get('deposit'):
                    dep = pd['deposit']
                    details = f"Deposit: {dep.get('currency', '£')}{dep.get('amount', '')}"
                    _set_policy_flag(policies, 'payment_policies', 'security_deposit', details)

                if pd.get('guarantor_required') is not None:
                    gd = pd.get('guarantor_details', {})
                    # Search in payment-specific rules (Fees section) first
                    details = gd.get('text') or _find_sentence(payment_rules_text, 'guarantor') or _find_sentence(combined_policy_text, 'guarantor')
                    _set_policy_flag(policies, 'payment_policies', 'guarantor_requirement', details)

                if pd.get('installment_options'):
                    details = f"Installment options: {pd['installment_options']}"
                    _set_policy_flag(policies, 'payment_policies', 'payment_instalment_plan', details)

                if pd.get('payment_method_ids'):
                    _set_policy_flag(
                        policies,
                        'payment_policies',
                        'mode_of_payment',
                        f"Payment method IDs: {pd['payment_method_ids']}",
                    )

                # Advance rent - search in payment-specific rules (Fees section) first
                if any(phrase in payment_rules_lower for phrase in ['first rent payment', 'advance rent', 'first installment before']):
                    _set_policy_flag(
                        policies,
                        'payment_policies',
                        'advance_rent',
                        _find_sentence(payment_rules_text, 'rent') or _find_sentence(combined_policy_text, 'rent'),
                    )

            # Cancellation policies - use unified detector if available
            cancellation_policy_keys = [
                'no_visa_no_pay', 'no_place_no_pay', 'cooling_off_period',
                'replacement_tenant_found', 'covid_19_policy', 'refund_guarantees_time_limit'
            ]
            
            if self.use_unified_detector and self.policy_detector:
                # Extract cancellation policy text from rules
                cancel_rules_text = ""
                for rule in rules:
                    if rule.get('policy_type') == 'cancel':
                        policy_text_obj = rule.get('policy_text', {})
                        if isinstance(policy_text_obj, dict):
                            txt = policy_text_obj.get('text', '')
                        else:
                            txt = policy_text_obj if isinstance(policy_text_obj, str) else ''
                        if txt:
                            cancel_rules_text += txt + "\n"
                
                # Use unified detector for all cancellation policies
                for policy_key in cancellation_policy_keys:
                    result = self.policy_detector.detect_policy(
                        policy_key=policy_key,
                        platform='uhomes',
                        policy_text=cancel_rules_text or combined_policy_text
                    )
                    if result.present:
                        _set_policy_flag(
                            policies, 'cancellation_policies', policy_key,
                            details=result.details,
                            confidence=result.confidence,
                            source=result.source
                        )
            else:
                # Legacy detection (fallback)
                for rule in rules:
                    if rule.get('policy_type') != 'cancel':
                        continue
                    policy_text_obj = rule.get('policy_text', {})
                    if isinstance(policy_text_obj, dict):
                        txt = policy_text_obj.get('text', '')
                    else:
                        txt = policy_text_obj if isinstance(policy_text_obj, str) else ''
                    if not txt:
                        continue
                    lower = txt.lower()

                    if 'no visa no pay' in lower or ('visa' in lower and 'refund' in lower):
                        _set_policy_flag(policies, 'cancellation_policies', 'no_visa_no_pay', _find_sentence(txt, 'visa'))
                    if 'no place no pay' in lower or ('offer' in lower and 'place' in lower):
                        _set_policy_flag(policies, 'cancellation_policies', 'no_place_no_pay', _find_sentence(txt, 'place'))
                    if 'cooling off' in lower or 'cooling-off' in lower:
                        _set_policy_flag(policies, 'cancellation_policies', 'cooling_off_period', _find_sentence(txt, 'cooling'))
                    if 'replacement' in lower or 'find another tenant' in lower:
                        _set_policy_flag(policies, 'cancellation_policies', 'replacement_tenant_found', _find_sentence(txt, 'replacement'))
                    if 'covid' in lower or 'covid-19' in lower:
                        _set_policy_flag(policies, 'cancellation_policies', 'covid_19_policy', _find_sentence(txt, 'covid'))
                    if 'refund within' in lower or 'full refund' in lower:
                        _set_policy_flag(policies, 'cancellation_policies', 'refund_guarantees_time_limit', _find_sentence(txt, 'refund'))

            if combined_policy_text and not any(
                flag.get('present')
                for flag in policies['cancellation_policies'].values()
                if isinstance(flag, dict)
            ):
                _set_policy_flag(
                    policies,
                    'cancellation_policies',
                    'cancellation_others',
                    combined_policy_text[:600],
                )

            # Other fees mapping from fees.other_fees
            # NOTE: security_deposit and advance_rent are NOT other_fees - they belong to payment_policies only
            # This prevents double-counting and maintains policy key consistency
            other_fees = pd.get('other_fees', []) or []
            other_text = " ".join(fee.get('title', '') for fee in other_fees if isinstance(fee, dict))
            other_lower = other_text.lower()
            
            # REMOVED: security_deposit and advance_rent from other_fees
            # These are payment policies, not other fees, to maintain policy key consistency
            # They are already handled in payment_policies section above (lines 2459-2488)
            
            # Check each fee individually for better accuracy
            for fee in other_fees:
                if not isinstance(fee, dict):
                    continue
                fee_title = (fee.get('title', '') or '').lower()
                fee_text = str(fee.get('tips', '') or '')
                
                if 'gym' in fee_title:
                    _set_policy_flag(policies, 'other_fees', 'gym_fees', fee.get('title', '') + ' ' + fee_text)
                elif 'application' in fee_title:
                    _set_policy_flag(policies, 'other_fees', 'application_fee', fee.get('title', '') + ' ' + fee_text)
                elif 'parking' in fee_title:
                    _set_policy_flag(policies, 'other_fees', 'parking_fee', fee.get('title', '') + ' ' + fee_text)
                elif 'pet fee' in fee_title or ('pet' in fee_title and 'fee' in fee_title):
                    _set_policy_flag(policies, 'other_fees', 'pet_fee', fee.get('title', '') + ' ' + fee_text)
                elif 'pet rent' in fee_title:
                    _set_policy_flag(policies, 'other_fees', 'pet_rent', fee.get('title', '') + ' ' + fee_text)
                elif 'utility' in fee_title:
                    _set_policy_flag(policies, 'other_fees', 'utility_package_fee', fee.get('title', '') + ' ' + fee_text)
                elif 'admin' in fee_title or 'administration' in fee_title:
                    _set_policy_flag(policies, 'other_fees', 'administration_fee', fee.get('title', '') + ' ' + fee_text)
                elif 'lease' in fee_title and 'guarantee' in fee_title:
                    _set_policy_flag(policies, 'other_fees', 'lease_guarantee_service_fee', fee.get('title', '') + ' ' + fee_text)
                elif fee_title:  # Any other fee
                    _set_policy_flag(policies, 'other_fees', 'other_fees', fee.get('title', '') + ' ' + fee_text)

            # House Rules - extract from rules array (non-cancellation rules)
            # Also check tips and payment_details for house rules
            tips_rules_text = ""
            if isinstance(tips, dict):
                tips_rules_text = " ".join(str(v) for k, v in tips.items() if k not in ['installment_remind'] and v)
            
            # Combine all rule texts for comprehensive checking
            # Include ALL rules (cancellation and non-cancellation) for house rules detection
            # because house rules can be mentioned in cancellation policy text too
            all_rules_text = ""
            house_rules_text = ""  # Separate text for house rules detection
            
            for rule in rules:
                policy_type = rule.get('policy_type', '').lower()
                policy_name = rule.get('policy_name', '').lower()  # Some rules might have a name field
                policy_text_obj = rule.get('policy_text', {})
                if isinstance(policy_text_obj, dict):
                    txt = policy_text_obj.get('text', '')
                else:
                    txt = policy_text_obj if isinstance(policy_text_obj, str) else ''
                if txt:
                    # Include all rules for house rules detection (house rules can be in any policy text)
                    all_rules_text += txt + " "
                    # Also check policy_name for house rule keywords
                    if policy_name:
                        all_rules_text += policy_name + " "
                        house_rules_text += policy_name + " " + txt + " "
                    else:
                        house_rules_text += txt + " "
            
            # Add tips text
            if tips_rules_text:
                all_rules_text += tips_rules_text + " "
                house_rules_text += tips_rules_text + " "
            
            all_rules_lower = all_rules_text.lower()
            house_rules_lower = house_rules_text.lower()
            
            # Extract house rules with comprehensive checking
            # Use house_rules_text for more focused detection (excludes cancellation-only text)
            check_text = house_rules_lower if house_rules_lower else all_rules_lower
            check_text_full = house_rules_text if house_rules_text else all_rules_text
            
            # Use unified detector for house rules if available
            house_rule_keys = [
                'pet_policy', 'renewal_policy', 'early_move_in_policy',
                'refund_policy', 'room_assignment_policy', 'room_change_policy',
                'subletting_policy', 'termination_policy', 'smoking_policy',
                'check_in_guide', 'check_out_guide', 'double_occupancy_policy'
            ]
            
            if self.use_unified_detector and self.policy_detector:
                # Use unified detector for all house rules
                for policy_key in house_rule_keys:
                    result = self.policy_detector.detect_policy(
                        policy_key=policy_key,
                        platform='uhomes',
                        policy_text=check_text_full
                    )
                    if result.present:
                        # Additional context checks for some policies
                        if policy_key == 'refund_policy':
                            # Only set if in house rules context (not cancellation)
                            if 'cancellation' not in check_text:
                                _set_policy_flag(
                                    policies, 'house_rules', policy_key,
                                    details=result.details,
                                    confidence=result.confidence,
                                    source=result.source
                                )
                        elif policy_key == 'termination_policy':
                            # Only set if not cancellation context
                            if 'cancellation' not in check_text:
                                _set_policy_flag(
                                    policies, 'house_rules', policy_key,
                                    details=result.details,
                                    confidence=result.confidence,
                                    source=result.source
                                )
                        else:
                            _set_policy_flag(
                                policies, 'house_rules', policy_key,
                                details=result.details,
                                confidence=result.confidence,
                                source=result.source
                            )
            else:
                # Legacy detection (fallback)
                # Pet Policy - check for "No Pet" or pet policy mentions
                if 'no pet' in check_text or ('pet' in check_text and 'policy' in check_text and 'fee' not in check_text and 'rent' not in check_text):
                    pet_text = _find_sentence(check_text_full, 'pet') or 'Pet Policy'
                    _set_policy_flag(policies, 'house_rules', 'pet_policy', pet_text)
                
                # Renewal Policy
                if 'renewal' in check_text and ('policy' in check_text or 're-book' in check_text or 'rebook' in check_text or 'student portal' in check_text):
                    renewal_text = _find_sentence(check_text_full, 'renewal') or 'Renewal Policy'
                    _set_policy_flag(policies, 'house_rules', 'renewal_policy', renewal_text)
                
                # Early Move-in Policy
                if 'early move in' in check_text or 'early move-in' in check_text or 'early check' in check_text or 'early check-in' in check_text or \
                   'early check in' in check_text or 'inquiry' in check_text and 'early' in check_text:
                    early_text = _find_sentence(check_text_full, 'early') or 'Early Move-in Policy'
                    _set_policy_flag(policies, 'house_rules', 'early_move_in_policy', early_text)
                
                # Refund Policy - check for refund in house rules context
                if 'refund' in check_text and ('holding fee' in check_text or 'deposit' in check_text or 
                                              'decision making' in check_text or 'decision-making' in check_text or
                                              'prior to' in check_text):
                    refund_text = _find_sentence(check_text_full, 'refund') or 'Refund Policy'
                    _set_policy_flag(policies, 'house_rules', 'refund_policy', refund_text)
                
                # Room Assignment Policy
                if 'room assignment' in check_text or 'allocate rooms' in check_text or \
                   ('select' in check_text and 'room' in check_text and ('yourself' in check_text or 'available' in check_text)) or \
                   'certain room number can be selected' in check_text or 'can select' in check_text:
                    room_assign_text = _find_sentence(check_text_full, 'room assignment') or _find_sentence(check_text_full, 'select') or 'Room Assignment Policy'
                    _set_policy_flag(policies, 'house_rules', 'room_assignment_policy', room_assign_text)
                
                # Room Change Policy
                if 'room change' in check_text or 'change rooms' in check_text or 'change room' in check_text or \
                   'contact the staff' in check_text or 'let us know' in check_text or 'flat mates' in check_text:
                    room_change_text = _find_sentence(check_text_full, 'room change') or _find_sentence(check_text_full, 'change') or 'Room Change Policy'
                    _set_policy_flag(policies, 'house_rules', 'room_change_policy', room_change_text)
                
                # Subletting Policy
                if 'sublett' in check_text or ('replacement tenant' in check_text and ('house' in check_text or 'tenancy' in check_text)) or \
                   'after finding a tenant' in check_text or 'send the information to the apartment' in check_text:
                    sublett_text = _find_sentence(check_text_full, 'sublett') or _find_sentence(check_text_full, 'replacement') or 'Subletting Policy'
                    _set_policy_flag(policies, 'house_rules', 'subletting_policy', sublett_text)
                
                # Termination Policy
                if ('termination' in check_text or 'terminate' in check_text) and 'cancellation' not in check_text:
                    term_text = _find_sentence(check_text_full, 'termin') or 'Termination Policy'
                    _set_policy_flag(policies, 'house_rules', 'termination_policy', term_text)
                
                # Smoking Policy
                if 'no smoking' in check_text or 'smoking is prohibited' in check_text or \
                   ('smoking' in check_text and ('prohibited' in check_text or 'not allowed' in check_text or 'no' in check_text)):
                    smoking_text = _find_sentence(check_text_full, 'smoking') or 'Smoking Policy'
                    _set_policy_flag(policies, 'house_rules', 'smoking_policy', smoking_text)
                
                # Check-in Guide
                if 'check in' in check_text or 'move in instructions' in check_text or 'check-in' in check_text or \
                   'check in guide' in check_text or 'bed, desk and chair' in check_text:
                    checkin_text = _find_sentence(check_text_full, 'check in') or 'Check-in Guide'
                    _set_policy_flag(policies, 'house_rules', 'check_in_guide', checkin_text)
                
                # Check-out Guide
                if 'check out' in check_text or 'move out instructions' in check_text or 'check-out' in check_text or \
                   'checkout' in check_text or 'cleaned and undamaged' in check_text or 'return the room' in check_text or \
                   'last day of the tenancy' in check_text:
                    checkout_text = _find_sentence(check_text_full, 'check out') or 'Check-out Guide'
                    _set_policy_flag(policies, 'house_rules', 'check_out_guide', checkout_text)
                
                # Double Occupancy Policy
                if 'double occupancy' in check_text or 'two people in the same room' in check_text or \
                   ('increase' in check_text and 'per week' in check_text and ('studio' in check_text or 'apartment' in check_text)):
                    double_text = _find_sentence(check_text_full, 'double') or _find_sentence(check_text_full, 'occupancy') or 'Double Occupancy Policy'
                    _set_policy_flag(policies, 'house_rules', 'double_occupancy_policy', double_text)

            extracted['policies'] = policies
        except Exception as e:
            # CRITICAL: Always set empty policies dict to prevent downstream errors
            self.logger.error(f"Failed to build UHomes policies JSON: {e}")
            self.logger.warning("Setting empty policies structure to prevent downstream errors")
            extracted['policies'] = _build_empty_policies()

        return extracted
    
    def _extract_section_from_api(self,
                                 section_name: str,
                                 api_data: Dict[str, Any],
                                 platform: str) -> Dict[str, Any]:
        """Extract section-specific data from API"""
        section_data = {}
        
        if section_name == 'Hero & Media':
            if platform == 'amber':
                images = api_data.get('data', {}).get('images', [])
            else:
                images = api_data.get('media', {}).get('images', [])
            section_data['image_count'] = len(images) if isinstance(images, list) else 0
            section_data['video_count'] = 0  # Would need to check video field
        
        elif section_name == 'Amenities':
            if platform == 'amber':
                features = api_data.get('data', {}).get('features', [])
                amenities = []
                for fg in features:
                    amenities.extend([v.get('name') for v in fg.get('values', []) if v.get('name')])
            else:
                # UHomes: Filter to property-level amenities only
                # Property-level sub_types: 11 (Safety), 55 (Property Services), 56 (Shared Community),
                # 57 (Fitness & Recreation), 58 (Outdoor Features)
                # Exclude: 59 (General), 60 (Kitchen), 61 (Bedroom), 62 (Bathroom)
                features = api_data.get('features', [])
                property_level_subtypes = [11, 55, 56, 57, 58]
                amenities = []
                seen_names = set()  # Track duplicates (case-insensitive)
                
                for feature in features:
                    sub_type = feature.get('sub_type')
                    if sub_type in property_level_subtypes:
                        name = feature.get('name', '').strip()
                        if name:
                            name_lower = name.lower()
                            if name_lower not in seen_names:
                                seen_names.add(name_lower)
                                amenities.append(name)
            section_data['amenity_count'] = len(amenities)
            section_data['amenities'] = amenities
        
        elif section_name == 'FAQs':
            if platform == 'amber':
                faqs = api_data.get('data', {}).get('faqs', [])
            else:
                # Check multiple possible locations for UHomes
                faqs = api_data.get('faq', [])
                if not faqs or len(faqs) == 0:
                    faqs = api_data.get('features_faq', [])
            section_data['faq_count'] = len(faqs) if isinstance(faqs, list) else 0
            section_data['faqs'] = faqs if isinstance(faqs, list) else []
        
        elif section_name == 'Room Types':
            if platform == 'amber':
                rooms = api_data.get('data', {}).get('room_types', [])
            else:
                rooms = []  # UHomes might have different structure
            section_data['room_type_count'] = len(rooms) if isinstance(rooms, list) else 0
            section_data['room_types'] = rooms if isinstance(rooms, list) else []
            section_data['has_prices'] = any(r.get('price') for r in rooms) if isinstance(rooms, list) else False
        
        elif section_name == 'Offers':
            if platform == 'amber':
                offers = api_data.get('data', {}).get('offers', [])
            else:
                offers = api_data.get('promotion', [])
            section_data['offer_count'] = len(offers) if isinstance(offers, list) else 0
            section_data['offers'] = offers if isinstance(offers, list) else []
        
        elif section_name == 'About Property':
            if platform == 'amber':
                descriptions = api_data.get('data', {}).get('description', [])
                about = next((d.get('value', '') for d in descriptions if d.get('name') == 'about'), '')
            else:
                about = api_data.get('about', {}).get('text_strip_html', '')
            section_data['word_count'] = len(about.split()) if about else 0
            section_data['has_content'] = bool(about)
        
        return section_data
    
    def _extract_section_from_markdown(self,
                                      section_name: str,
                                      markdown: str) -> Dict[str, Any]:
        """Extract section-specific data from markdown using patterns"""
        section_data = {}
        
        # Extract section content first
        section_content = self._get_section_content(markdown, section_name)
        
        if not section_content:
            return section_data
        
        # Word count
        section_data['word_count'] = len(section_content.split())
        
        # Image count (markdown images)
        image_pattern = r'!\[.*?\]\(.*?\)'
        images = re.findall(image_pattern, section_content)
        section_data['image_count'] = len(images)
        
        # Link count
        link_pattern = r'\[.*?\]\(https?://.*?\)'
        links = re.findall(link_pattern, section_content)
        section_data['link_count'] = len(links)
        
        # Section-specific extractions
        if section_name == 'Amenities':
            # Look for list items (markdown lists: - item or * item)
            list_pattern = r'^[-*]\s+(.+)$'
            list_items = re.findall(list_pattern, section_content, re.MULTILINE)
            section_data['amenity_count'] = len(list_items)
            section_data['amenities'] = [item.strip() for item in list_items]
        
        elif section_name == 'FAQs':
            # Look for Q: or Question: patterns
            q_pattern = r'(?:Q:|Question:)\s*(.+?)(?:\n|$)'
            questions = re.findall(q_pattern, section_content, re.IGNORECASE | re.MULTILINE)
            section_data['faq_count'] = len(questions)
            section_data['faqs'] = [q.strip() for q in questions]
        
        elif section_name == 'Room Types':
            # Look for room type mentions
            room_pattern = r'\b(?:Studio|Ensuite|1BR|2BR|3BR|Single|Double|Twin|Apartment)\b'
            rooms = re.findall(room_pattern, section_content, re.IGNORECASE)
            section_data['room_type_count'] = len(set(rooms))
            section_data['room_types'] = list(set(rooms))
        
        elif section_name == 'University Links':
            # Look for distance patterns
            distance_pattern = r'[\d.]+\s*(?:mi|km|miles|kilometers)'
            distances = re.findall(distance_pattern, section_content, re.IGNORECASE)
            section_data['has_distances'] = len(distances) > 0
            section_data['distance_count'] = len(distances)
        
        return section_data
    
    def _get_section_content(self, markdown: str, section_name: str) -> str:
        """Extract section content from markdown"""
        # Map section names to patterns
        patterns = {
            'Hero & Media': [r'#\s*(?:Overview|Photos|Videos|Media)', r'^#\s+.+$'],
            'Amenities': [r'#\s*(?:Amenities|Facilities|Features)'],
            'FAQs': [r'#\s*(?:FAQs|FAQ|Questions)'],
            'Room Types': [r'#\s*(?:Room Types|Accommodation)'],
            'Offers': [r'#\s*(?:Offers|Promotions|Deals)'],
            'About Property': [r'#\s*(?:About|Description)'],
            'University Links': [r'#\s*(?:Universities|Location)']
        }
        
        section_patterns = patterns.get(section_name, [])
        
        for pattern in section_patterns:
            match = re.search(pattern, markdown, re.IGNORECASE | re.MULTILINE)
            if match:
                start = match.start()
                # Find next section or end
                next_section = re.search(r'\n#\s+', markdown[start + 100:])
                end = start + 100 + (next_section.start() if next_section else len(markdown) - start)
                return markdown[start:end]
        
        return ""
    
    def merge_extractions(self,
                         api_extracted: Dict[str, Any],
                         markdown_extracted: Dict[str, Any]) -> Dict[str, Any]:
        """
        Smart merge of API and markdown extractions with deduplication
        
        Strategy:
        1. Use API data as primary source (more accurate, structured)
        2. Add Firecrawl/markdown data that's missing from API
        3. Deduplicate intelligently (images by URL, amenities by name, etc.)
        4. Calculate accurate counts from merged unique items
        
        Args:
            api_extracted: Data extracted from API
            markdown_extracted: Data extracted from markdown
            
        Returns:
            Merged extraction with deduplicated, complete data
        """
        merged = {}
        
        # 1. Merge Images (deduplicate by URL)
        api_images = api_extracted.get('images', [])
        markdown_images = markdown_extracted.get('images', []) or []
        
        # Extract URLs from markdown images (format: ![alt](url))
        if isinstance(markdown_images, list):
            markdown_image_urls = []
            for img in markdown_images:
                if isinstance(img, str):
                    # Extract URL from markdown image syntax
                    url_match = re.search(r'\(([^)]+)\)', img)
                    if url_match:
                        markdown_image_urls.append(url_match.group(1))
                else:
                    markdown_image_urls.append(str(img))
        else:
            markdown_image_urls = []
        
        # Normalize API image URLs (handle both strings and dicts)
        api_image_urls = []
        for img in api_images:
            if isinstance(img, dict):
                url = img.get('url') or img.get('src') or img.get('image_url', '')
            else:
                url = str(img)
            if url:
                api_image_urls.append(url)
        
        # Merge and deduplicate images
        all_image_urls = list(set(api_image_urls + markdown_image_urls))
        merged['images'] = all_image_urls
        merged['image_count'] = len(all_image_urls)
        merged['api_image_count'] = len(api_image_urls)
        merged['markdown_image_count'] = len(markdown_image_urls)
        merged['unique_image_count'] = len(all_image_urls)
        
        # 2. Merge Amenities (deduplicate by name, case-insensitive)
        api_amenities = api_extracted.get('amenities', [])
        markdown_amenities = markdown_extracted.get('amenities', []) or []
        
        # Normalize to list of strings
        api_amenity_names = [str(a).strip().lower() for a in api_amenities if a]
        markdown_amenity_names = [str(a).strip().lower() for a in markdown_amenities if a]
        
        # Merge and deduplicate (preserve original case from API first, then markdown)
        amenity_map = {}
        for a in api_amenities:
            if a:
                key = str(a).strip().lower()
                amenity_map[key] = str(a).strip()  # Use API version
        
        for a in markdown_amenities:
            if a:
                key = str(a).strip().lower()
                if key not in amenity_map:  # Only add if not in API
                    amenity_map[key] = str(a).strip()  # Use markdown version
        
        merged['amenities'] = list(amenity_map.values())
        merged['amenity_count'] = len(merged['amenities'])
        merged['api_amenity_count'] = len(api_amenities)
        merged['markdown_amenity_count'] = len(markdown_amenities)
        merged['unique_amenity_count'] = len(merged['amenities'])
        
        # Preserve amenity categories from API (if available)
        if 'amenity_categories' in api_extracted:
            merged['amenity_categories'] = api_extracted['amenity_categories']
        
        # 3. Merge FAQs (deduplicate by question, case-insensitive)
        api_faqs = api_extracted.get('faqs', [])
        markdown_faqs = markdown_extracted.get('faqs', []) or []
        
        # Normalize FAQs
        faq_map = {}
        for faq in api_faqs:
            if isinstance(faq, dict):
                question = faq.get('question') or faq.get('title', '')
            else:
                question = str(faq)
            if question:
                key = question.strip().lower()
                faq_map[key] = faq if isinstance(faq, dict) else {'question': question}
        
        for faq in markdown_faqs:
            if isinstance(faq, dict):
                question = faq.get('question') or faq.get('title', '')
            else:
                question = str(faq)
            if question:
                key = question.strip().lower()
                if key not in faq_map:  # Only add if not in API
                    faq_map[key] = faq if isinstance(faq, dict) else {'question': question}
        
        merged['faqs'] = list(faq_map.values())
        merged['faq_count'] = len(merged['faqs'])
        merged['api_faq_count'] = len(api_faqs)
        merged['markdown_faq_count'] = len(markdown_faqs)
        merged['unique_faq_count'] = len(merged['faqs'])
        
        # 4. Merge Room Types (deduplicate by name, case-insensitive)
        api_rooms = api_extracted.get('room_types', [])
        markdown_rooms = markdown_extracted.get('room_types', []) or []
        
        room_map = {}
        for room in api_rooms:
            if isinstance(room, dict):
                name = room.get('name', '')
            else:
                name = str(room)
            if name:
                key = name.strip().lower()
                room_map[key] = room if isinstance(room, dict) else {'name': name}
        
        for room in markdown_rooms:
            if isinstance(room, dict):
                name = room.get('name', '')
            else:
                name = str(room)
            if name:
                key = name.strip().lower()
                if key not in room_map:  # Only add if not in API
                    room_map[key] = room if isinstance(room, dict) else {'name': name}
        
        merged['room_types'] = list(room_map.values())
        merged['room_type_count'] = len(merged['room_types'])
        merged['api_room_count'] = len(api_rooms)
        merged['markdown_room_count'] = len(markdown_rooms)
        merged['unique_room_count'] = len(merged['room_types'])
        
        # 5. Merge Offers (deduplicate by name/title, case-insensitive)
        api_offers = api_extracted.get('offers', [])
        markdown_offers = markdown_extracted.get('offers', []) or []
        
        offer_map = {}
        for offer in api_offers:
            if isinstance(offer, dict):
                name = offer.get('name') or offer.get('title', '')
            else:
                name = str(offer)
            if name:
                key = name.strip().lower()
                offer_map[key] = offer if isinstance(offer, dict) else {'name': name}
        
        for offer in markdown_offers:
            if isinstance(offer, dict):
                name = offer.get('name') or offer.get('title', '')
            else:
                name = str(offer)
            if name:
                key = name.strip().lower()
                if key not in offer_map:  # Only add if not in API
                    offer_map[key] = offer if isinstance(offer, dict) else {'name': name}
        
        merged['offers'] = list(offer_map.values())
        merged['offer_count'] = len(merged['offers'])
        merged['api_offer_count'] = len(api_offers)
        merged['markdown_offer_count'] = len(markdown_offers)
        merged['unique_offer_count'] = len(merged['offers'])
        
        # 6. Merge Links (deduplicate by URL)
        api_links = api_extracted.get('links', []) or []
        markdown_links = markdown_extracted.get('links', []) or markdown_extracted.get('link_count_markdown', 0)
        
        # Extract URLs from markdown links
        if isinstance(markdown_links, list):
            markdown_link_urls = [str(link) for link in markdown_links]
        else:
            markdown_link_urls = []
        
        api_link_urls = [str(link) for link in api_links]
        all_link_urls = list(set(api_link_urls + markdown_link_urls))
        merged['links'] = all_link_urls
        merged['link_count'] = len(all_link_urls)
        
        # 7. Merge other fields (prefer API, fill gaps with markdown)
        # Word count: use markdown (more accurate for text content)
        merged['word_count'] = markdown_extracted.get('word_count', 0) or api_extracted.get('word_count', 0)
        
        # Video count: prefer API
        merged['video_count'] = api_extracted.get('video_count', 0) or markdown_extracted.get('video_count', 0)
        
        # Property rules: merge lists
        api_rules = api_extracted.get('property_rules', []) or []
        markdown_rules = markdown_extracted.get('property_rules', []) or []
        rule_map = {str(r).strip().lower(): str(r).strip() for r in api_rules}
        for r in markdown_rules:
            key = str(r).strip().lower()
            if key not in rule_map:
                rule_map[key] = str(r).strip()
        merged['property_rules'] = list(rule_map.values())
        
        # Pricing: prefer API (more structured)
        if 'pricing' in api_extracted:
            merged['pricing'] = api_extracted['pricing']
            merged['has_pricing'] = api_extracted.get('has_pricing', False)
        elif 'pricing' in markdown_extracted:
            merged['pricing'] = markdown_extracted['pricing']
            merged['has_pricing'] = markdown_extracted.get('has_pricing', False)
        
        # About property: prefer longer/more detailed version
        api_about = api_extracted.get('about_property', '')
        markdown_about = markdown_extracted.get('about_property', '')
        if len(markdown_about) > len(api_about):
            merged['about_property'] = markdown_about
        else:
            merged['about_property'] = api_about or markdown_about
        
        # Copy other API fields (prefer API for structured data)
        for key, value in api_extracted.items():
            if key not in merged and value:
                merged[key] = value
        
        # Fill remaining gaps with markdown data
        for key, value in markdown_extracted.items():
            if key not in merged and value:
                merged[key] = value
        
        # Mark data sources and merge statistics
        merged['has_api_data'] = bool(api_extracted.get('image_count') or api_extracted.get('amenity_count'))
        merged['has_markdown_data'] = bool(markdown_extracted.get('word_count') or markdown_extracted.get('image_count'))
        merged['merge_stats'] = {
            'images_added_from_markdown': len(markdown_image_urls) - len(set(api_image_urls) & set(markdown_image_urls)),
            'amenities_added_from_markdown': len(markdown_amenity_names) - len(set(api_amenity_names) & set(markdown_amenity_names)),
            'faqs_added_from_markdown': len(markdown_faqs) - len(set([str(f).lower() for f in api_faqs]) & set([str(f).lower() for f in markdown_faqs])),
            'total_unique_items': merged['unique_image_count'] + merged['unique_amenity_count'] + merged['unique_faq_count']
        }
        
        return merged


if __name__ == "__main__":
    # Test extractor
    extractor = RuleBasedExtractor()
    
    # Test API extraction
    amber_api = {
        'data': {
            'images': ['img1.jpg', 'img2.jpg'],
            'features': [
                {'name': 'Common', 'values': [{'name': 'WiFi'}, {'name': 'Heating'}]}
            ],
            'faqs': [{'question': 'Q1', 'answer': 'A1'}],
            'room_types': [{'name': 'Studio', 'price': 100}]
        }
    }
    
    extracted = extractor.extract_from_api_data(amber_api, 'amber')
    print(f"Extracted: {json.dumps(extracted, indent=2)}")

