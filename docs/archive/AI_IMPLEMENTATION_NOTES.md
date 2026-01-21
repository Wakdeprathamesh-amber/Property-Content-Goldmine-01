# AI Implementation Notes

## Current AI Stack

**We are using PURE PYTHON with direct API calls** - NOT LangChain/LangGraph.

### Implementation Details

1. **LLMClient (`src/utils/llm_client.py`)**
   - Simple wrapper around OpenAI and Anthropic APIs
   - Direct API calls using official SDKs:
     - `openai` package for OpenAI (GPT-4o)
     - `anthropic` package for Anthropic (Claude)
   - No LangChain or LangGraph dependencies in actual code

2. **AIAnalyzer (`src/utils/ai_analyzer.py`)**
   - Modular AI analyzer class
   - Uses LLMClient for API calls
   - Methods:
     - `analyze_payment_cancellation()` - AI analysis of payment & cancellation policies
     - `analyze_faq_gaps()` - Identifies missing FAQs using AI

### Why Not LangChain/LangGraph?

- **Simpler**: Direct API calls are more straightforward for our use case
- **Lighter**: No need for additional abstraction layers
- **More Control**: Direct access to API parameters and responses
- **Easier Debugging**: Clearer code path without framework overhead

### Requirements.txt

LangChain and LangGraph are listed in `requirements.txt` but **NOT actually used** in the codebase. They can be removed if desired, but keeping them doesn't hurt (they're just not imported/used).

### Configuration

AI is configured via environment variables:
- `LLM_PROVIDER` - "openai" or "anthropic" (default: "openai")
- `OPENAI_API_KEY` - OpenAI API key
- `OPENAI_MODEL` - OpenAI model (default: "gpt-4o")
- `ANTHROPIC_API_KEY` - Anthropic API key
- `ANTHROPIC_MODEL` - Anthropic model (default: "claude-3-5-sonnet-20241022")

### Current Usage

AI is used in `v0_property_comparison.py`:
- **Payment & Cancellation**: Full AI analysis (no rule-based counts)
- **FAQs**: AI identifies missing FAQs (rule-based count still used)

