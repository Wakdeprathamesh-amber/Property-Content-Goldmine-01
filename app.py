"""
FastAPI Application for Property Comparison Tool
Deployed on AWS (EC2/ECS/Lambda) - exposes endpoint for on-demand comparison runs
"""

import os
import json
from datetime import datetime
from typing import Optional
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import JSONResponse
from pydantic import BaseModel

# Load environment variables
from dotenv import load_dotenv
load_dotenv()

# Default to DEV spreadsheet for development/testing
# Override with SPREADSHEET_NAME env var in production
if not os.getenv('SPREADSHEET_NAME'):
    os.environ['SPREADSHEET_NAME'] = 'Property_Comparison_Data_DEV'

app = FastAPI(
    title="Amber Property Comparison API",
    description="On-demand property comparison between Amber and competitors",
    version="1.0.0"
)

# Shared secret for authentication (set in Render env vars)
SHARED_SECRET = os.getenv("SHARED_SECRET", "change-me-in-production")


class RunResponse(BaseModel):
    ok: bool
    processed: int
    run_at: str
    message: str


class HealthResponse(BaseModel):
    status: str
    timestamp: str


class RunComparisonRequest(BaseModel):
    secret: str


@app.get("/", response_model=HealthResponse)
def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat() + "Z"
    }


@app.get("/health", response_model=HealthResponse)
def health():
    """Health check endpoint (alias)"""
    return health_check()


@app.post("/run-comparison", response_model=RunResponse)
def run_comparison(secret: str = Query(..., description="Shared secret for authentication")):
    """
    Run property comparison for all PENDING properties in Input_Properties sheet.
    
    This endpoint:
    1. Reads Input_Properties sheet
    2. Finds rows with status = 'PENDING'
    3. Marks them as 'RUNNING'
    4. Runs the comparison analysis
    5. Writes results to V0_Comparison_Results
    6. Updates status to 'DONE' or 'FAILED'
    
    Args:
        secret: Shared secret for authentication
        
    Returns:
        JSON with ok, processed count, and run timestamp
    """
    # Validate secret
    if secret != SHARED_SECRET:
        raise HTTPException(status_code=401, detail="Unauthorized: Invalid secret")
    
    try:
        # Import here to avoid loading heavy modules on health checks
        from v0_property_comparison import process_pending_properties
        
        # Run the comparison
        result = process_pending_properties()
        
        return {
            "ok": True,
            "processed": result.get("processed", 0),
            "run_at": datetime.utcnow().isoformat() + "Z",
            "message": result.get("message", "Comparison completed")
        }
        
    except Exception as e:
        # Log the error (Render will capture this)
        import traceback
        traceback.print_exc()
        
        raise HTTPException(
            status_code=500,
            detail=f"Comparison failed: {str(e)}"
        )


@app.post("/run-comparison-json")
def run_comparison_json(payload: RunComparisonRequest):
    """
    Alternative endpoint that accepts JSON body (for Google Apps Script).

    Body should contain: {"secret": "your-secret"}

    This endpoint is designed to return quickly and run the heavy work
    (scrape → extract → compare) in the background, so that Google Sheets
    doesn't time out waiting for a long-running request.
    """
    if payload.secret != SHARED_SECRET:
        raise HTTPException(status_code=401, detail="Unauthorized: Invalid secret")

    # Run the pipeline in a background thread so the HTTP request can
    # return immediately. The Sheets status columns will reflect progress.
    import threading

    def _background_job():
        try:
            from v0_property_comparison import process_pending_properties
            process_pending_properties()
        except Exception as e:
            # Let Render logs capture the error; Sheets will show FAILED status
            import traceback
            traceback.print_exc()

    threading.Thread(target=_background_job, daemon=True).start()

    return {
        "ok": True,
        "message": "Run started in background. Check Status / error_message columns and V0_Comparison_Results."
    }


# For local testing
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

