"""
Data Validation Utilities
Validates data before writing to Google Sheets to prevent downstream errors
"""

from typing import Dict, Any, List, Tuple, Optional
from src.utils.logger import setup_logger

logger = setup_logger("DataValidator")


class DataValidator:
    """Validates data structures before writing to sheets"""
    
    @staticmethod
    def validate_scraped_data(data: List[Any], expected_fields: int = 20) -> Tuple[bool, List[str]]:
        """
        Validate scraped data before writing to sheets
        
        Args:
            data: List of scraped data values
            expected_fields: Expected number of fields
            
        Returns:
            Tuple of (is_valid, list_of_errors)
        """
        errors = []
        
        if not data:
            errors.append("Data is empty")
            return False, errors
        
        if len(data) < expected_fields:
            errors.append(f"Insufficient data fields: expected {expected_fields}, got {len(data)}")
        
        # Check required fields
        if len(data) > 0 and not data[0]:  # Property_ID
            errors.append("Missing Property_ID")
        
        if len(data) > 1 and not data[1]:  # Platform
            errors.append("Missing Platform")
        
        # Check data types
        if len(data) > 5:  # Markdown_Content
            if data[5] and not isinstance(data[5], str):
                errors.append("Markdown_Content must be a string")
        
        if len(data) > 6:  # Raw_JSON_Data
            if data[6] and not isinstance(data[6], str):
                errors.append("Raw_JSON_Data must be a string")
        
        return len(errors) == 0, errors
    
    @staticmethod
    def validate_extraction_data(data: Dict[str, Any]) -> Tuple[bool, List[str]]:
        """
        Validate extraction data before writing to sheets
        
        Args:
            data: Dictionary with extraction data
            
        Returns:
            Tuple of (is_valid, list_of_errors)
        """
        errors = []
        
        required_fields = ['Property_ID', 'Platform', 'Section_Name']
        for field in required_fields:
            if field not in data:
                errors.append(f"Missing required field: {field}")
        
        # Validate Property_ID format
        if 'Property_ID' in data:
            pid = str(data['Property_ID']).strip()
            if not pid or len(pid) < 2:
                errors.append("Invalid Property_ID format")
        
        # Validate Platform
        if 'Platform' in data:
            platform = str(data['Platform']).strip().lower()
            valid_platforms = ['amber', 'uhomes', 'universityliving', 'apartments', 'uniacco', 'casita', 'studentcom']
            if platform not in valid_platforms:
                errors.append(f"Invalid platform: {platform}")
        
        # Validate Content_JSON if present
        if 'Content_JSON' in data and data['Content_JSON']:
            import json
            try:
                json.loads(data['Content_JSON'])
            except json.JSONDecodeError as e:
                errors.append(f"Invalid Content_JSON: {str(e)[:100]}")
        
        return len(errors) == 0, errors
    
    @staticmethod
    def validate_comparison_data(data: Dict[str, Any]) -> Tuple[bool, List[str]]:
        """
        Validate comparison data before writing to sheets
        
        Args:
            data: Dictionary with comparison data
            
        Returns:
            Tuple of (is_valid, list_of_errors)
        """
        errors = []
        
        required_fields = ['property_id', 'property_name', 'competitor']
        for field in required_fields:
            if field not in data:
                errors.append(f"Missing required field: {field}")
        
        # Validate sections structure
        if 'sections' in data:
            if not isinstance(data['sections'], dict):
                errors.append("sections must be a dictionary")
        
        return len(errors) == 0, errors
    
    @staticmethod
    def sanitize_string(value: Any, max_length: int = 50000) -> str:
        """
        Sanitize string value for Google Sheets
        
        Args:
            value: Value to sanitize
            max_length: Maximum length (Google Sheets limit is 50k chars)
            
        Returns:
            Sanitized string
        """
        if value is None:
            return ''
        
        # Convert to string
        str_value = str(value)
        
        # Truncate if too long
        if len(str_value) > max_length:
            logger.warning(f"String truncated from {len(str_value)} to {max_length} characters")
            return str_value[:max_length]
        
        return str_value
    
    @staticmethod
    def validate_json_string(json_str: str) -> Tuple[bool, Optional[str]]:
        """
        Validate JSON string
        
        Args:
            json_str: JSON string to validate
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        if not json_str:
            return True, None
        
        import json
        try:
            json.loads(json_str)
            return True, None
        except json.JSONDecodeError as e:
            return False, str(e)
