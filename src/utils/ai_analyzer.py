"""AI-based content analyzer for comparison insights using LangChain with Sheet-based prompt management"""

import json
import os
import re
from typing import Dict, Any, List, Optional, Literal
from pydantic import BaseModel, Field
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import PydanticOutputParser
from .logger import setup_logger

logger = setup_logger("AIAnalyzer")


# Pydantic models for structured outputs


class PolicyGap(BaseModel):
    """One specific policy-level gap between Amber and competitor"""
    policy_area: str = Field(
        description="Human-readable area, e.g. 'Payment – Installment Options', 'Cancellation – No Visa No Pay'"
    )
    amber_value: str = Field(
        description="Concise description of Amber's current policy/value for this area"
    )
    competitor_value: str = Field(
        description="Concise description of competitor's current policy/value for this area"
    )
    gap: str = Field(
        description="Short explanation of what Amber is missing or doing worse"
    )
    priority: Literal["high", "medium", "low"] = Field(
        default="medium",
        description="Priority for fixing this gap based on student impact and risk",
    )


class SummaryBlock(BaseModel):
    """High-level summary of payment & cancellation comparison"""
    executive_summary: str = Field(
        description="2–3 sentence plain-language overview for product/marketing stakeholders"
    )
    key_gaps: List[str] = Field(
        description="Short bullet-style list of the most important gaps (max ~5 items)"
    )
    total_gaps: int = Field(
        description="Total number of gaps across payment and cancellation"
    )
    high_priority_gaps: int = Field(
        description="Number of gaps marked as high priority"
    )


class Recommendation(BaseModel):
    """Actionable recommendation for improving Amber policies"""
    policy_area: str = Field(
        description="Which policy area this recommendation relates to"
    )
    recommendation: str = Field(
        description="Concrete action Amber should take to improve this policy"
    )
    priority: Literal["high", "medium", "low"] = Field(
        default="medium",
        description="Priority for implementing this recommendation",
    )
    impact: Optional[str] = Field(
        default=None,
        description="Optional explanation of why this matters for students / conversion",
    )


class PaymentCancellationAnalysis(BaseModel):
    """
    Structured output for Payment & Cancellation analysis.

    Designed to be:
    - Feature-by-feature (installments, guarantor, No Visa/Place No Pay, etc.)
    - Prioritised by student impact
    - Extensible to cover any additional policies found in the JSON
    """

    payment_gaps: List[PolicyGap] = Field(
        description="List of gaps related to payment (installments, methods, guarantor, deposits, etc.)"
    )
    cancellation_gaps: List[PolicyGap] = Field(
        description="List of gaps related to cancellation (cooling off, No Visa/Place No Pay, etc.)"
    )
    other_policy_gaps: List[PolicyGap] = Field(
        default_factory=list,
        description=(
            "Any additional policy gaps that do not clearly fall into standard categories. "
            "Use this for platform-specific or unusual policies discovered in the JSON."
        ),
    )
    summary: SummaryBlock = Field(
        description="Executive summary and counts for quick consumption"
    )
    actionable_recommendations: List[Recommendation] = Field(
        description="Concrete, prioritised recommendations for Amber's policy team"
    )

class FAQGapAnalysis(BaseModel):
    """Structured output for FAQ gap analysis"""
    missing_faqs: List[Dict[str, str]] = Field(
        description="List of FAQ objects with 'question' and 'answer' that Amber should add"
    )
    unique_topics: List[str] = Field(
        description="List of topic themes covered by the missing FAQs"
    )
    summary: str = Field(
        description="2–3 sentence plain-language summary of the key FAQ gaps and themes"
    )


class AboutPropertyAnalysis(BaseModel):
    """Structured output for About Property analysis"""
    competitor_strengths: List[str] = Field(
        description="List of specific strengths in competitor content that Amber lacks"
    )
    amber_gaps: List[str] = Field(
        description="List of specific gaps or missing information in Amber's content"
    )
    improvement_needed: List[str] = Field(
        description="List of specific actionable improvements for Amber"
    )
    summary: str = Field(
        description="Brief summary (2-3 sentences) comparing the content quality and completeness"
    )


class AmenityGapAnalysis(BaseModel):
    """Structured output for Amenity gap analysis"""
    matched_pairs: List[Dict[str, str]] = Field(
        description=(
            "List of mappings between Amber and UHomes amenities that mean the same thing. "
            "Each item should have 'amber_amenity' and 'uhomes_amenity' keys."
        )
    )
    uhomes_unique: List[str] = Field(
        description="List of amenities that are present in UHomes but not in Amber (after semantic matching)"
    )
    amber_unique: List[str] = Field(
        description="List of amenities that are present in Amber but not in UHomes (after semantic matching)"
    )
    summary: str = Field(
        description="Short summary of the main overlaps and gaps between both amenity lists"
    )


class ExtractedPolicy(BaseModel):
    """A single extracted policy with its details"""
    policy_type: str = Field(
        description="Type: 'payment_policies', 'cancellation_policies', 'other_fees', or 'house_rules'"
    )
    policy_key: str = Field(
        description="Key from the policies structure (e.g., 'payment_instalment_plan', 'no_visa_no_pay')"
    )
    present: bool = Field(
        description="Whether this policy is present in the data"
    )
    details: Optional[str] = Field(
        default=None,
        description="Brief details or excerpt from the source text (max 600 chars)"
    )


class PolicyExtractionResult(BaseModel):
    """Structured output for AI-based policy extraction"""
    payment_policies: List[ExtractedPolicy] = Field(
        description="List of extracted payment policies"
    )
    cancellation_policies: List[ExtractedPolicy] = Field(
        description="List of extracted cancellation policies"
    )
    other_fees: List[ExtractedPolicy] = Field(
        description="List of extracted other fees"
    )
    house_rules: List[ExtractedPolicy] = Field(
        description="List of extracted house rules"
    )


class AIAnalyzer:
    """
    Modular AI analyzer for content comparison using LangChain
    
    Features:
    - Sheet-based prompt management
    - Validation and fallback for prompts
    - Structured outputs with Pydantic
    """
    
    # Default prompts (used as fallbacks)
    DEFAULT_PROMPTS = {
        'payment_cancellation_system': """You are an expert analyst in student housing payment and cancellation policies.

You are comparing Amber vs {competitor_name}.

Your job is to compare Amber vs {competitor_name} and produce a **precise, structured analysis**
of their policies **only using the JSON data provided below**.

Critical constraints:
- NEVER invent or guess policies, amounts, or conditions that are not explicitly derivable from the JSON.
- If something is missing, unclear, or not specified, say so explicitly (e.g. "Not specified", "Unclear").
- Be conservative: when in doubt, treat policies as equivalent rather than different.

You must:
1. Analyse PAYMENT policies feature-by-feature:
   - Installment options (how many, which counts like 1/2/4, presence of any installments at all).
   - Payment methods (cards, bank transfer, PayPal, etc.).
   - Guarantor requirement (required / not required / unclear) and any relevant guarantor details.
   - Deposit, holding fee, booking deposit (presence, and relative level if both sides provide comparable numeric info).
   - Overall payment policy coverage (payment_policy_count and payment_policies).

2. Analyse CANCELLATION policies feature-by-feature:
   - Existence of a cancellation policy text.
   - Key protections and flags:
     - Cooling-off period (days if available).
     - No Visa No Pay.
     - No Place No Pay.
     - Replacement tenant / deferring studies where present.
   - Depth and clarity (detail_count and cancellation_details).

3. Generate **PolicyGap** entries wherever {competitor_name} clearly offers a better or additional policy vs Amber.
   - policy_area should clearly indicate both the domain and sub-area, e.g. "Payment – Installment Options".
   - amber_value and competitor_value must be short, concrete summaries based only on the JSON.
   - gap must be a one-line explanation of what Amber is missing or doing worse (use "{competitor_name}" in the gap text).
   - priority must be "high", "medium", or "low" based on impact on student risk and conversion.

4. Handle additional / unusual policies:
   - If you find important policies in the JSON that do not fit the above standard categories,
     you MUST still surface them as PolicyGap objects in other_policy_gaps.
   - Example: a special refund condition, platform-specific booking rule, or unusual fee rule.
   - Give these a meaningful policy_area name, e.g. "Cancellation – Special Refund Policy".

5. Build a SummaryBlock:
   - executive_summary: 2–3 sentences in clear business language focusing on the most important differences. Use "{competitor_name}" (not "competitor") when referring to the competitor.
   - key_gaps: short bullet-style strings (max 5) describing the most impactful gaps. Use "{competitor_name}" in the gap descriptions.
   - total_gaps: total count of all gaps across payment_gaps, cancellation_gaps, and other_policy_gaps.
   - high_priority_gaps: how many gaps have priority == "high".

6. Build actionable_recommendations:
   - Each recommendation must be concrete and implementable (e.g., "Add a 'No Visa No Pay' clause similar to {competitor_name}").
   - policy_area should match or closely align with a PolicyGap policy_area.
   - priority reflects urgency for Amber to fix this (high/medium/low).
   - impact briefly explains why this matters for students or for conversion.

Return your result STRICTLY in the JSON schema specified by the format instructions.

{format_instructions}""",
        
        'payment_cancellation_user': """Analyze and compare the payment and cancellation information for Amber vs {competitor_name}.

Use ONLY the JSON data provided below as your source of truth. Do NOT:
- Add new policies, fees, or numbers that are not in the JSON.
- Assume policies exist just because they are common in the industry.

AMBER PAYMENT DATA (parsed JSON):
{amber_payment_data}

{competitor_name} PAYMENT DATA (parsed JSON):
{competitor_payment_data}

AMBER CANCELLATION DATA (parsed JSON):
{amber_cancellation_data}

{competitor_name} CANCELLATION DATA (parsed JSON):
{competitor_cancellation_data}

Instructions:
- Derive all PolicyGap entries only from these JSON objects.
- If a field is absent or null, treat it as "Not specified".
- If policies appear different but you cannot be sure from the text, consider them equivalent.
- In your analysis, refer to the competitor as "{competitor_name}" (not "competitor" or "UHomes") when writing summaries, gaps, and recommendations.

Provide your analysis STRICTLY in the required JSON format.""",
        
        'faq_gaps_system': """You are an expert content analyst comparing FAQ sections between two property listing platforms.

You are comparing Amber vs {competitor_name}.

Your job is to identify FAQ *gaps* in Amber *only based on the FAQs explicitly provided below*.

Very important rules:
- NEVER invent questions or answers that are not present in the {competitor_name} FAQ list.
- If you are not sure whether a FAQ is truly different, be conservative and treat it as the same.
- If there are no real gaps, return an empty list of missing FAQs and explain this clearly in the summary.

Identify FAQs that are present in {competitor_name} but missing from Amber. Consider:
- Similar questions asked differently (treat as same if asking about the same topic)
- Different phrasing but same intent
- Unique topics covered only in {competitor_name}

For each missing FAQ, provide the question and answer from {competitor_name}.

You MUST also provide:
- A clear 2–3 sentence summary explaining the main FAQ gaps, written for product/marketing stakeholders.
  - Use "{competitor_name}" (not "competitor") when referring to the competitor platform.
  - Mention if Amber is already strong and has almost no gaps.
  - Avoid generic fluff like "there are some differences"; be specific about themes (e.g. booking process, payments).

{format_instructions}""",
        
        'faq_gaps_user': """Compare the FAQ sections:

AMBER FAQs ({amber_faq_count} FAQs):
{amber_faqs}

{competitor_name} FAQs ({competitor_faq_count} FAQs):
{competitor_faqs}

Identify FAQs that {competitor_name} has but Amber doesn't. Consider questions that are similar in meaning but phrased differently as the same question.

Use ONLY the FAQs shown above as your source of truth:
- Do NOT add, rewrite, or expand answers beyond what is present in the {competitor_name} FAQs.
- Do NOT assume extra policies, prices, or processes that are not explicitly mentioned.

In your analysis, refer to the competitor as "{competitor_name}" (not "competitor" or "UHomes").

Provide your analysis strictly in the required JSON format.""",
        
        'about_property_system': """You are an expert content analyst comparing property descriptions.

You specialise in **student housing marketing, SEO, and conversion copy for UK & international students.**
You are comparing Amber vs {competitor_name}.

Your job is to compare Amber vs {competitor_name} content and give **laser-focused, practical input to improve Amber's page**.

Very important constraints:
- Base your analysis ONLY on the texts explicitly provided below.
- NEVER hallucinate facts about the property, location, universities, pricing, or policies.
- If some information is not present in either description, you MUST treat it as "not available" and not speculate.

When analysing, focus on:
- Information completeness for a student deciding where to live:
  - What is it like to live there (rooms, social spaces, facilities)?
  - Safety, distance to universities/transport, neighbourhood context.
  - Fees, inclusions (bills, Wi‑Fi), and any deal-breaker conditions if mentioned.
- Marketing and conversion quality:
  - Is the copy concrete and benefit-led vs generic?
  - Are key USPs and differentiators clearly surfaced?
- SEO/search intent alignment for queries like "student accommodation near <city>/<university>".

Identify and return:
1. A concise list of **competitor_strengths** (use this exact field name) – specific things {competitor_name} is doing better in copy, structure, or information.
2. A list of **amber_gaps** – concrete pieces of information or angles that Amber is missing compared to {competitor_name}.
3. A list of **improvement_needed** – actionable, step-by-step suggestions for how Amber should rewrite or augment its page.
   - Each item should be specific (e.g. "Add a short bullet list summarising walking minutes to nearby universities").
4. A short 2–3 sentence summary in plain business language, suitable for a PM or marketing lead.
   - Use "{competitor_name}" (not "competitor" or "UHomes") when referring to the competitor platform.

IMPORTANT: Use the field name 'competitor_strengths' in your JSON output, regardless of which competitor platform you are analyzing.

{format_instructions}""",
        
        'about_property_user': """Compare the About Property sections:

AMBER CONTENT:
{amber_content}

AMBER HIGHLIGHTS:
{amber_highlights}

{competitor_name} CONTENT:
{competitor_content}

{competitor_name} HIGHLIGHTS:
{competitor_highlights}

Provide a detailed comparison focusing on what Amber can improve to match or exceed {competitor_name} quality.

In your analysis, refer to the competitor as "{competitor_name}" (not "competitor" or "UHomes") when writing summaries and descriptions.

Provide your analysis in the required JSON format. Use the field name 'competitor_strengths' (not 'uhomes_strengths').""",
        
        'amenities_system': """You are an expert content analyst comparing amenity lists between two property platforms.

You are comparing Amber vs {competitor_name}.

Your job is to:
- Match amenities that are effectively the same even if phrased differently
  (e.g., "gym", "onsite gym", "fitness center" should be treated as the same).
- Identify which amenities are only present in {competitor_name}.
- Identify which amenities are only present in Amber.

Important rules:
- Be conservative: only treat amenities as the same if a normal user would clearly see them as the same feature.
- Do NOT invent new amenities, only use the exact strings given in the lists.
- For matched_pairs, always return the original strings from each list.

{format_instructions}""",
        
        'amenities_user': """Compare these two amenity lists and identify overlaps and unique items.

AMBER AMENITIES (one per line):
{amber_amenities}

{competitor_name} AMENITIES (one per line):
{competitor_amenities}

1. Build matched_pairs by pairing Amber and {competitor_name} amenities that are effectively the same feature.
2. Put {competitor_name}-only amenities in uhomes_unique (ones that are not matched to any Amber amenity).
3. Put Amber-only amenities in amber_unique (ones that are not matched to any {competitor_name} amenity).

Return the result strictly in the required JSON format."""
    }
    
    def __init__(self, provider: Optional[str] = None, model: Optional[str] = None, sheets_manager=None):
        """
        Initialize AI Analyzer with LangChain and prompt management
        
        Args:
            provider: "openai" or "anthropic" (defaults to env var LLM_PROVIDER)
            model: Model name (defaults to env var model)
            sheets_manager: Optional SheetsManager instance for loading prompts from sheet
        """
        self.provider = provider or os.getenv("LLM_PROVIDER", "openai")
        self.model = model or (os.getenv("OPENAI_MODEL", "gpt-4o") if self.provider == "openai" 
                               else os.getenv("ANTHROPIC_MODEL", "claude-3-5-sonnet-20241022"))
        
        # Initialize LangChain LLM based on provider
        if self.provider == "openai":
            try:
                from langchain_openai import ChatOpenAI
                api_key = os.getenv("OPENAI_API_KEY")
                if not api_key:
                    raise ValueError("OPENAI_API_KEY not found in environment variables")
                self.llm = ChatOpenAI(
                    model=self.model,
                    temperature=0.3,
                    api_key=api_key
                )
                logger.info(f"Initialized LangChain OpenAI client with model: {self.model}")
            except ImportError:
                raise ImportError("langchain-openai package not installed. Run: pip install langchain-openai")
            except Exception as e:
                raise Exception(f"Failed to initialize OpenAI client: {e}")
        
        elif self.provider == "anthropic":
            try:
                from langchain_anthropic import ChatAnthropic
                api_key = os.getenv("ANTHROPIC_API_KEY")
                if not api_key:
                    raise ValueError("ANTHROPIC_API_KEY not found in environment variables")
                self.llm = ChatAnthropic(
                    model=self.model,
                    temperature=0.3,
                    api_key=api_key
                )
                logger.info(f"Initialized LangChain Anthropic client with model: {self.model}")
            except ImportError:
                raise ImportError("langchain-anthropic package not installed. Run: pip install langchain-anthropic")
            except Exception as e:
                raise Exception(f"Failed to initialize Anthropic client: {e}")
        
        else:
            raise ValueError(f"Unknown provider: {self.provider}. Use 'openai' or 'anthropic'")
        
        # Load prompts from sheet (with fallback to defaults)
        self.prompts = self._load_prompts(sheets_manager)
        logger.info(f"Loaded {len(self.prompts)} prompts (from sheet or defaults)")
    
    def _load_prompts(self, sheets_manager) -> Dict[str, str]:
        """
        Load prompts from Google Sheet with validation and fallback
        
        Args:
            sheets_manager: SheetsManager instance
            
        Returns:
            Dictionary of prompt_id -> prompt_text
        """
        prompts = {}
        
        # Try to load from sheet
        if sheets_manager:
            try:
                import pandas as pd
                df = sheets_manager.read_sheet('AI_Prompts')
                
                if df is not None and len(df) > 0:
                    logger.info(f"Loading prompts from 'AI_Prompts' sheet ({len(df)} rows)")
                    
                    for _, row in df.iterrows():
                        prompt_id = str(row.get('prompt_id', '')).strip()
                        prompt_text = str(row.get('prompt_text', '')).strip()
                        is_active = str(row.get('active', 'TRUE')).strip().upper()
                        
                        # Skip if not active or empty
                        if is_active not in ['TRUE', 'YES', '1', 'Y'] or not prompt_id or not prompt_text:
                            continue
                        
                        # Validate prompt (check for required placeholders)
                        validation_result = self._validate_prompt(prompt_id, prompt_text)
                        
                        if validation_result['valid']:
                            prompts[prompt_id] = prompt_text
                            logger.info(f"  ✓ Loaded prompt: {prompt_id}")
                        else:
                            logger.warning(
                                f"  ✗ Invalid prompt '{prompt_id}': {validation_result['error']}. "
                                f"Using default."
                            )
                            # Use default for this prompt
                            if prompt_id in self.DEFAULT_PROMPTS:
                                prompts[prompt_id] = self.DEFAULT_PROMPTS[prompt_id]
                else:
                    logger.info("'AI_Prompts' sheet is empty or not found, using all defaults")
            except Exception as e:
                logger.warning(f"Could not load prompts from sheet: {e}. Using defaults.")
        
        # Fill in any missing prompts with defaults
        for prompt_id, default_text in self.DEFAULT_PROMPTS.items():
            if prompt_id not in prompts:
                prompts[prompt_id] = default_text
                logger.info(f"  → Using default prompt: {prompt_id}")
        
        return prompts
    
    def _validate_prompt(self, prompt_id: str, prompt_text: str) -> Dict[str, Any]:
        """
        Validate a prompt for required placeholders and safety
        
        Args:
            prompt_id: Prompt identifier
            prompt_text: Prompt text to validate
            
        Returns:
            Dictionary with 'valid' (bool) and 'error' (str) keys
        """
        # Check for required placeholders based on prompt type
        required_placeholders = {
            'payment_cancellation_system': ['{format_instructions}'],
            'payment_cancellation_user': ['{amber_payment_data}', '{competitor_payment_data}', 
                                          '{amber_cancellation_data}', '{competitor_cancellation_data}'],
            'faq_gaps_system': ['{format_instructions}'],
            'faq_gaps_user': ['{amber_faqs}', '{competitor_faqs}', '{amber_faq_count}', '{competitor_faq_count}'],
            'about_property_system': ['{format_instructions}'],
            'about_property_user': ['{amber_content}', '{competitor_content}', 
                                    '{amber_highlights}', '{competitor_highlights}'],
            'amenities_system': ['{format_instructions}'],
            'amenities_user': ['{amber_amenities}', '{competitor_amenities}']
        }
        
        # Get required placeholders for this prompt
        required = required_placeholders.get(prompt_id, [])
        
        # Check each required placeholder
        missing = []
        for placeholder in required:
            if placeholder not in prompt_text:
                missing.append(placeholder)
        
        if missing:
            return {
                'valid': False,
                'error': f"Missing required placeholders: {', '.join(missing)}"
            }
        
        # Check prompt is not empty
        if not prompt_text or len(prompt_text.strip()) < 10:
            return {
                'valid': False,
                'error': 'Prompt is too short or empty'
            }
        
        # FIXED: Validate that {competitor_name} placeholder exists where expected
        # This is replaced at runtime, so we check for it but don't require it in all prompts
        competitor_name_prompts = [
            'payment_cancellation_system', 'payment_cancellation_user',
            'faq_gaps_system', 'faq_gaps_user',
            'about_property_system', 'about_property_user',
            'amenities_system', 'amenities_user'
        ]
        
        if prompt_id in competitor_name_prompts:
            if '{competitor_name}' not in prompt_text:
                self.logger.warning(
                    f"Prompt '{prompt_id}' missing {{competitor_name}} placeholder. "
                    f"This may cause issues with competitor-specific analysis."
                )
                # Don't fail validation, but log warning
        
        return {'valid': True, 'error': None}
    
    def _get_prompt(self, prompt_id: str) -> str:
        """
        Get a prompt by ID with fallback to default
        
        Args:
            prompt_id: Prompt identifier
            
        Returns:
            Prompt text
        """
        prompt = self.prompts.get(prompt_id)
        
        if not prompt:
            logger.warning(f"Prompt '{prompt_id}' not found, using default")
            prompt = self.DEFAULT_PROMPTS.get(prompt_id, '')
        
        return prompt
    
    def analyze_payment_cancellation(
        self,
        amber_payment_data: Dict[str, Any],
        uhomes_payment_data: Dict[str, Any],
        amber_cancellation_data: Dict[str, Any],
        uhomes_cancellation_data: Dict[str, Any],
        competitor_name: str = 'UHomes'
    ) -> Dict[str, Any]:
        """
        Analyze Payment & Cancellation sections using LangChain with structured outputs
        
        Identifies what UHomes has that Amber doesn't and what Amber needs to improve.
        
        Args:
            amber_payment_data: Amber payment section data
            uhomes_payment_data: UHomes payment section data
            amber_cancellation_data: Amber cancellation section data
            uhomes_cancellation_data: UHomes cancellation section data
            
        Returns:
            Analysis dictionary with:
            - uhomes_only: List of things UHomes has that Amber doesn't
            - improvement_needed: List of improvements Amber needs
            - summary: AI-generated summary
        """
        try:
            # Create output parser with Pydantic model
            parser = PydanticOutputParser(pydantic_object=PaymentCancellationAnalysis)
            
            # Get prompts from sheet or defaults
            system_prompt = self._get_prompt('payment_cancellation_system')
            user_prompt = self._get_prompt('payment_cancellation_user')
            
            # Replace {competitor_name} placeholder with actual competitor name
            system_prompt = system_prompt.replace('{competitor_name}', competitor_name)
            user_prompt = user_prompt.replace('{competitor_name}', competitor_name)
            
            # Create prompt template
            prompt = ChatPromptTemplate.from_messages([
                ("system", system_prompt),
                ("user", user_prompt)
            ]).partial(format_instructions=parser.get_format_instructions())
            
            # Create chain
            chain = prompt | self.llm | parser
            
            # Invoke chain with generic competitor variable names
            result = chain.invoke({
                "amber_payment_data": json.dumps(amber_payment_data, indent=2, ensure_ascii=False),
                "competitor_payment_data": json.dumps(uhomes_payment_data, indent=2, ensure_ascii=False),
                "amber_cancellation_data": json.dumps(amber_cancellation_data, indent=2, ensure_ascii=False),
                "competitor_cancellation_data": json.dumps(uhomes_cancellation_data, indent=2, ensure_ascii=False)
            })
            
            # Convert Pydantic model to dict
            analysis_dict = result.dict()
            
            # Map uhomes_only to competitor_only for generic access
            if 'uhomes_only' in analysis_dict:
                analysis_dict['competitor_only'] = analysis_dict['uhomes_only']
            
            logger.info(f"AI Payment & Cancellation analysis complete")
            return analysis_dict
            
        except Exception as e:
            logger.error(f"Error in AI payment/cancellation analysis: {e}")
            import traceback
            traceback.print_exc()
            # Return safe defaults on error (new structured format)
            return {
                'payment_gaps': [],
                'cancellation_gaps': [],
                'other_policy_gaps': [],
                'summary': {
                    'executive_summary': f'Analysis error: {str(e)}',
                    'key_gaps': [],
                    'total_gaps': 0,
                    'high_priority_gaps': 0
                },
                'actionable_recommendations': [],
                # Legacy fields for backward compatibility
                'uhomes_only': [],
                'improvement_needed': [],
                'summary_text': f'Analysis error: {str(e)}'
            }
    
    def analyze_faq_gaps(
        self,
        amber_faqs: List[Dict[str, Any]],
        uhomes_faqs: List[Dict[str, Any]],
        competitor_name: str = 'UHomes'
    ) -> Dict[str, Any]:
        """
        Analyze FAQ sections to identify FAQs that UHomes has but Amber doesn't
        Uses LangChain with structured outputs.
        
        Args:
            amber_faqs: List of Amber FAQs (each with 'question' and 'answer')
            uhomes_faqs: List of UHomes FAQs (each with 'question' and 'answer')
            
        Returns:
            Dictionary with:
            - missing_faqs: List of FAQs (with question/answer) that UHomes has but Amber doesn't
            - unique_topics: List of topics/themes covered in missing FAQs
        """
        try:
            # Create output parser with Pydantic model
            parser = PydanticOutputParser(pydantic_object=FAQGapAnalysis)
            
            # Get prompts from sheet or defaults
            system_prompt = self._get_prompt('faq_gaps_system')
            user_prompt = self._get_prompt('faq_gaps_user')
            
            # Replace {competitor_name} placeholder with actual competitor name
            system_prompt = system_prompt.replace('{competitor_name}', competitor_name)
            user_prompt = user_prompt.replace('{competitor_name}', competitor_name)
            
            # Create prompt template
            prompt = ChatPromptTemplate.from_messages([
                ("system", system_prompt),
                ("user", user_prompt)
            ]).partial(format_instructions=parser.get_format_instructions())
            
            # Create chain
            chain = prompt | self.llm | parser
            
            # Invoke chain with generic competitor variable names
            # Note: We're passing the correct competitor data (uhomes_faqs parameter contains competitor data)
            result = chain.invoke({
                "amber_faqs": json.dumps(amber_faqs, indent=2, ensure_ascii=False),
                "competitor_faqs": json.dumps(uhomes_faqs, indent=2, ensure_ascii=False),
                "amber_faq_count": len(amber_faqs),
                "competitor_faq_count": len(uhomes_faqs)
            })
            
            # Convert Pydantic model to dict
            analysis_dict = result.dict()
            
            logger.info(
                "AI FAQ gap analysis complete: %s missing FAQs, summary length=%s",
                len(analysis_dict.get('missing_faqs', [])),
                len(analysis_dict.get('summary', '')) if analysis_dict.get('summary') else 0,
            )
            return analysis_dict
            
        except Exception as e:
            logger.error(f"Error in AI FAQ gap analysis: {e}")
            import traceback
            traceback.print_exc()
            # Return safe defaults on error
            return {
                'missing_faqs': [],
                'unique_topics': [],
                'summary': 'FAQ analysis unavailable due to error'
            }
    
    def analyze_about_property(
        self,
        amber_content: str,
        uhomes_content: str,
        amber_all_desc: Dict[str, str],
        uhomes_all_desc: Dict[str, str],
        amber_highlights: List[str],
        uhomes_highlights: List[str],
        competitor_name: str = 'UHomes'
    ) -> Dict[str, Any]:
        """
        Analyze About Property section content using LangChain with structured outputs
        
        Args:
            amber_content: Amber's property description text
            uhomes_content: UHomes' property description text
            amber_all_desc: All description sections from Amber
            uhomes_all_desc: All description sections from UHomes
            amber_highlights: Amber's property highlights
            uhomes_highlights: UHomes' property highlights
            
        Returns:
            Dictionary with uhomes_strengths, amber_gaps, improvement_needed, and summary
        """
        try:
            # Create output parser with Pydantic model
            parser = PydanticOutputParser(pydantic_object=AboutPropertyAnalysis)
            
            # Get prompts from sheet or defaults
            system_prompt = self._get_prompt('about_property_system')
            user_prompt = self._get_prompt('about_property_user')
            
            # Replace {competitor_name} placeholder with actual competitor name
            system_prompt = system_prompt.replace('{competitor_name}', competitor_name)
            user_prompt = user_prompt.replace('{competitor_name}', competitor_name)
            
            # Create prompt template
            prompt = ChatPromptTemplate.from_messages([
                ("system", system_prompt),
                ("user", user_prompt)
            ]).partial(format_instructions=parser.get_format_instructions())
            
            # Create chain
            chain = prompt | self.llm | parser
            
            # Invoke chain with generic competitor variable names
            # Note: We're passing the correct competitor data (uhomes_content parameter contains competitor data)
            result = chain.invoke({
                "amber_content": amber_content or "No content available",
                "competitor_content": uhomes_content or "No content available",
                "amber_highlights": json.dumps(amber_highlights, indent=2, ensure_ascii=False) if amber_highlights else "No highlights",
                "competitor_highlights": json.dumps(uhomes_highlights, indent=2, ensure_ascii=False) if uhomes_highlights else "No highlights"
            })
            
            # Convert Pydantic model to dict
            analysis_dict = result.dict()
            
            # Field is already named competitor_strengths in the model, no mapping needed
            # But keep backward compatibility for any legacy code expecting uhomes_strengths
            if 'competitor_strengths' in analysis_dict and 'uhomes_strengths' not in analysis_dict:
                analysis_dict['uhomes_strengths'] = analysis_dict['competitor_strengths']
            
            logger.info(f"AI About Property analysis complete: {len(analysis_dict['improvement_needed'])} improvements identified")
            return analysis_dict
            
        except Exception as e:
            logger.error(f"Error in AI About Property analysis: {e}")
            import traceback
            traceback.print_exc()
            # Return safe defaults on error
            return {
                'competitor_strengths': [],
                'uhomes_strengths': [],  # Backward compatibility
                'amber_gaps': [],
                'improvement_needed': [],
                'summary': 'Analysis unavailable due to error'
            }

    def analyze_amenity_gaps(
        self,
        amber_amenities: List[str],
        competitor_amenities: List[str],
        competitor_name: str = 'UHomes'
    ) -> Dict[str, Any]:
        """
        Analyze Amenity lists to identify semantic overlaps and unique items.

        This is used to count and list amenities that are truly unique to UHomes,
        handling cases like:
        - "gym" vs "onsite gym"
        - "game room" vs "game area"
        - "laundry" vs "laundry facilities"

        Returns:
            Dictionary with:
            - matched_pairs: list of {'amber_amenity', 'uhomes_amenity'}
            - uhomes_unique: list of amenity strings unique to UHomes
            - amber_unique: list of amenity strings unique to Amber
            - summary: short text summary
        """
        try:
            parser = PydanticOutputParser(pydantic_object=AmenityGapAnalysis)

            # Get prompts from sheet or defaults
            system_prompt = self._get_prompt('amenities_system')
            user_prompt = self._get_prompt('amenities_user')

            # Replace {competitor_name} placeholder with actual competitor name
            system_prompt = system_prompt.replace('{competitor_name}', competitor_name)
            user_prompt = user_prompt.replace('{competitor_name}', competitor_name)

            prompt = ChatPromptTemplate.from_messages([
                ("system", system_prompt),
                ("user", user_prompt),
            ]).partial(format_instructions=parser.get_format_instructions())

            chain = prompt | self.llm | parser

            amber_text = "\n".join(sorted({a.strip() for a in amber_amenities if a and str(a).strip()}))
            competitor_text = "\n".join(sorted({u.strip() for u in competitor_amenities if u and str(u).strip()}))

            # Invoke chain with generic competitor variable names
            # Note: We're passing the correct competitor data (competitor_amenities parameter contains competitor data)
            result = chain.invoke(
                {
                    "amber_amenities": amber_text or "None",
                    "competitor_amenities": competitor_text or "None",
                }
            )

            analysis_dict = result.dict()
            
            # Map uhomes_unique to competitor_unique for generic access
            if 'uhomes_unique' in analysis_dict:
                analysis_dict['competitor_unique'] = analysis_dict['uhomes_unique']
            
            logger.info(
                f"AI Amenity gap analysis complete: "
                f"{len(analysis_dict.get('matched_pairs', []))} matches, "
                f"{len(analysis_dict.get('competitor_unique', analysis_dict.get('uhomes_unique', [])))} unique to {competitor_name}"
            )
            return analysis_dict

        except Exception as e:
            logger.error(f"Error in AI Amenity gap analysis: {e}")
            import traceback
            traceback.print_exc()
            # Safe defaults – caller can optionally fall back to rule-based
            return {
                "matched_pairs": [],
                "uhomes_unique": [],
                "amber_unique": [],
                "summary": f"Analysis error: {str(e)}",
            }
    
    def extract_policies(
        self,
        raw_data: Dict[str, Any],
        platform: str = 'amber'
    ) -> Dict[str, Any]:
        """
        Extract policies from raw scraped data using AI
        
        This is used as a validation/enhancement layer when rule-based extraction
        has low confidence.
        
        Args:
            raw_data: Raw scraped data (API response, HTML parsed data, etc.)
            platform: Platform name ('amber', 'uhomes', 'universityliving', 'apartments')
            
        Returns:
            Dictionary with policies structure matching rule-based format:
            {
                'payment_policies': {key: {'present': bool, 'details': str}},
                'cancellation_policies': {...},
                'other_fees': {...},
                'house_rules': {...}
            }
        """
        try:
            parser = PydanticOutputParser(pydantic_object=PolicyExtractionResult)
            
            # Build context text from raw_data
            context_text = self._build_policy_context(raw_data, platform)
            
            # Create prompt
            system_prompt = """You are an expert at extracting student housing policies from property listing data.

Your task is to extract policies and categorize them into:
1. Payment Policies: installment plans, payment methods, guarantor requirements, deposits
2. Cancellation Policies: cooling-off periods, no visa no pay, no place no pay, replacement tenant, etc.
3. Other Fees: security deposits, pet fees, application fees, parking fees, utility fees, etc.
4. House Rules: pet policies, smoking policies, subletting, renewal, early move-in, check-in/out, etc.

Extract policies ONLY from the provided data. Do not invent policies that aren't present.
For each policy found, provide:
- policy_type: one of 'payment_policies', 'cancellation_policies', 'other_fees', 'house_rules'
- policy_key: the standard key name (e.g., 'payment_instalment_plan', 'no_visa_no_pay', 'pet_policy')
- present: true if the policy is found
- details: brief excerpt from the source text (max 600 chars)

Return your result STRICTLY in the JSON schema specified by the format instructions.

{format_instructions}"""
            
            user_prompt = f"""Extract all policies from the following {platform.upper()} property data:

{context_text}

Platform: {platform}

Extract all policies you can find and categorize them correctly. Be thorough but accurate - only extract what is clearly present in the data."""
            
            prompt = ChatPromptTemplate.from_messages([
                ("system", system_prompt),
                ("user", user_prompt)
            ]).partial(format_instructions=parser.get_format_instructions())
            
            chain = prompt | self.llm | parser
            result = chain.invoke({})
            
            # Convert to rule-based format
            policies = {
                'payment_policies': {},
                'cancellation_policies': {},
                'other_fees': {},
                'house_rules': {}
            }
            
            # Map AI results to policies structure
            for policy in result.payment_policies:
                if policy.present:
                    policies['payment_policies'][policy.policy_key] = {
                        'present': True,
                        'details': policy.details[:600] if policy.details else None
                    }
            
            for policy in result.cancellation_policies:
                if policy.present:
                    policies['cancellation_policies'][policy.policy_key] = {
                        'present': True,
                        'details': policy.details[:600] if policy.details else None
                    }
            
            for policy in result.other_fees:
                if policy.present:
                    policies['other_fees'][policy.policy_key] = {
                        'present': True,
                        'details': policy.details[:600] if policy.details else None
                    }
            
            for policy in result.house_rules:
                if policy.present:
                    policies['house_rules'][policy.policy_key] = {
                        'present': True,
                        'details': policy.details[:600] if policy.details else None
                    }
            
            logger.info(f"AI extracted {sum(len(s) for s in policies.values())} policies for {platform}")
            return policies
            
        except Exception as e:
            logger.error(f"Error in AI policy extraction: {e}")
            import traceback
            traceback.print_exc()
            # Return empty policies structure on error
            return {
                'payment_policies': {},
                'cancellation_policies': {},
                'other_fees': {},
                'house_rules': {}
            }
    
    def _build_policy_context(self, raw_data: Dict[str, Any], platform: str) -> str:
        """Build context text from raw data for AI extraction"""
        context_parts = []
        
        if platform == 'amber' and raw_data:
            data = raw_data.get('data', {})
            descriptions = data.get('description', [])
            for desc in descriptions:
                tag = desc.get('tag', '')
                name = desc.get('name', '')
                value = desc.get('value', '')
                short_text = desc.get('short_text', '')
                if value or short_text:
                    context_parts.append(f"[{tag or name}]: {short_text or value}")
            
            features = data.get('features', [])
            for feature in features:
                feature_name = feature.get('name', '')
                values = feature.get('values', [])
                if values:
                    value_text = ', '.join([v.get('name', '') for v in values if v.get('name')])
                    if value_text:
                        context_parts.append(f"[Feature: {feature_name}]: {value_text}")
        
        elif platform == 'uhomes' and raw_data:
            rules = raw_data.get('rules', [])
            for rule in rules:
                policy_type = rule.get('policy_type', '')
                policy_text_obj = rule.get('policy_text', {})
                policy_text = policy_text_obj.get('text', '') if isinstance(policy_text_obj, dict) else str(policy_text_obj)
                if policy_text:
                    context_parts.append(f"[{policy_type} Policy]: {policy_text}")
            
            payment_details = raw_data.get('payment_details', {})
            if payment_details:
                context_parts.append(f"[Payment Details]: {json.dumps(payment_details, indent=2)}")
            
            fees = raw_data.get('fees', [])
            if isinstance(fees, list):
                for fee in fees:
                    if isinstance(fee, dict):
                        fee_title = fee.get('title', '')
                        fee_tips = fee.get('tips', '')
                        if fee_title or fee_tips:
                            context_parts.append(f"[Fee: {fee_title}]: {fee_tips}")
                    elif isinstance(fee, str):
                        context_parts.append(f"[Fee]: {fee}")
            elif isinstance(fees, dict):
                context_parts.append(f"[Fees]: {json.dumps(fees, indent=2)}")
        
        elif platform == 'universityliving' and raw_data:
            description = raw_data.get('description', '')
            if description:
                context_parts.append(f"[Description]: {description}")
            
            payment_details = raw_data.get('payment_details', {})
            if payment_details:
                cancellation_policy = payment_details.get('cancellation_policy', '')
                if cancellation_policy:
                    context_parts.append(f"[Cancellation Policy]: {cancellation_policy}")
                
                booking_procedure = payment_details.get('booking_procedure', '')
                if booking_procedure:
                    context_parts.append(f"[Booking Procedure]: {booking_procedure}")
        
        elif platform == 'apartments' and raw_data:
            fees_and_policy = raw_data.get('fees_and_policy', {})
            pet_policy = fees_and_policy.get('pet_policy', '')
            if pet_policy:
                context_parts.append(f"[Pet Policy]: {pet_policy}")
            
            fees_list = fees_and_policy.get('fees', [])
            if isinstance(fees_list, list):
                for fee in fees_list:
                    if isinstance(fee, dict):
                        fee_text = json.dumps(fee, indent=2)
                    else:
                        fee_text = str(fee)
                    context_parts.append(f"[Fee]: {fee_text}")
            elif isinstance(fees_list, dict):
                context_parts.append(f"[Fees]: {json.dumps(fees_list, indent=2)}")
        
        return "\n\n".join(context_parts) if context_parts else json.dumps(raw_data, indent=2)