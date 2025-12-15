"""AI-based content analyzer for comparison insights using LangChain with Sheet-based prompt management"""

import json
import os
import re
from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import PydanticOutputParser
from .logger import setup_logger

logger = setup_logger("AIAnalyzer")


# Pydantic models for structured outputs
class PaymentCancellationAnalysis(BaseModel):
    """Structured output for Payment & Cancellation analysis"""
    uhomes_only: List[str] = Field(
        description="List of specific things UHomes has that Amber doesn't"
    )
    improvement_needed: List[str] = Field(
        description="List of specific improvements Amber should make"
    )
    summary: str = Field(
        description="Brief summary (2-3 sentences) of the comparison"
    )


class FAQGapAnalysis(BaseModel):
    """Structured output for FAQ gap analysis"""
    missing_faqs: List[Dict[str, str]] = Field(
        description="List of FAQ objects with 'question' and 'answer' that Amber should add"
    )
    unique_topics: List[str] = Field(
        description="List of topic themes covered by the missing FAQs"
    )


class AboutPropertyAnalysis(BaseModel):
    """Structured output for About Property analysis"""
    uhomes_strengths: List[str] = Field(
        description="List of specific strengths in UHomes content that Amber lacks"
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
        'payment_cancellation_system': """You are an expert content analyst comparing payment and cancellation policies between two property listing platforms.

Analyze the payment and cancellation information and identify:
1. What UHomes provides that Amber doesn't
2. What Amber needs to improve or add

Focus on:
- Payment methods and options
- Installment plans
- Guarantor requirements
- Deposit information
- Cancellation policies
- Refund policies
- Booking terms
- Any unique features or benefits

{format_instructions}""",
        
        'payment_cancellation_user': """Analyze and compare the payment and cancellation information:

AMBER PAYMENT DATA:
{amber_payment_data}

UHOMES PAYMENT DATA:
{uhomes_payment_data}

AMBER CANCELLATION DATA:
{amber_cancellation_data}

UHOMES CANCELLATION DATA:
{uhomes_cancellation_data}

Provide your analysis in the required JSON format.""",
        
        'faq_gaps_system': """You are an expert content analyst comparing FAQ sections between two property listing platforms.

Identify FAQs that are present in UHomes but missing from Amber. Consider:
- Similar questions asked differently (treat as same if asking about the same topic)
- Different phrasing but same intent
- Unique topics covered only in UHomes

For each missing FAQ, provide the question and answer from UHomes.

{format_instructions}""",
        
        'faq_gaps_user': """Compare the FAQ sections:

AMBER FAQs ({amber_faq_count} FAQs):
{amber_faqs}

UHOMES FAQs ({uhomes_faq_count} FAQs):
{uhomes_faqs}

Identify FAQs that UHomes has but Amber doesn't. Consider questions that are similar in meaning but phrased differently as the same question.

Provide your analysis in the required JSON format.""",
        
        'about_property_system': """You are an expert content analyst comparing property descriptions.

Analyze the quality, completeness, and effectiveness of both property descriptions. Focus on:
- Information completeness (location, amenities, nearby places, transport, universities)
- Writing quality and clarity
- Specific details vs. generic descriptions
- Highlights and key features
- Overall value to prospective students

Identify:
1. What UHomes does better (specific strengths)
2. What information is missing in Amber's content
3. Actionable improvements for Amber (be specific and practical)

{format_instructions}""",
        
        'about_property_user': """Compare the About Property sections:

AMBER CONTENT:
{amber_content}

AMBER HIGHLIGHTS:
{amber_highlights}

UHOMES CONTENT:
{uhomes_content}

UHOMES HIGHLIGHTS:
{uhomes_highlights}

Provide a detailed comparison focusing on what Amber can improve to match or exceed UHomes quality.
Provide your analysis in the required JSON format.""",
        
        'amenities_system': """You are an expert content analyst comparing amenity lists between two property platforms.

Your job is to:
- Match amenities that are effectively the same even if phrased differently
  (e.g., "gym", "onsite gym", "fitness center" should be treated as the same).
- Identify which amenities are only present in UHomes.
- Identify which amenities are only present in Amber.

Important rules:
- Be conservative: only treat amenities as the same if a normal user would clearly see them as the same feature.
- Do NOT invent new amenities, only use the exact strings given in the lists.
- For matched_pairs, always return the original strings from each list.

{format_instructions}""",
        
        'amenities_user': """Compare these two amenity lists and identify overlaps and unique items.

AMBER AMENITIES (one per line):
{amber_amenities}

UHOMES AMENITIES (one per line):
{uhomes_amenities}

1. Build matched_pairs by pairing Amber and UHomes amenities that are effectively the same feature.
2. Put UHomes-only amenities in uhomes_unique (ones that are not matched to any Amber amenity).
3. Put Amber-only amenities in amber_unique (ones that are not matched to any UHomes amenity).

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
            'payment_cancellation_user': ['{amber_payment_data}', '{uhomes_payment_data}', 
                                          '{amber_cancellation_data}', '{uhomes_cancellation_data}'],
            'faq_gaps_system': ['{format_instructions}'],
            'faq_gaps_user': ['{amber_faqs}', '{uhomes_faqs}', '{amber_faq_count}', '{uhomes_faq_count}'],
            'about_property_system': ['{format_instructions}'],
            'about_property_user': ['{amber_content}', '{uhomes_content}', 
                                    '{amber_highlights}', '{uhomes_highlights}'],
            'amenities_system': ['{format_instructions}'],
            'amenities_user': ['{amber_amenities}', '{uhomes_amenities}']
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
        uhomes_cancellation_data: Dict[str, Any]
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
            
            # Create prompt template
            prompt = ChatPromptTemplate.from_messages([
                ("system", system_prompt),
                ("user", user_prompt)
            ]).partial(format_instructions=parser.get_format_instructions())
            
            # Create chain
            chain = prompt | self.llm | parser
            
            # Invoke chain
            result = chain.invoke({
                "amber_payment_data": json.dumps(amber_payment_data, indent=2, ensure_ascii=False),
                "uhomes_payment_data": json.dumps(uhomes_payment_data, indent=2, ensure_ascii=False),
                "amber_cancellation_data": json.dumps(amber_cancellation_data, indent=2, ensure_ascii=False),
                "uhomes_cancellation_data": json.dumps(uhomes_cancellation_data, indent=2, ensure_ascii=False)
            })
            
            # Convert Pydantic model to dict
            analysis_dict = result.dict()
            
            logger.info(f"AI Payment & Cancellation analysis complete")
            return analysis_dict
            
        except Exception as e:
            logger.error(f"Error in AI payment/cancellation analysis: {e}")
            import traceback
            traceback.print_exc()
            # Return safe defaults on error
            return {
                'uhomes_only': [],
                'improvement_needed': [],
                'summary': f'Analysis error: {str(e)}'
            }
    
    def analyze_faq_gaps(
        self,
        amber_faqs: List[Dict[str, Any]],
        uhomes_faqs: List[Dict[str, Any]]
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
            
            # Create prompt template
            prompt = ChatPromptTemplate.from_messages([
                ("system", system_prompt),
                ("user", user_prompt)
            ]).partial(format_instructions=parser.get_format_instructions())
            
            # Create chain
            chain = prompt | self.llm | parser
            
            # Invoke chain
            result = chain.invoke({
                "amber_faqs": json.dumps(amber_faqs, indent=2, ensure_ascii=False),
                "uhomes_faqs": json.dumps(uhomes_faqs, indent=2, ensure_ascii=False),
                "amber_faq_count": len(amber_faqs),
                "uhomes_faq_count": len(uhomes_faqs)
            })
            
            # Convert Pydantic model to dict
            analysis_dict = result.dict()
            
            logger.info(f"AI FAQ gap analysis complete: {len(analysis_dict['missing_faqs'])} missing FAQs identified")
            return analysis_dict
            
        except Exception as e:
            logger.error(f"Error in AI FAQ gap analysis: {e}")
            import traceback
            traceback.print_exc()
            # Return safe defaults on error
            return {
                'missing_faqs': [],
                'unique_topics': []
            }
    
    def analyze_about_property(
        self,
        amber_content: str,
        uhomes_content: str,
        amber_all_desc: Dict[str, str],
        uhomes_all_desc: Dict[str, str],
        amber_highlights: List[str],
        uhomes_highlights: List[str]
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
            
            # Create prompt template
            prompt = ChatPromptTemplate.from_messages([
                ("system", system_prompt),
                ("user", user_prompt)
            ]).partial(format_instructions=parser.get_format_instructions())
            
            # Create chain
            chain = prompt | self.llm | parser
            
            # Invoke chain
            result = chain.invoke({
                "amber_content": amber_content or "No content available",
                "uhomes_content": uhomes_content or "No content available",
                "amber_highlights": json.dumps(amber_highlights, indent=2, ensure_ascii=False) if amber_highlights else "No highlights",
                "uhomes_highlights": json.dumps(uhomes_highlights, indent=2, ensure_ascii=False) if uhomes_highlights else "No highlights"
            })
            
            # Convert Pydantic model to dict
            analysis_dict = result.dict()
            
            logger.info(f"AI About Property analysis complete: {len(analysis_dict['improvement_needed'])} improvements identified")
            return analysis_dict
            
        except Exception as e:
            logger.error(f"Error in AI About Property analysis: {e}")
            import traceback
            traceback.print_exc()
            # Return safe defaults on error
            return {
                'uhomes_strengths': [],
                'amber_gaps': [],
                'improvement_needed': [],
                'summary': 'Analysis unavailable due to error'
            }

    def analyze_amenity_gaps(
        self,
        amber_amenities: List[str],
        uhomes_amenities: List[str]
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

            prompt = ChatPromptTemplate.from_messages([
                ("system", system_prompt),
                ("user", user_prompt),
            ]).partial(format_instructions=parser.get_format_instructions())

            chain = prompt | self.llm | parser

            amber_text = "\n".join(sorted({a.strip() for a in amber_amenities if a and str(a).strip()}))
            uhomes_text = "\n".join(sorted({u.strip() for u in uhomes_amenities if u and str(u).strip()}))

            result = chain.invoke(
                {
                    "amber_amenities": amber_text or "None",
                    "uhomes_amenities": uhomes_text or "None",
                }
            )

            analysis_dict = result.dict()
            logger.info(
                f"AI Amenity gap analysis complete: "
                f"{len(analysis_dict.get('matched_pairs', []))} matches, "
                f"{len(analysis_dict.get('uhomes_unique', []))} unique to UHomes"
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
