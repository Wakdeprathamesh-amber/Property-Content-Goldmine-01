"""
Google Sheets Manager
Handles all interactions with Google Sheets API
"""

import gspread
from google.oauth2.service_account import Credentials
import pandas as pd
from typing import Optional, List, Dict, Any
from pathlib import Path
import os
import json
import base64
import logging

logger = logging.getLogger(__name__)


class SheetsManager:
    """Manages Google Sheets operations for property comparison data"""
    
    def __init__(self, 
                 credentials_file: str = 'credentials.json',
                 spreadsheet_name: str = None):
        """
        Initialize Google Sheets connection
        
        Supports two authentication methods:
        1. Local: credentials.json file
        2. Render/Cloud: GOOGLE_CREDENTIALS_BASE64 env var (base64-encoded JSON)
        
        Args:
            credentials_file: Path to credentials JSON file (for local dev)
            spreadsheet_name: Name of the Google Sheet (defaults to DEV if not set)
        """
        self.credentials_file = credentials_file
        # Default to DEV spreadsheet for safety (can be overridden via env var or parameter)
        if spreadsheet_name is None:
            from src.config import get_spreadsheet_name
            self.spreadsheet_name = get_spreadsheet_name()
        else:
            self.spreadsheet_name = spreadsheet_name
        self.client = None
        self.workbook = None
        self._connected = False
        
        # Check for base64-encoded credentials (Render deployment)
        credentials_base64 = os.getenv('GOOGLE_CREDENTIALS_BASE64')
        
        try:
            # Define scope
            scope = [
                'https://spreadsheets.google.com/feeds',
                'https://www.googleapis.com/auth/drive'
            ]
            
            if credentials_base64:
                # Render deployment: use base64-encoded credentials from env var
                credentials_json = base64.b64decode(credentials_base64).decode('utf-8')
                credentials_dict = json.loads(credentials_json)
                creds = Credentials.from_service_account_info(credentials_dict, scopes=scope)
            elif os.path.exists(credentials_file):
                # Local development: use credentials.json file
                creds = Credentials.from_service_account_file(credentials_file, scopes=scope)
            else:
                raise FileNotFoundError(
                    f"No credentials found. Either set GOOGLE_CREDENTIALS_BASE64 env var "
                    f"or provide '{credentials_file}' file."
                )
            
            self.client = gspread.authorize(creds)
            
            # Open workbook
            try:
                self.workbook = self.client.open(self.spreadsheet_name)
                self._connected = True
                print(f"✅ Connected to Google Sheet: {self.spreadsheet_name}")
            except gspread.SpreadsheetNotFound:
                raise ValueError(
                    f"Spreadsheet '{self.spreadsheet_name}' not found. "
                    "Make sure you've shared it with the service account email."
                )
            except Exception as e:
                raise ConnectionError(
                    f"Failed to connect to Google Sheets: {str(e)}. "
                    "Check your internet connection and credentials."
                )
        except FileNotFoundError:
            raise
        except Exception as e:
            raise ConnectionError(
                f"Failed to authenticate with Google Sheets: {str(e)}. "
                "Please check your credentials.json file and network connection."
            )
    
    def read_sheet(self, 
                   sheet_name: str,
                   as_dataframe: bool = True,
                   expected_headers: List[str] = None) -> pd.DataFrame | List[Dict]:
        """
        Read data from a sheet
        
        Args:
            sheet_name: Name of the sheet tab
            as_dataframe: Return as pandas DataFrame (default) or list of dicts
            expected_headers: Optional list of expected headers to handle duplicates
        
        Returns:
            DataFrame or list of dictionaries
        """
        if not self._connected:
            raise ConnectionError("Not connected to Google Sheets")
        
        try:
            worksheet = self.workbook.worksheet(sheet_name)
            
            # If expected_headers provided, use them to handle duplicate headers
            if expected_headers:
                try:
                    data = worksheet.get_all_records(expected_headers=expected_headers)
                except Exception:
                    # Fallback to regular method if expected_headers fails
                    data = worksheet.get_all_records()
            else:
                try:
                    data = worksheet.get_all_records()
                except gspread.exceptions.GSpreadException as e:
                    # Handle duplicate headers by reading raw and deduplicating
                    if 'duplicates' in str(e).lower():
                        all_values = worksheet.get_all_values()
                        if not all_values:
                            data = []
                        else:
                            # Get headers and deduplicate
                            headers = all_values[0]
                            # Deduplicate headers by appending _1, _2, etc.
                            seen = {}
                            deduped_headers = []
                            for h in headers:
                                if h in seen:
                                    seen[h] += 1
                                    deduped_headers.append(f"{h}_{seen[h]}")
                                else:
                                    seen[h] = 0
                                    deduped_headers.append(h)
                            
                            # Convert to records
                            data = []
                            for row in all_values[1:]:
                                if any(row):  # Skip empty rows
                                    record = {}
                                    for i, header in enumerate(deduped_headers):
                                        if i < len(row):
                                            record[header] = row[i]
                                    data.append(record)
                    else:
                        raise
            
            if as_dataframe:
                if not data:
                    # Return empty DataFrame with proper structure
                    return pd.DataFrame()
                return pd.DataFrame(data)
            return data
        except gspread.WorksheetNotFound:
            raise ValueError(f"Sheet '{sheet_name}' not found in workbook")
        except Exception as e:
            raise ConnectionError(f"Error reading sheet '{sheet_name}': {str(e)}")
    
    def write_dataframe(self, sheet_name: str, df: pd.DataFrame, clear_first: bool = True):
        """
        Write DataFrame to sheet
        
        Args:
            sheet_name: Name of the sheet tab
            df: pandas DataFrame to write
            clear_first: Clear existing content first (default True)
        """
        worksheet = self.workbook.worksheet(sheet_name)
        
        if clear_first:
            worksheet.clear()
        
        # Convert DataFrame to list of lists (including header)
        data = [df.columns.values.tolist()] + df.values.tolist()
        
        # Update sheet
        worksheet.update('A1', data)
        print(f"✅ Written {len(df)} rows to sheet '{sheet_name}'")
    
    def append_row(self, sheet_name: str, row_data: List[Any], expected_headers: List[str] = None):
        """
        Append a single row to sheet
        
        Args:
            sheet_name: Name of the sheet tab
            row_data: List of values to append
            expected_headers: Optional list of expected headers to validate against
        """
        try:
            worksheet = self.workbook.worksheet(sheet_name)
            
            # Check if headers exist and validate data structure
            existing_values = worksheet.get_all_values()
            if len(existing_values) == 0:
                # Sheet is empty, need to set up headers first
                if expected_headers:
                    logger.warning(f"Sheet '{sheet_name}' is empty. Setting up headers...")
                    self.setup_headers(sheet_name, expected_headers)
                else:
                    raise ValueError(f"Sheet '{sheet_name}' is empty and no expected_headers provided")
            else:
                # Validate data structure matches headers
                current_headers = existing_values[0]
                if expected_headers and current_headers != expected_headers:
                    logger.warning(f"Headers mismatch in '{sheet_name}'. Expected {len(expected_headers)} columns, found {len(current_headers)}")
                    logger.warning(f"Updating headers to match expected structure...")
                    self.setup_headers(sheet_name, expected_headers)
                    # After updating, use expected headers for validation
                    current_headers = expected_headers
                
                # Validate row data length matches header count
                expected_col_count = len(current_headers) if current_headers else (len(expected_headers) if expected_headers else 0)
                if expected_col_count == 0:
                    raise ValueError(f"Cannot determine expected column count for '{sheet_name}'")
                
                if len(row_data) != expected_col_count:
                    error_msg = (
                        f"Data structure mismatch in '{sheet_name}': "
                        f"Expected {expected_col_count} columns (headers), "
                        f"but got {len(row_data)} values. "
                        f"Headers: {current_headers[:5] if current_headers else 'N/A'}... "
                        f"Data: {row_data[:5]}..."
                    )
                    logger.error(error_msg)
                    raise ValueError(error_msg)
            
            worksheet.append_row(row_data)
        except gspread.WorksheetNotFound:
            # Sheet doesn't exist, create it with headers
            if expected_headers:
                logger.info(f"Sheet '{sheet_name}' not found. Creating with headers...")
                self.create_sheet(sheet_name, rows=10000, cols=max(26, len(expected_headers) + 5))
                self.setup_headers(sheet_name, expected_headers)
                worksheet = self.workbook.worksheet(sheet_name)
                worksheet.append_row(row_data)
            else:
                raise ValueError(f"Sheet '{sheet_name}' not found and no expected_headers provided")
    
    def append_rows(self, sheet_name: str, rows_data: List[List[Any]]):
        """
        Append multiple rows to sheet
        
        Args:
            sheet_name: Name of the sheet tab
            rows_data: List of lists to append
        """
        worksheet = self.workbook.worksheet(sheet_name)
        for row in rows_data:
            worksheet.append_row(row)
        print(f"✅ Appended {len(rows_data)} rows to sheet '{sheet_name}'")
    
    def update_cell(self, 
                    sheet_name: str, 
                    row: int, 
                    col: int, 
                    value: Any):
        """
        Update a specific cell
        
        Args:
            sheet_name: Name of the sheet tab
            row: Row number (1-indexed)
            col: Column number (1-indexed)
            value: Value to set
        """
        worksheet = self.workbook.worksheet(sheet_name)
        worksheet.update_cell(row, col, value)
    
    def find_and_update(self, 
                       sheet_name: str,
                       search_col: str,
                       search_value: str,
                       update_col: str,
                       update_value: Any,
                       condition_col: str = None,
                       condition_value: Any = None):
        """
        Find a row by value and update a specific column
        
        Args:
            sheet_name: Name of the sheet tab
            search_col: Column name to search in
            search_value: Value to search for
            update_col: Column name to update
            update_value: New value
            condition_col: Optional column to check before updating (for atomic updates)
            condition_value: Expected value in condition_col (only update if matches)
            
        Returns:
            bool: True if update was successful, False if condition not met or value not found
        """
        worksheet = self.workbook.worksheet(sheet_name)
        
        # Get header row
        headers = worksheet.row_values(1)
        
        try:
            search_col_idx = headers.index(search_col) + 1
            update_col_idx = headers.index(update_col) + 1
            condition_col_idx = None
            if condition_col:
                try:
                    condition_col_idx = headers.index(condition_col) + 1
                except ValueError:
                    logger.warning(f"Condition column '{condition_col}' not found, proceeding without condition check")
        except ValueError as e:
            raise ValueError(f"Column not found: {e}")
        
        # Find the cell
        cell = worksheet.find(search_value)
        
        if cell:
            # If condition is specified, check it before updating (atomic operation)
            if condition_col_idx and condition_value is not None:
                current_value = worksheet.cell(cell.row, condition_col_idx).value
                if str(current_value).strip().upper() != str(condition_value).strip().upper():
                    logger.debug(
                        f"Condition not met: {condition_col}={current_value} (expected {condition_value}), "
                        f"skipping update for {search_col}={search_value}"
                    )
                    return False
            
            # Update the corresponding cell in the update column
            worksheet.update_cell(cell.row, update_col_idx, update_value)
            logger.info(f"✅ Updated {search_col}={search_value}, set {update_col}={update_value}")
            return True
        else:
            logger.warning(f"⚠️ Value '{search_value}' not found in column '{search_col}'")
            return False
    
    def get_sheet_names(self) -> List[str]:
        """Get list of all sheet names in workbook"""
        return [ws.title for ws in self.workbook.worksheets()]
    
    def create_sheet(self, sheet_name: str, rows: int = 1000, cols: int = 26):
        """
        Create a new sheet
        
        Args:
            sheet_name: Name for the new sheet
            rows: Number of rows (default 1000)
            cols: Number of columns (default 26)
        """
        try:
            worksheet = self.workbook.add_worksheet(title=sheet_name, rows=rows, cols=cols)
            print(f"✅ Created sheet '{sheet_name}'")
            return worksheet
        except gspread.exceptions.APIError as e:
            print(f"⚠️ Sheet '{sheet_name}' might already exist: {e}")
    
    def setup_headers(self, sheet_name: str, headers: List[str], create_if_missing: bool = True):
        """
        Set up column headers in a sheet
        
        Args:
            sheet_name: Name of the sheet tab
            headers: List of column header names
            create_if_missing: Create sheet if it doesn't exist (default True)
        """
        try:
            worksheet = self.workbook.worksheet(sheet_name)
        except gspread.exceptions.WorksheetNotFound:
            if create_if_missing:
                print(f"  Creating sheet '{sheet_name}'...")
                worksheet = self.create_sheet(sheet_name, rows=1000, cols=max(26, len(headers) + 5))
                # If create_sheet returned None (sheet already exists), try to get it again
                if worksheet is None:
                    try:
                        worksheet = self.workbook.worksheet(sheet_name)
                    except gspread.exceptions.WorksheetNotFound:
                        raise ValueError(f"Could not create or access sheet '{sheet_name}'")
            else:
                raise
        
        if worksheet is None:
            raise ValueError(f"Worksheet '{sheet_name}' is None - cannot set headers")
        
        worksheet.update('A1', [headers])
        print(f"✅ Set up {len(headers)} headers in sheet '{sheet_name}'")


# Test connection function
def test_connection():
    """Test Google Sheets connection"""
    try:
        sheets = SheetsManager()
        print("\n📊 Available sheets:")
        for name in sheets.get_sheet_names():
            print(f"  - {name}")
        return True
    except Exception as e:
        print(f"❌ Connection failed: {e}")
        return False


if __name__ == "__main__":
    # Run test when executed directly
    test_connection()




