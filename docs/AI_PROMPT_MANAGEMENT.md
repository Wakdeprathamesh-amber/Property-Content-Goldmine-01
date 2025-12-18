# AI Prompt Management System

## Overview

The AI Prompt Management System allows you to manage all AI prompts used in the comparison tool through a Google Sheet (`AI_Prompts`), without modifying code. This enables non-technical users to refine prompts while maintaining system reliability.

## Architecture

### Key Components

1. **AI_Prompts Sheet**: Central storage for all prompts
2. **AIAnalyzer**: Loads prompts at runtime with validation
3. **Default Prompts**: Built-in fallbacks in code
4. **Validation System**: Ensures prompts work correctly

### How It Works

```
┌─────────────────────┐
│  AI_Prompts Sheet   │
│  (Google Sheets)    │
└──────────┬──────────┘
           │
           │ Load at startup
           ▼
┌─────────────────────┐      ┌──────────────────┐
│    AIAnalyzer       │      │ Default Prompts  │
│                     │◄─────┤  (Fallback)      │
│  - Validates        │      └──────────────────┘
│  - Uses prompts     │
│  - Logs errors      │
└─────────────────────┘
```

## Sheet Structure

### Columns

| Column | Description | Required | Example |
|--------|-------------|----------|---------|
| `prompt_id` | Unique identifier for the prompt | ✓ | `amenities_system` |
| `section` | Which comparison section uses this | ✓ | `Amenities` |
| `role` | Prompt role (system/user) | ✓ | `system` |
| `prompt_text` | The actual prompt text | ✓ | See examples below |
| `active` | Whether to use this prompt | ✓ | `TRUE` or `FALSE` |
| `last_updated` | When it was last modified | - | `2024-12-15 10:30:00` |
| `notes` | Your notes about this prompt | - | `Adjusted for clarity` |

### Prompt IDs

The system recognizes these prompt IDs:

**Payment & Cancellation:**
- `payment_cancellation_system` - System instructions for payment/cancellation analysis
- `payment_cancellation_user` - User message template with data placeholders

**FAQs:**
- `faq_gaps_system` - System instructions for FAQ gap analysis
- `faq_gaps_user` - User message template for FAQ comparison

**About Property:**
- `about_property_system` - System instructions for property description analysis
- `about_property_user` - User message template for content comparison

**Amenities:**
- `amenities_system` - System instructions for amenity matching
- `amenities_user` - User message template for amenity lists

## Setup

### Initial Setup

Run the setup script to create the `AI_Prompts` sheet with defaults:

```bash
cd AI-POC-s
source venv/bin/activate
python setup_ai_prompts.py
```

### Force Recreation

To delete and recreate the sheet (overwrites any custom changes):

```bash
python setup_ai_prompts.py --force
```

## Editing Prompts

### ✅ Safe Edits

You **CAN** safely edit:

1. **Tone and style**
   - "You are an expert analyst" → "You are a meticulous content analyst"
   
2. **Additional instructions**
   - Add: "Be especially careful about..."
   - Add: "Consider cultural context when..."

3. **Examples and clarifications**
   - Add specific examples
   - Clarify ambiguous terms

4. **Focus areas**
   - Add: "Pay special attention to X"
   - Remove: "Less important: Y"

### ⚠️ Critical: DO NOT Change

**NEVER** remove or modify:

1. **Placeholders in curly braces**: `{format_instructions}`, `{amber_amenities}`, etc.
   - These are replaced with actual data at runtime
   - Removing them breaks the system

2. **JSON output instructions**: Keep phrases like "required JSON format"
   - The system expects structured JSON output

3. **Pydantic field references**: Don't change field names mentioned in prompts

### Example: Safe Edit

**Before:**
```
You are an expert content analyst comparing amenity lists.

Your job is to match amenities that are the same.
```

**After (Safe):**
```
You are a meticulous content analyst comparing amenity lists between two property platforms.

Your job is to carefully match amenities that are effectively the same feature, even if phrased differently.
Be conservative - only match if a typical user would see them as the same amenity.
```

**After (UNSAFE - DON'T DO THIS):**
```
Compare amenities and return a list.

{format_instructions}  ← REMOVED - BREAKS THE SYSTEM!
```

## Validation

### Automatic Validation

The system automatically validates prompts when loading:

1. **Checks for required placeholders**
   - System prompts must have `{format_instructions}`
   - User prompts must have their specific placeholders

2. **Checks prompt length**
   - Prompts must be at least 10 characters

3. **Falls back to defaults on failure**
   - Invalid prompts are logged
   - Default prompts are used instead

### Validation Logs

Check logs to see validation results:

```
✓ Loaded prompt: amenities_system
✗ Invalid prompt 'faq_gaps_user': Missing required placeholders: {amber_faqs}. Using default.
→ Using default prompt: about_property_system
```

## Testing Prompts

### After Editing Prompts

1. **Run the comparison tool:**
   ```bash
   python v0_property_comparison.py
   ```

2. **Check the output:**
   - Review the Google Sheet results
   - Verify JSON columns parse correctly
   - Check that improvements are sensible

3. **Check logs for errors:**
   - Look for "Error in AI ... analysis"
   - Look for validation warnings

### Test One Property

```bash
python v0_property_comparison.py P001
```

## Troubleshooting

### Problem: "Invalid prompt" warnings

**Cause**: Prompt is missing required placeholders

**Solution**: 
1. Check the log to see which placeholders are missing
2. Add them back to the prompt
3. Or set `active=FALSE` to use the default

### Problem: "Analysis error" in results

**Cause**: LLM couldn't parse the prompt or return valid JSON

**Solution**:
1. Review your prompt changes
2. Ensure JSON output instructions are clear
3. Don't remove `{format_instructions}`
4. Test with default prompts first

### Problem: Results are low quality

**Cause**: Prompt is too vague or contradictory

**Solution**:
1. Make instructions more specific
2. Add examples of what you want
3. Remove contradictory instructions
4. Review default prompts for inspiration

## Best Practices

### 1. Document Changes

Use the `notes` column to explain why you changed a prompt:

```
notes: "Made more specific about matching gym/fitness center - 2024-12-15"
```

### 2. Test Incrementally

- Change one prompt at a time
- Test after each change
- Keep a backup of working prompts

### 3. Version Control

Consider keeping a separate document with prompt versions:

```
Version 1 (2024-12-15): Original default
Version 2 (2024-12-16): Added emphasis on semantic matching
Version 3 (2024-12-17): Added examples of gym/fitness center
```

### 4. Use Active Flag

Don't delete prompts - set `active=FALSE` instead:
- Preserves history
- Easy to revert
- Still visible for reference

### 5. Backup Before Major Changes

Copy the entire sheet before making major edits:
- Right-click sheet tab → "Duplicate"
- Name it: "AI_Prompts_Backup_2024-12-15"

## Advanced: Prompt Placeholders

### System Prompts

All system prompts must include:
- `{format_instructions}` - Replaced with JSON schema for output

### User Prompts

**Payment & Cancellation:**
- `{amber_payment_data}` - Amber payment info (JSON)
- `{uhomes_payment_data}` - UHomes payment info (JSON)
- `{amber_cancellation_data}` - Amber cancellation info (JSON)
- `{uhomes_cancellation_data}` - UHomes cancellation info (JSON)

**FAQs:**
- `{amber_faqs}` - Amber FAQ list (JSON)
- `{uhomes_faqs}` - UHomes FAQ list (JSON)
- `{amber_faq_count}` - Number of Amber FAQs
- `{uhomes_faq_count}` - Number of UHomes FAQs

**About Property:**
- `{amber_content}` - Amber description text
- `{uhomes_content}` - UHomes description text
- `{amber_highlights}` - Amber highlights (JSON)
- `{uhomes_highlights}` - UHomes highlights (JSON)

**Amenities:**
- `{amber_amenities}` - Amber amenity list (one per line)
- `{uhomes_amenities}` - UHomes amenity list (one per line)

## Security

### What's Protected

1. **Validation prevents breakage** - Invalid prompts fall back to defaults
2. **Placeholders are checked** - System ensures required data points exist
3. **No code execution** - Prompts are text only, can't run code
4. **Logged operations** - All prompt loading is logged

### What's NOT Protected

1. **Prompt quality** - System can't judge if prompts are "good"
2. **Cost control** - Longer prompts = higher API costs
3. **Bias/tone** - You're responsible for appropriate language

### Recommendations

- **Limit edit access** to 1-2 people who understand AI prompting
- **Review changes** before running on all properties
- **Monitor costs** if prompts get very long
- **Test regularly** to catch quality issues early

## Support

If you encounter issues:

1. Check logs: Look for validation warnings or errors
2. Test defaults: Set `active=FALSE` to verify system works
3. Review this doc: Ensure you followed best practices
4. Check code: `src/utils/ai_analyzer.py` has validation logic

## FAQ

**Q: Can I add new prompt IDs?**
A: Not without code changes. The system only recognizes the 8 prompt IDs listed above.

**Q: What happens if I delete a required placeholder?**
A: The system detects this, logs a warning, and uses the default prompt instead.

**Q: Can I test prompts without affecting production?**
A: Yes, run on a single property: `python v0_property_comparison.py P001`

**Q: How do I revert to defaults?**
A: Run `python setup_ai_prompts.py --force` to reset all prompts.

**Q: Do changes take effect immediately?**
A: Yes, prompts are loaded at startup. Restart the comparison tool to pick up changes.

**Q: Can I use multiple languages?**
A: Yes, you can write prompts in any language. The LLM will respond in that language.

