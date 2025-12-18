# Setup and Testing Guide

## Policy Analysis Sheets

**Note**: `policy_Analysis` and `policy_Analysis_Details` sheets are **NOT referenced in the codebase**. If they exist in your Google Sheet, they can be safely deleted as they are unused.

These sheets are likely manually created or from an older version. Since they're not in `setup_sheet_headers.py` or referenced anywhere in the code, they won't affect functionality if deleted.

## Installing Dependencies

To run the AI-powered comparison, you need to install the AI packages:

### Option 1: Using Virtual Environment (Recommended)

```bash
cd "/Users/amberuser/Desktop/Property Content Goldmine/AI-POC-s"
python3 -m venv venv
source venv/bin/activate
pip install openai anthropic python-dotenv
```

### Option 2: Using --user flag

```bash
pip3 install --user openai anthropic python-dotenv
```

### Option 3: Install all requirements

```bash
pip3 install --user -r requirements.txt
```

## Environment Variables

Create a `.env` file in the project root with your API keys:

```bash
# .env file
LLM_PROVIDER=openai  # or "anthropic"
OPENAI_API_KEY=your_openai_api_key_here
OPENAI_MODEL=gpt-4o

# OR for Anthropic:
# ANTHROPIC_API_KEY=your_anthropic_api_key_here
# ANTHROPIC_MODEL=claude-3-5-sonnet-20241022
```

## Testing the AI Flow

After installing dependencies and setting up API keys:

```bash
cd "/Users/amberuser/Desktop/Property Content Goldmine/AI-POC-s"
python3 v0_property_comparison.py
```

This will:
1. Read properties from `Input_Properties` sheet
2. Compare properties using rule-based logic for most sections
3. Use AI for:
   - **Payment & Cancellation**: Full AI analysis
   - **FAQs**: AI identifies missing FAQs in Amber
4. Write results to `V0_Comparison_Results` sheet

## What's Using AI?

**Payment & Cancellation Section**:
- Uses AI to analyze what UHomes has that Amber doesn't
- Identifies improvements needed for Amber
- Generates summary of differences
- **No rule-based counts** - pure AI analysis

**FAQ Section**:
- Keeps rule-based count comparison
- Uses AI to identify FAQs that UHomes has but Amber doesn't
- Shows missing FAQs in the sheet

## AI Implementation

We're using **pure Python with direct API calls**:
- ✅ Direct OpenAI API calls (via `openai` package)
- ✅ Direct Anthropic API calls (via `anthropic` package)
- ❌ NOT using LangChain
- ❌ NOT using LangGraph

See `AI_IMPLEMENTATION_NOTES.md` for details.

