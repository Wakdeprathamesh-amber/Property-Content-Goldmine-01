"""
Unified Policy Detection Module

Provides consistent policy detection across all platforms with:
- Unified detection pipeline (tag → structured → keyword → AI)
- Consistent keyword matching
- Confidence scoring per policy
- Source tracking
"""

import re
from typing import Dict, Any, List, Optional, Tuple
from src.utils.logger import setup_logger

logger = setup_logger("PolicyDetector")


# =============================================================================
# POLICY KEYWORDS - Consistent across all platforms
# =============================================================================

POLICY_KEYWORDS = {
    # Payment Policies
    'booking_deposit': [
        'booking deposit', 'booking fee', 'reservation deposit', 'holding deposit',
        'holding fee', 'reservation fee', 'deposit to book', 'deposit required'
    ],
    'guarantor_requirement': [
        'guarantor', 'guarantor required', 'guarantor needed', 'uk guarantor',
        'guarantor must', 'guarantor sign', 'guarantor and', 'no guarantor required',
        'guarantor not required', 'guarantor: not'
    ],
    'payment_instalment_plan': [
        'instalment', 'installment', 'payment plan', 'pay in instalments',
        'instalment options', 'installment options', 'paid in instalments',
        'can be paid in', 'paid via', 'instalment plan', 'installment plan',
        '1, 4 or 12 instalments', 'paid in 1, 4 or 12 instalments'
    ],
    'mode_of_payment': [
        'payment method', 'payment methods', 'payment type', 'how to pay',
        'credit card', 'debit card', 'bank transfer', 'bank payment',
        'payment options', 'accepted payments'
    ],
    'security_deposit': [
        'security deposit', 'damage deposit', 'deposit', 'refundable deposit',
        'deposit amount', 'deposit required', 'deposit per person'
    ],
    'advance_rent': [
        'advance rent', 'first rent payment', '1st rent payment', 'first payment by',
        'pay 1st rent', 'pay first rent', 'first installment before', 'first rent'
    ],
    
    # Cancellation Policies
    'no_visa_no_pay': [
        'no visa no pay', 'no visa, no pay', 'visa refusal', 'visa refusals',
        'visa refused', 'visa rejected', 'if visa is refused', 'visa denial'
    ],
    'no_place_no_pay': [
        'no place no pay', 'no place, no pay', 'no student status', 'declined a place',
        'offer declined', 'university place declined', 'no place'
    ],
    'cooling_off_period': [
        'cooling off', 'cooling-off', 'cooling off period', 'cooling-off period',
        'initial cancellation period', 'cancellation period', 'refund period'
    ],
    'course_cancelled': [
        'course cancelled', 'course is cancelled', 'course cancellation',
        'course canceled', 'course is canceled'
    ],
    'covid_19_policy': [
        'covid', 'covid-19', 'coronavirus', 'pandemic', 'covid policy',
        'covid-19 policy', 'coronavirus policy'
    ],
    'deferring_studies': [
        'defer', 'deferring', 'deferring studies', 'defer studies',
        'deferral', 'defer your studies'
    ],
    'early_termination': [
        'early termination', 'ending your tenancy early', 'terminate early',
        'end contract early', 'break contract', 'early exit'
    ],
    'extenuating_circumstances': [
        'extenuating circumstances', 'exceptional circumstances', 'special circumstances',
        'unforeseen circumstances'
    ],
    'replacement_tenant_found': [
        'replacement tenant', 'find a replacement', 'relet', 'replacement tenant accepted',
        'find another tenant', 'replacement tenant found', 'find replacement'
    ],
    'travel_restrictions': [
        'travel restrictions', 'unable to travel', 'travel ban', 'travel limitations',
        'cannot travel', 'travel issues'
    ],
    'university_intake_delayed': [
        'intake', 'university', 'delay', 'intake delayed', 'university intake delayed',
        'intake postponed', 'start date delayed'
    ],
    'refund_guarantees_time_limit': [
        'refund within', 'full refund', 'refund guarantee', 'refund policy',
        'refund time', 'refund period'
    ],
    
    # Other Fees
    'gym_fees': [
        'gym fee', 'gym fees', 'gym membership', 'gym access fee', 'fitness fee'
    ],
    'amenities_fees': [
        'amenities fee', 'amenities fees', 'facilities fee', 'common area fee'
    ],
    'application_fee': [
        'application fee', 'application fees', 'admin fee', 'processing fee',
        'booking fee', 'reservation fee'
    ],
    'pet_fee': [
        'pet fee', 'pet fees', 'pet deposit', 'pet charge', 'pet policy fee'
    ],
    'pet_rent': [
        'pet rent', 'pet rental', 'monthly pet fee', 'pet monthly fee'
    ],
    'parking_fee': [
        'parking fee', 'parking fees', 'car park fee', 'parking charge',
        'parking cost', 'parking space fee'
    ],
    'utility_package_fee': [
        'utility fee', 'utility fees', 'utilities fee', 'utility package',
        'utility charge', 'utilities included', 'utility package fee'
    ],
    'administration_fee': [
        'admin fee', 'administration fee', 'admin charge', 'administrative fee',
        'admin cost', 'administration charge'
    ],
    'lease_guarantee_service_fee': [
        'lease guarantee', 'guarantee service', 'lease guarantee fee',
        'guarantee service fee', 'lease insurance'
    ],
    
    # House Rules
    'subletting_policy': [
        'sublett', 'sublet', 'subletting', 'sub-letting', 'sub-let',
        'replacement tenant', 'find another tenant', 'after finding a tenant'
    ],
    'pet_policy': [
        'pet policy', 'pet rule', 'pets allowed', 'pets not allowed',
        'no pet', 'pet friendly', 'pet restriction'
    ],
    'renewal_policy': [
        'renewal', 'renew', 'renewal policy', 'renewal rule', 're-book',
        'rebook', 'student portal', 'renew tenancy'
    ],
    'early_move_in_policy': [
        'early move in', 'early move-in', 'early check', 'early check-in',
        'early check in', 'early arrival', 'inquiry', 'early'
    ],
    'refund_policy': [
        'refund policy', 'refund rule', 'holding fee refund', 'deposit refund',
        'decision making', 'decision-making', 'prior to'
    ],
    'room_assignment_policy': [
        'room assignment', 'allocate rooms', 'select a room', 'select room',
        'select by yourself', 'can select', 'certain room number can be selected',
        'room selection', 'choose room'
    ],
    'room_change_policy': [
        'room change', 'change rooms', 'change room', 'contact the staff',
        'let us know', 'flat mates', 'room swap', 'switch room'
    ],
    'termination_policy': [
        'termination', 'terminate', 'end your contract', 'cancelling on or after',
        'end tenancy', 'terminate tenancy'
    ],
    'smoking_policy': [
        'no smoking', 'smoking is prohibited', 'smoking prohibited',
        'smoking not allowed', 'no smoking policy', 'smoking ban'
    ],
    'check_in_guide': [
        'check in', 'check-in', 'move in instructions', 'check in guide',
        'check-in guide', 'bed, desk and chair', 'arrival instructions'
    ],
    'check_out_guide': [
        'check out', 'check-out', 'move out instructions', 'checkout',
        'cleaned and undamaged', 'return the room', 'last day of the tenancy',
        'departure instructions', 'check-out guide'
    ],
    'double_occupancy_policy': [
        'double occupancy', 'two people in the same room', 'increase',
        'per week', 'studio', 'apartment', 'two occupants'
    ],
}


# =============================================================================
# POLICY DETECTION RESULT STRUCTURE
# =============================================================================

class PolicyDetectionResult:
    """Result of policy detection with confidence and source"""
    
    def __init__(self, 
                 present: bool = False,
                 details: Optional[str] = None,
                 confidence: float = 0.0,
                 source: Optional[str] = None):
        self.present = present
        self.details = details[:600] if details else None  # Truncate to 600 chars
        self.confidence = confidence
        self.source = source  # 'tag', 'structured', 'keyword', 'ai', None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary format"""
        return {
            'present': self.present,
            'details': self.details,
            'confidence': round(self.confidence, 2),
            'source': self.source
        }


# =============================================================================
# UNIFIED POLICY DETECTOR
# =============================================================================

class UnifiedPolicyDetector:
    """
    Unified policy detection across all platforms
    
    Detection Pipeline:
    1. Tag-based detection (most accurate, Amber only)
    2. Structured data detection (UHomes, University Living)
    3. Keyword matching (all platforms, fallback)
    4. AI validation (when confidence low)
    """
    
    def __init__(self):
        self.logger = setup_logger(self.__class__.__name__)
    
    def detect_policy(self,
                     policy_key: str,
                     platform: str,
                     api_data: Optional[Dict[str, Any]] = None,
                     structured_data: Optional[Dict[str, Any]] = None,
                     policy_text: Optional[str] = None,
                     tag: Optional[str] = None) -> PolicyDetectionResult:
        """
        Unified policy detection
        
        Args:
            policy_key: Policy key to detect (e.g., 'payment_instalment_plan')
            platform: Platform name ('amber', 'uhomes', 'universityliving', 'apartments')
            api_data: Raw API data (for tag/structured detection)
            structured_data: Structured data (payment_details, etc.)
            policy_text: Text to search (for keyword matching)
            tag: Tag value (for Amber tag-based detection)
            
        Returns:
            PolicyDetectionResult with present, details, confidence, source
        """
        # Step 1: Tag-based detection (Amber only, highest confidence)
        if platform == 'amber' and tag:
            result = self._detect_by_tag(policy_key, tag, api_data)
            if result.present:
                return result
        
        # Step 2: Structured data detection (UHomes, University Living)
        if structured_data:
            result = self._detect_by_structured_data(policy_key, platform, structured_data)
            if result.present:
                return result
        
        # Step 3: Keyword matching (all platforms, fallback)
        if policy_text:
            result = self._detect_by_keywords(policy_key, policy_text)
            if result.present:
                return result
        
        # Step 4: No detection - return empty result
        return PolicyDetectionResult(
            present=False,
            details=None,
            confidence=0.0,
            source=None
        )
    
    def _detect_by_tag(self, policy_key: str, tag: str, api_data: Dict[str, Any]) -> PolicyDetectionResult:
        """
        Detect policy by tag (Amber only)
        
        Highest confidence (0.95) - tags are explicit policy markers
        """
        tag_lower = tag.lower()
        policy_key_lower = policy_key.lower()
        
        # Direct tag match
        if tag_lower == policy_key_lower or tag_lower.replace('_', ' ') == policy_key_lower.replace('_', ' '):
            # Extract details from API data
            details = self._extract_details_from_tag(api_data, tag)
            return PolicyDetectionResult(
                present=True,
                details=details,
                confidence=0.95,
                source='tag'
            )
        
        # Partial tag match (e.g., 'payment_instalment_plan' tag for 'payment_instalment_plan' key)
        if policy_key_lower in tag_lower or tag_lower in policy_key_lower:
            details = self._extract_details_from_tag(api_data, tag)
            return PolicyDetectionResult(
                present=True,
                details=details,
                confidence=0.90,  # Slightly lower for partial match
                source='tag'
            )
        
        return PolicyDetectionResult(present=False)
    
    def _detect_by_structured_data(self, 
                                   policy_key: str,
                                   platform: str,
                                   structured_data: Dict[str, Any]) -> PolicyDetectionResult:
        """
        Detect policy from structured data (UHomes, University Living)
        
        High confidence (0.85-0.90) - structured data is reliable
        """
        payment_details = structured_data.get('payment_details', {})
        
        # Payment policies from structured data
        if policy_key == 'payment_instalment_plan':
            if payment_details.get('installment_options'):
                details = f"Installment options: {payment_details['installment_options']}"
                return PolicyDetectionResult(
                    present=True,
                    details=details,
                    confidence=0.90,
                    source='structured'
                )
        
        elif policy_key == 'guarantor_requirement':
            guarantor_required = payment_details.get('guarantor_required')
            if guarantor_required is not None:
                details = payment_details.get('guarantor_details', {}).get('text', '')
                if not details:
                    details = 'Guarantor required' if guarantor_required else 'No guarantor required'
                return PolicyDetectionResult(
                    present=True,
                    details=details,
                    confidence=0.90,
                    source='structured'
                )
        
        elif policy_key == 'security_deposit':
            deposit = payment_details.get('deposit')
            if deposit:
                if isinstance(deposit, dict):
                    amount = deposit.get('amount', '')
                    currency = deposit.get('currency', '£')
                    details = f"Security deposit: {currency}{amount}"
                else:
                    details = f"Security deposit: {deposit}"
                return PolicyDetectionResult(
                    present=True,
                    details=details,
                    confidence=0.90,
                    source='structured'
                )
        
        elif policy_key == 'mode_of_payment':
            payment_methods = payment_details.get('payment_methods')
            if payment_methods:
                details = f"Payment methods: {', '.join(payment_methods)}"
                return PolicyDetectionResult(
                    present=True,
                    details=details,
                    confidence=0.90,
                    source='structured'
                )
        
        elif policy_key == 'booking_deposit':
            booking_deposit = payment_details.get('booking_deposit')
            if booking_deposit:
                details = str(booking_deposit)
                return PolicyDetectionResult(
                    present=True,
                    details=details,
                    confidence=0.90,
                    source='structured'
                )
        
        # Cancellation policies from structured data
        elif policy_key == 'cooling_off_period':
            cooling_off_days = payment_details.get('cooling_off_days')
            if cooling_off_days is not None:
                details = f"Cooling-off period: {cooling_off_days} days"
                return PolicyDetectionResult(
                    present=True,
                    details=details,
                    confidence=0.90,
                    source='structured'
                )
        
        return PolicyDetectionResult(present=False)
    
    def _detect_by_keywords(self, policy_key: str, policy_text: str) -> PolicyDetectionResult:
        """
        Detect policy by keyword matching
        
        Medium confidence (0.65-0.75) - keyword matching is less reliable
        """
        if not policy_text:
            return PolicyDetectionResult(present=False)
        
        text_lower = policy_text.lower()
        keywords = POLICY_KEYWORDS.get(policy_key, [])
        
        if not keywords:
            return PolicyDetectionResult(present=False)
        
        # Check for keyword matches
        matches = []
        for keyword in keywords:
            if keyword.lower() in text_lower:
                matches.append(keyword)
        
        if matches:
            # Extract sentence containing the keyword
            details = self._extract_sentence(policy_text, matches[0])
            
            # Calculate confidence based on match quality
            # Exact phrase match = higher confidence
            confidence = 0.75 if len(matches[0].split()) > 1 else 0.65
            
            return PolicyDetectionResult(
                present=True,
                details=details,
                confidence=confidence,
                source='keyword'
            )
        
        return PolicyDetectionResult(present=False)
    
    def _extract_details_from_tag(self, api_data: Dict[str, Any], tag: str) -> str:
        """Extract policy details from API data using tag"""
        if not api_data:
            return ''
        
        # For Amber, check descriptions array
        descriptions = api_data.get('data', {}).get('description', [])
        for desc in descriptions:
            desc_tag = desc.get('tag', '').lower()
            if desc_tag == tag.lower():
                # Prefer short_text, fallback to value
                short_text = desc.get('short_text', '')
                value = desc.get('value', '')
                display_name = desc.get('display_name', '')
                
                if short_text:
                    return short_text[:600]
                elif value:
                    return value[:600]
                elif display_name:
                    return display_name[:600]
        
        return ''
    
    def _extract_sentence(self, text: str, keyword: str) -> str:
        """
        Extract sentence containing keyword
        
        Best-effort: return the first sentence in `text` that contains `keyword`.
        """
        if not text or not keyword:
            return ""
        
        lowered = text.lower()
        idx = lowered.find(keyword.lower())
        if idx == -1:
            return ""
        
        # Find sentence boundaries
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


# =============================================================================
# HELPER FUNCTIONS
# =============================================================================

def get_policy_keywords(policy_key: str) -> List[str]:
    """Get keyword list for a policy key"""
    return POLICY_KEYWORDS.get(policy_key, [])


def normalize_policy_text(text: str) -> str:
    """Normalize policy text for better matching"""
    if not text:
        return ""
    
    # Lowercase
    normalized = text.lower()
    
    # Remove extra whitespace
    normalized = ' '.join(normalized.split())
    
    # Remove special characters (keep alphanumeric and spaces)
    normalized = re.sub(r'[^a-z0-9\s]', ' ', normalized)
    
    # Remove extra spaces again
    normalized = ' '.join(normalized.split())
    
    return normalized


def calculate_overall_confidence(policy_results: Dict[str, PolicyDetectionResult]) -> float:
    """
    Calculate overall confidence from multiple policy detection results
    
    Args:
        policy_results: Dict mapping policy_key -> PolicyDetectionResult
        
    Returns:
        Overall confidence score (0.0-1.0)
    """
    if not policy_results:
        return 0.0
    
    # Weight by source type
    source_weights = {
        'tag': 1.0,
        'structured': 0.9,
        'keyword': 0.7,
        'ai': 0.8
    }
    
    weighted_sum = 0.0
    total_weight = 0.0
    
    for result in policy_results.values():
        if result.present:
            weight = source_weights.get(result.source, 0.5)
            weighted_sum += result.confidence * weight
            total_weight += weight
    
    if total_weight == 0:
        return 0.0
    
    return weighted_sum / total_weight
