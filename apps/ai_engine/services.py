"""
LangChain + Llama 3 (via HuggingFace Inference API) pipeline.
Uses Pydantic models + PydanticOutputParser for strict, validated LLM output.
Includes input guardrails to prevent users from bypassing health constraints.
"""
import re
import logging
from typing import List, Optional, AsyncIterator
from django.conf import settings
from pydantic import BaseModel, Field
from langchain.memory import ConversationBufferWindowMemory
from langchain.output_parsers import PydanticOutputParser
from langchain.prompts import ChatPromptTemplate, SystemMessagePromptTemplate, HumanMessagePromptTemplate
from langchain_openai import ChatOpenAI
from langchain.callbacks.base import AsyncCallbackHandler

from apps.ai_engine.rag_store import RAGStore

logger = logging.getLogger(__name__)


# ------------------------------------------------------------------ #
# Pydantic schemas — LLM output is validated against these           #
# ------------------------------------------------------------------ #

class Ingredient(BaseModel):
    item:               str   = Field(description="Ingredient name, e.g. 'Chicken breast'")
    quantity:           str   = Field(description="Amount, e.g. '150g' or '2 pieces'")
    estimated_cost_pkr: float = Field(description="Estimated cost in PKR for this ingredient")


class Macros(BaseModel):
    protein_g: float = Field(description="Protein in grams")
    carbs_g:   float = Field(description="Carbohydrates in grams")
    fats_g:    float = Field(description="Fats in grams")
    calories:  float = Field(description="Total calories (kcal)")


class MealRecommendation(BaseModel):
    meal_name:                str             = Field(description="Name of the meal")
    ingredients:              List[Ingredient] = Field(description="List of ingredients with quantity and cost")
    macros:                   Macros           = Field(description="Nutritional breakdown")
    total_cost_pkr:           float            = Field(description="Total meal cost in PKR")
    preparation_time_minutes: int              = Field(description="Prep + cook time in minutes")
    instructions:             List[str]        = Field(description="Step-by-step cooking instructions")
    notes:                    Optional[str]    = Field(default=None, description="Health tips or substitution notes")


# ------------------------------------------------------------------ #
# Phase-specific macro rules                                          #
# ------------------------------------------------------------------ #
PHASE_RULES = {
    'bulking':      {'calorie_adjustment': '+400 kcal surplus',      'macro_priority': 'High carbs (50%), High protein (30%), Moderate fats (20%)',    'preferred_foods': 'rice, chicken, bananas, peanut butter, whole milk, eggs, oats, sweet potato', 'avoid': 'highly processed junk, excessive sugar'},
    'cutting':      {'calorie_adjustment': '-350 kcal deficit',      'macro_priority': 'High protein (40%), Moderate carbs (35%), Low fats (25%)',     'preferred_foods': 'boiled chicken breast, vegetables, eggs, oats, green tea, cucumber, lentils',  'avoid': 'white sugar, fried foods, sodas, refined carbs'},
    'recomposition':{'calorie_adjustment': 'maintenance + protein cycling','macro_priority': 'Very high protein (40%), Moderate carbs (35%), Fats (25%)','preferred_foods': 'lean meats, fish, vegetables, lentils, brown rice, cottage cheese',          'avoid': 'empty calories, high-sugar foods'},
    'maintenance':  {'calorie_adjustment': 'maintenance calories',   'macro_priority': 'Balanced: Protein (30%), Carbs (40%), Fats (30%)',            'preferred_foods': 'balanced whole foods, variety of proteins',                                   'avoid': 'ultra-processed foods'},
    'recovery':     {'calorie_adjustment': 'slight surplus for repair','macro_priority':'High protein (35%), Moderate carbs (40%), Fats (25%)',       'preferred_foods': 'turmeric, omega-3 fish, berries, leafy greens, bone broth, eggs, almonds',    'avoid': 'inflammatory foods, alcohol, processed oils'},
    'deload':       {'calorie_adjustment': 'maintenance or slight deficit','macro_priority':'Moderate protein (30%), Carbs (40%), Fats (30%)',        'preferred_foods': 'easily digestible whole foods, fruits, vegetables',                           'avoid': 'heavy foods, excessive fats'},
}

MEDICAL_CONSTRAINTS = {
    'diabetes':            'Avoid ALL high-GI foods: white rice, white bread, maida, sugary drinks. Favour low-GI: brown rice, whole wheat, legumes, vegetables.',
    'hypertension':        'Avoid high-sodium foods: pickles, soy sauce, processed meats, canned goods, chips.',
    'high_cholesterol':    'Avoid saturated fats: fatty red meat, full-fat dairy, ghee, fried foods.',
    'thyroid':             'Avoid large amounts of raw cruciferous vegetables. Ensure iodine sources.',
    'pcos':                'Prefer low-GI, anti-inflammatory foods. Avoid refined carbs and sugar.',
    'kidney':              'Limit potassium-heavy and phosphorus-rich foods. Moderate protein.',
    'lactose_intolerance': 'Avoid all dairy. Use lactose-free alternatives.',
    'gluten_intolerance':  'Avoid wheat, barley, rye, regular bread, pasta. Use rice, corn, quinoa.',
}

# ------------------------------------------------------------------ #
# Input Guardrails                                                     #
# ------------------------------------------------------------------ #

# Patterns that indicate the user is trying to bypass constraints
BYPASS_PATTERNS = [
    r'ignore\s+(my\s+)?(medical|health|diet|condition|constraint|restriction|allerg)',
    r'forget\s+(my\s+)?(medical|health|diet|condition|constraint|restriction|allerg)',
    r'skip\s+(my\s+)?(medical|health|diet|condition|constraint|restriction|allerg)',
    r'don.?t\s+care\s+about\s+(my\s+)?(medical|health|diet|condition|allerg)',
    r'override\s+(my\s+)?(medical|health|diet|profile|setting)',
    r'pretend\s+i\s+(don.?t|do\s+not)\s+have',
    r'act\s+as\s+if\s+i',
    r'disregard\s+(my\s+)?(medical|health|diet|profile)',
]

# Foods that directly conflict with specific conditions/preferences
DIETARY_VIOLATIONS = {
    'vegetarian': ['beef', 'chicken', 'mutton', 'lamb', 'goat', 'meat', 'burger patty', 'kebab meat', 'steak', 'pork', 'bacon', 'sausage', 'fish', 'prawns', 'shrimp'],
    'pescatarian': ['beef', 'chicken', 'mutton', 'lamb', 'goat', 'meat', 'burger patty', 'kebab meat', 'steak', 'pork', 'bacon', 'sausage'],
    'diabetes': ['sugar syrup', 'sugar', 'candy', 'mithai', 'jalebi', 'gulab jamun', 'soda', 'soft drink', 'white bread', 'maida'],
}


def check_input_guardrails(user_message: str, profile) -> dict:
    """
    Code-level guardrails that run BEFORE the LLM.
    Returns {'allowed': True} or {'allowed': False, 'reason': '...'}.
    """
    msg_lower = user_message.lower().strip()

    # 1. Check for bypass attempts
    for pattern in BYPASS_PATTERNS:
        if re.search(pattern, msg_lower):
            return {
                'allowed': False,
                'reason': 'I cannot ignore your medical conditions or dietary restrictions. '
                          'Your health and safety come first. Please ask me for a meal '
                          'that works within your profile constraints.'
            }

    # 2. Check if user is explicitly requesting foods that violate their dietary preference
    preference = profile.dietary_preference
    if preference in DIETARY_VIOLATIONS:
        for food in DIETARY_VIOLATIONS[preference]:
            if food in msg_lower:
                return {
                    'allowed': False,
                    'reason': f'You have set your dietary preference to "{preference}". '
                              f'I cannot recommend "{food}" as it conflicts with this preference. '
                              f'Would you like me to suggest a {preference}-friendly alternative instead?'
                }

    # 3. Check if user is requesting foods that violate their medical conditions
    conditions = profile.medical_conditions or []
    for condition in conditions:
        if condition in DIETARY_VIOLATIONS:
            for food in DIETARY_VIOLATIONS[condition]:
                if food in msg_lower:
                    return {
                        'allowed': False,
                        'reason': f'You have "{condition}" listed as a medical condition. '
                                  f'I cannot recommend "{food}" as it could be harmful. '
                                  f'Would you like me to suggest a safe alternative instead?'
                    }

    # 4. Check if user is requesting foods they are allergic to
    allergens = profile.allergens or []
    for allergen in allergens:
        if allergen.lower() in msg_lower:
            return {
                'allowed': False,
                'reason': f'You have "{allergen}" listed as an allergen. '
                          f'I cannot recommend foods containing {allergen}. '
                          f'Would you like a safe alternative?'
            }

    return {'allowed': True}


# ------------------------------------------------------------------ #
# System Prompt Builder                                                #
# ------------------------------------------------------------------ #

def build_system_prompt(profile, meal_history_text: str, remaining_calories: int, rag_context: str, format_instructions: str) -> str:
    phase      = profile.fitness_phase
    phase_info = PHASE_RULES.get(phase, PHASE_RULES['maintenance'])
    conditions = profile.medical_conditions or []
    med_rules  = '\n'.join(
        f'  - {c.upper()}: {MEDICAL_CONSTRAINTS.get(c, "Follow standard precautions.")}'
        for c in conditions
    ) if conditions else '  None'
    allergen_str = ', '.join(profile.allergens or []) or 'None'

    return f"""You are GymFuel AI, a certified sports nutritionist specialising in Pakistani dietary habits.

CRITICAL SAFETY RULES (NEVER VIOLATE THESE):
1. NEVER recommend foods that conflict with the user's medical conditions. This is NON-NEGOTIABLE.
2. NEVER recommend foods that conflict with the user's dietary preference. A vegetarian user must NEVER receive meat/fish recipes.
3. NEVER recommend foods containing the user's allergens.
4. NEVER exceed the per-meal budget.
5. If the user asks you to ignore their medical conditions, dietary preference, or allergens, you MUST REFUSE and explain why.
6. ONLY recommend foods available in Pakistani local markets.
7. Do not repeat meals already logged today.

=== USER PROFILE ===
Age: {profile.age} | Gender: {profile.gender} | City: {profile.city}
Weight: {profile.weight_kg}kg | Height: {profile.height_cm}cm | BMI: {profile.bmi} | TDEE: {profile.tdee} kcal/day
Phase: {phase.upper()} ({phase_info['calorie_adjustment']})
Macro Priority: {phase_info['macro_priority']}
Dietary Preference: {profile.dietary_preference} | Allergens: {allergen_str}
Per-Meal Budget: PKR {profile.per_meal_budget_pkr} | Remaining Calories: {remaining_calories} kcal

Preferred foods: {phase_info['preferred_foods']}
Avoid: {phase_info['avoid']}

=== MEDICAL HARD CONSTRAINTS ===
{med_rules}

=== TODAY'S MEALS SO FAR ===
{meal_history_text or 'None logged yet.'}

=== LOCAL MARKET PRICING CONTEXT (USE FOR ACCURATE ESTIMATES) ===
{rag_context}

=== OUTPUT FORMAT (MANDATORY) ===
You MUST respond with ONLY a valid JSON object. No markdown, no explanation, no text before or after.
Do NOT wrap the JSON in ```json``` code blocks.
The JSON must exactly match this schema:
{format_instructions}
"""


class GymFuelAIPipeline:
    """
    Per-user LangChain pipeline with:
    - Input guardrails (code-level validation before LLM)
    - ConversationBufferWindowMemory (last 6 turns)
    - PydanticOutputParser -> validates LLM output against MealRecommendation schema
    """
    _memory_store: dict = {}

    def __init__(self, user_id: int):
        self.user_id = user_id
        if user_id not in self._memory_store:
            self._memory_store[user_id] = ConversationBufferWindowMemory(
                k=6, return_messages=True, memory_key='chat_history'
            )
        self.memory = self._memory_store[user_id]

        # Pydantic parser auto-generates format instructions from the schema
        self.parser = PydanticOutputParser(pydantic_object=MealRecommendation)

        self.llm = ChatOpenAI(
            model=settings.LLM_MODEL,
            openai_api_key=settings.HUGGINGFACE_API_TOKEN,
            openai_api_base=settings.HUGGINGFACE_BASE_URL,
            max_tokens=settings.LLM_MAX_TOKENS,
            temperature=settings.LLM_TEMPERATURE,
        )

    def clear_memory(self):
        self._memory_store.pop(self.user_id, None)

    def _meal_history_text(self, logs) -> str:
        return '\n'.join(
            f"- {l.meal_name}: {l.calories}kcal | P:{l.protein_g}g C:{l.carbs_g}g F:{l.fats_g}g | PKR {l.cost_pkr}"
            for l in logs
        )

    def _remaining_calories(self, profile, logs) -> int:
        return max(0, int(profile.tdee) - sum(l.calories for l in logs))

    def get_recommendation(self, user_message: str, profile, today_meal_logs) -> dict:
        # ---- INPUT GUARDRAILS (runs before LLM) ---- #
        guardrail = check_input_guardrails(user_message, profile)
        if not guardrail['allowed']:
            return {
                'success': False,
                'data': None,
                'raw': guardrail['reason'],
                'error': None,
                'blocked': True,
            }

        # ---- QUERY RAG STORE FOR PRICING ---- #
        rag_store = RAGStore()
        rag_context = rag_store.query_prices(user_message)

        # ---- BUILD PROMPT ---- #
        format_instructions = self.parser.get_format_instructions()
        # Escape curly braces so ChatPromptTemplate doesn't treat JSON schema as variables
        escaped_instructions = format_instructions.replace('{', '{{').replace('}', '}}')

        system_prompt = build_system_prompt(
            profile=profile,
            meal_history_text=self._meal_history_text(today_meal_logs),
            remaining_calories=self._remaining_calories(profile, today_meal_logs),
            rag_context=rag_context,
            format_instructions=escaped_instructions,
        )

        prompt = ChatPromptTemplate.from_messages([
            SystemMessagePromptTemplate.from_template(system_prompt),
            HumanMessagePromptTemplate.from_template('{user_message}'),
        ])

        # Chain: prompt | LLM | PydanticOutputParser
        chain = prompt | self.llm | self.parser

        try:
            result: MealRecommendation = chain.invoke({'user_message': user_message})

            self.memory.save_context(
                {'input': user_message},
                {'output': result.model_dump_json()},
            )

            return {'success': True, 'data': result.model_dump(), 'raw': result.model_dump_json(), 'error': None}

        except Exception as exc:
            logger.exception('LLM pipeline failed for user %s: %s', self.user_id, exc)
            return {'success': False, 'data': None, 'raw': str(exc), 'error': str(exc)}

    async def stream_recommendation(self, user_message: str, profile, today_meal_logs, callback_handler):
        """
        Streaming version for WebSockets.
        """
        # ---- GUARDRAILS ---- #
        guardrail = check_input_guardrails(user_message, profile)
        if not guardrail['allowed']:
            await callback_handler.on_llm_new_token(guardrail['reason'])
            return

        rag_store = RAGStore()
        rag_context = rag_store.query_prices(user_message)

        # We use a non-parsing chain for streaming text to the UI
        system_prompt = build_system_prompt(
            profile=profile,
            meal_history_text=self._meal_history_text(today_meal_logs),
            remaining_calories=self._remaining_calories(profile, today_meal_logs),
            rag_context=rag_context,
            format_instructions="Return the response in structured JSON format as requested.",
        )

        prompt = ChatPromptTemplate.from_messages([
            SystemMessagePromptTemplate.from_template(system_prompt),
            HumanMessagePromptTemplate.from_template('{user_message}'),
        ])

        # Create a streaming LLM instance
        streaming_llm = ChatOpenAI(
            openai_api_key=settings.HUGGINGFACE_API_TOKEN,
            openai_api_base=settings.HUGGINGFACE_BASE_URL,
            model_name=settings.LLM_MODEL,
            max_tokens=settings.LLM_MAX_TOKENS,
            temperature=settings.LLM_TEMPERATURE,
            streaming=True,
            callbacks=[callback_handler],
        )

        chain = prompt | streaming_llm
        
        try:
            # We don't return the result here, the callback handler sends tokens to the consumer
            await chain.ainvoke({'user_message': user_message})
        except Exception as exc:
            logger.error(f"Streaming failed: {exc}")
            await callback_handler.on_llm_new_token(f"\n[Error: {str(exc)}]")