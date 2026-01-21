"""
Policy Comparison Utilities

Provides robust policy reading, validation, and counting logic for comparison.
"""

import json
from typing import Dict, Any, Optional, List, Tuple
from src.utils.logger import setup_logger

logger = setup_logger("PolicyComparison")


def normalize_policies_dict(policies: Any) -> Dict[str, Any]:
    """
    Normalize and validate policies dictionary structure.
    
    Ensures policies dict has the correct structure with all 4 sections:
    - payment_policies
    - cancellation_policies
    - other_fees
    - house_rules
    
    Args:
        policies: Policies dict (may be None, invalid, or partial)
        
    Returns:
        Normalized policies dict with all sections present (empty if invalid)
    """
    if not policies or not isinstance(policies, dict):
        logger.debug("Policies dict is None or not a dict, creating empty structure")
        from src.rule_based_extractor import _build_empty_policies
        return _build_empty_policies()
    
    # Expected sections
    expected_sections = ['payment_policies', 'cancellation_policies', 'other_fees', 'house_rules']
    
    # Build normalized dict
    normalized = {}
    
    for section in expected_sections:
        section_data = policies.get(section)
        
        # Validate section structure
        if not isinstance(section_data, dict):
            logger.debug(f"Section '{section}' is not a dict, creating empty section")
            normalized[section] = {}
        else:
            # Validate each policy flag in section
            normalized_section = {}
            for key, flag in section_data.items():
                if isinstance(flag, dict):
                    # Ensure flag has required structure
                    normalized_flag = {
                        'present': bool(flag.get('present', False)),
                        'details': flag.get('details'),
                    }
                    # Add optional fields if present
                    if 'confidence' in flag:
                        normalized_flag['confidence'] = flag.get('confidence')
                    if 'source' in flag:
                        normalized_flag['source'] = flag.get('source')
                    normalized_section[key] = normalized_flag
                else:
                    # Invalid flag structure - skip
                    logger.debug(f"Invalid flag structure for '{section}.{key}', skipping")
            
            normalized[section] = normalized_section
    
    return normalized


def read_policies_from_sheet(
    sheets_manager,
    property_id: str,
    platform: str,
    section_name: str = 'Policies'
) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
    """
    Read policies from Content_Extraction sheet with robust error handling.
    
    Args:
        sheets_manager: SheetsManager instance
        property_id: Property ID to read
        platform: Platform name ('amber', 'uhomes', etc.)
        section_name: Section name (default: 'Policies')
        
    Returns:
        Tuple of (policies_dict, error_message)
        - policies_dict: Normalized policies dict or None if not found
        - error_message: Error message if any, None otherwise
    """
    try:
        # Read Content_Extraction sheet
        content_df = sheets_manager.read_sheet('Content_Extraction')
        
        if content_df is None or len(content_df) == 0:
            return None, "Content_Extraction sheet is empty"
        
        # Filter for property, platform, and section
        filtered = content_df[
            (content_df['Property_ID'] == property_id) &
            (content_df['Platform'].str.lower() == platform.lower()) &
            (content_df['Section_Name'] == section_name)
        ]
        
        if len(filtered) == 0:
            return None, f"No {section_name} section found for {platform} property {property_id}"
        
        # Get Content_JSON
        row = filtered.iloc[0]
        content_json = row.get('Content_JSON', '{}')
        
        if not content_json or not isinstance(content_json, str):
            return None, f"Content_JSON is empty or invalid for {platform} property {property_id}"
        
        # Parse JSON
        try:
            content_data = json.loads(content_json) if content_json else {}
        except json.JSONDecodeError as e:
            return None, f"Failed to parse Content_JSON for {platform} property {property_id}: {e}"
        
        # Extract policies dict
        policies = content_data.get('policies', {})
        
        if not policies:
            return None, f"No 'policies' key found in Content_JSON for {platform} property {property_id}"
        
        # Normalize and validate
        normalized_policies = normalize_policies_dict(policies)
        
        return normalized_policies, None
        
    except Exception as e:
        error_msg = f"Error reading policies from sheet for {platform} property {property_id}: {e}"
        logger.error(error_msg)
        return None, error_msg


def count_policies_in_section(section: Dict[str, Any]) -> int:
    """
    Count policies with present=True in a section.
    
    Args:
        section: Section dict (e.g., payment_policies)
        
    Returns:
        Count of policies with present=True
    """
    if not isinstance(section, dict):
        return 0
    
    count = 0
    for flag in section.values():
        if isinstance(flag, dict) and flag.get('present') is True:
            count += 1
    
    return count


def compute_policy_stats(
    amber_policies: Optional[Dict[str, Any]],
    comp_policies: Optional[Dict[str, Any]],
    validate: bool = True
) -> Dict[str, Dict[str, Any]]:
    """
    Compute policy statistics for comparison.
    
    Args:
        amber_policies: Amber policies dict (normalized)
        comp_policies: Competitor policies dict (normalized)
        validate: Whether to validate and normalize policies (default: True)
        
    Returns:
        Dict mapping section_name -> {
            'amber_true_count': int,
            'competitor_true_count': int,
            'diff_count': int,
            'diff_keys': List[str]
        }
    """
    # Normalize policies if validation enabled
    if validate:
        amber_policies = normalize_policies_dict(amber_policies)
        comp_policies = normalize_policies_dict(comp_policies)
    
    # Ensure policies dicts exist
    if not amber_policies or not isinstance(amber_policies, dict):
        logger.warning("Amber policies missing or invalid, using empty structure")
        from src.rule_based_extractor import _build_empty_policies
        amber_policies = _build_empty_policies()
    
    if not comp_policies or not isinstance(comp_policies, dict):
        logger.warning("Competitor policies missing or invalid, using empty structure")
        from src.rule_based_extractor import _build_empty_policies
        comp_policies = _build_empty_policies()
    
    # Expected sections
    section_names = [
        'payment_policies',
        'cancellation_policies',
        'other_fees',
        'house_rules',
    ]
    
    stats: Dict[str, Dict[str, Any]] = {}
    
    for section_name in section_names:
        # Get sections with safe defaults
        amber_section = amber_policies.get(section_name, {}) if isinstance(amber_policies, dict) else {}
        comp_section = comp_policies.get(section_name, {}) if isinstance(comp_policies, dict) else {}
        
        # Ensure sections are dicts
        if not isinstance(amber_section, dict):
            amber_section = {}
        if not isinstance(comp_section, dict):
            comp_section = {}
        
        # Count policies with present=True
        amber_count = count_policies_in_section(amber_section)
        comp_count = count_policies_in_section(comp_section)
        
        # Find diff keys (policies in competitor but not in Amber)
        diff_keys: List[str] = []
        for key, comp_flag in comp_section.items():
            if not isinstance(comp_flag, dict):
                continue
            if not comp_flag.get('present'):
                continue
            
            # Check if Amber has this policy
            amber_flag = amber_section.get(key, {})
            if not isinstance(amber_flag, dict) or not amber_flag.get('present'):
                diff_keys.append(key)
        
        stats[section_name] = {
            'amber_true_count': amber_count,
            'competitor_true_count': comp_count,
            'diff_count': len(diff_keys),
            'diff_keys': diff_keys,
        }
    
    return stats


def get_policies_with_fallback(
    sheets_manager,
    property_id: str,
    platform: str,
    fallback_payment_data: Optional[Dict[str, Any]] = None
) -> Tuple[Dict[str, Any], Optional[str]]:
    """
    Get policies with fallback logic (Policies section -> Payment section -> empty).
    
    Args:
        sheets_manager: SheetsManager instance
        property_id: Property ID
        platform: Platform name
        fallback_payment_data: Optional payment data dict for fallback
        
    Returns:
        Tuple of (policies_dict, source_info)
        - policies_dict: Normalized policies dict (never None)
        - source_info: Source description ('Policies section', 'Payment section', 'empty')
    """
    # Try Policies section first (single source of truth)
    policies, error = read_policies_from_sheet(sheets_manager, property_id, platform, 'Policies')
    
    if policies is not None:
        logger.debug(f"Read policies from Policies section for {platform} property {property_id}")
        return policies, 'Policies section'
    
    # Fallback: Try Payment section (backward compatibility)
    if fallback_payment_data and isinstance(fallback_payment_data, dict):
        fallback_policies = fallback_payment_data.get('policies')
        if fallback_policies and isinstance(fallback_policies, dict):
            normalized = normalize_policies_dict(fallback_policies)
            logger.debug(f"Read policies from Payment section (fallback) for {platform} property {property_id}")
            return normalized, 'Payment section (fallback)'
    
    # Last resort: Empty structure
    logger.warning(f"No policies found for {platform} property {property_id}, using empty structure")
    from src.rule_based_extractor import _build_empty_policies
    return _build_empty_policies(), 'empty'


def validate_policy_structure(policies: Dict[str, Any]) -> Tuple[bool, List[str]]:
    """
    Validate policy structure and return validation errors.
    
    Args:
        policies: Policies dict to validate
        
    Returns:
        Tuple of (is_valid, error_messages)
    """
    errors: List[str] = []
    
    if not isinstance(policies, dict):
        return False, ["Policies must be a dict"]
    
    expected_sections = ['payment_policies', 'cancellation_policies', 'other_fees', 'house_rules']
    
    for section in expected_sections:
        if section not in policies:
            errors.append(f"Missing section: {section}")
            continue
        
        section_data = policies[section]
        if not isinstance(section_data, dict):
            errors.append(f"Section '{section}' must be a dict")
            continue
        
        # Validate flags in section
        for key, flag in section_data.items():
            if not isinstance(flag, dict):
                errors.append(f"Flag '{section}.{key}' must be a dict")
                continue
            
            if 'present' not in flag:
                errors.append(f"Flag '{section}.{key}' missing 'present' field")
    
    is_valid = len(errors) == 0
    return is_valid, errors
