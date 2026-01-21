"""
Configuration module for DEV vs PROD environment handling
"""
import os
from dotenv import load_dotenv

# Load .env file if it exists
load_dotenv()


# Spreadsheet Configuration
DEV_SPREADSHEET = 'Property_Comparison_Data_DEV'
PROD_SPREADSHEET = 'Property_Comparison_Data'


def get_spreadsheet_name():
    """
    Get the spreadsheet name from environment variable.
    
    Defaults to DEV spreadsheet for safety (development/testing).
    Set SPREADSHEET_NAME environment variable to override.
    
    Returns:
        str: Spreadsheet name to use
    """
    # Check if explicitly set
    env_name = os.getenv('SPREADSHEET_NAME')
    if env_name:
        return env_name
    
    # Default to DEV for safety (development/testing)
    return DEV_SPREADSHEET


def is_production():
    """Check if we're using production spreadsheet"""
    return get_spreadsheet_name() == PROD_SPREADSHEET


def is_development():
    """Check if we're using development spreadsheet"""
    return get_spreadsheet_name() == DEV_SPREADSHEET

