import os
import json
import logging
from typing import List
from app.models import GeminiFoodParseResult, ParsedFoodItem

logger = logging.getLogger("gutbud.ai")

SYSTEM_PROMPT = """You are Gutbud's Expert Microbiome AI Auditor, trained on Dr. Tim Spector's (Zoe) food quality and gut health research.
Your core principles are:
1. Nutrition is about food quality and biodiversity, not strict calorie counting.
2. Track plant biodiversity: vegetables, fruits, nuts, seeds, whole grains, legumes/beans, herbs, spices, coffee, tea, extra virgin olive oil, and dark chocolate (>70%).
3. Track probiotic / fermented foods: Kimchi, Kefir, Kombucha, Kraut, Live Yogurt, Miso, Tempeh, Natto, traditional aged cheeses.
4. Audit Ultra-Processed Foods (UPF): Flag packaged items with industrial emulsifiers, artificial sweeteners, gums, refined seed oils, or hyper-palatability markers.
5. Reward Polyphenols: Deeply colored or bitter plants (berries, dark leafy greens, cruciferous veggies, dark chocolate, EVOO, black coffee) get polyphenol scores from 6 to 10.
6. Identify Protein Sources: Mark items as protein sources (is_protein=true) and specify protein_type (e.g. 'fermented_dairy', 'plant_legume', 'plant_soy', 'nut_seed', 'fish_seafood', 'poultry', 'eggs', 'meat'). Note that fermented protein foods like Kefir, Yogurt, and Tempeh are both Probiotic and Protein!

Break down the user's raw natural language food log into individual ingredients/items and return structured JSON.
"""

def parse_food_entry(raw_text: str) -> GeminiFoodParseResult:
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    
    if api_key and api_key != "your_gemini_api_key_here":
        try:
            from google import genai
            from google.genai import types
            
            client = genai.Client(api_key=api_key)
            prompt = f"{SYSTEM_PROMPT}\n\nParse this natural language food entry:\n\"{raw_text}\""
            
            # Using gemini-2.5-flash or gemini-1.5-flash
            response = client.models.generate_content(
                model='gemini-2.5-flash',
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=GeminiFoodParseResult,
                ),
            )
            
            if response.text:
                data = json.loads(response.text)
                return GeminiFoodParseResult(**data)
        except Exception as e:
            logger.warning(f"Gemini API invocation error, using heuristic fallback: {e}")
    
    # Heuristic Fallback for local testing when API key is missing or call fails
    return fallback_parse(raw_text)

def fallback_parse(raw_text: str) -> GeminiFoodParseResult:
    """Intelligent fallback parser when Gemini API key is not active."""
    text_lower = raw_text.lower()
    items: List[ParsedFoodItem] = []
    
    # Protein keywords & classification dictionary (is_protein, protein_type)
    protein_dict = {
        'kefir': ('fermented_dairy', True),
        'yogurt': ('fermented_dairy', True),
        'yoghurt': ('fermented_dairy', True),
        'cottage cheese': ('dairy', True),
        'cheese': ('dairy', False), # lighter protein
        'tempeh': ('plant_soy', True),
        'tofu': ('plant_soy', True),
        'edamame': ('plant_soy', True),
        'beans': ('plant_legume', True),
        'black beans': ('plant_legume', True),
        'kidney beans': ('plant_legume', True),
        'lentils': ('plant_legume', True),
        'chickpeas': ('plant_legume', True),
        'peas': ('plant_legume', True),
        'egg': ('eggs', True),
        'eggs': ('eggs', True),
        'salmon': ('fish_seafood', True),
        'tuna': ('fish_seafood', True),
        'sardines': ('fish_seafood', True),
        'cod': ('fish_seafood', True),
        'shrimp': ('fish_seafood', True),
        'chicken': ('poultry', True),
        'turkey': ('poultry', True),
        'beef': ('meat', True),
        'steak': ('meat', True),
        'lamb': ('meat', True),
        'walnuts': ('nut_seed', True),
        'almonds': ('nut_seed', True),
        'chia': ('nut_seed', True),
        'hemp': ('nut_seed', True),
        'peanut butter': ('nut_seed', True),
    }

    # Common microbiome mapping dictionaries
    probiotic_keywords = {
        'kimchi': 'fermented cabbage',
        'kefir': 'fermented milk drink',
        'kombucha': 'fermented tea',
        'kraut': 'sauerkraut',
        'sauerkraut': 'fermented cabbage',
        'yogurt': 'live cultured yogurt',
        'yoghurt': 'live cultured yogurt',
        'miso': 'fermented soybean paste',
        'tempeh': 'fermented soybeans',
        'cheese': 'aged traditional cheese'
    }
    
    plant_keywords = {
        'avocado': ('fruit', True, 7),
        'sourdough': ('grain', False, 3),
        'toast': ('grain', False, 2),
        'chia': ('seed', True, 8),
        'flax': ('seed', True, 8),
        'coffee': ('beverage', True, 8),
        'tea': ('beverage', True, 7),
        'chocolate': ('dark_chocolate', True, 9),
        'spinach': ('vegetable', True, 8),
        'kale': ('vegetable', True, 9),
        'broccoli': ('vegetable', True, 8),
        'carrot': ('vegetable', True, 6),
        'carrots': ('vegetable', True, 6),
        'cucumber': ('vegetable', False, 4),
        'celery': ('vegetable', True, 5),
        'tomato': ('fruit', True, 7),
        'tomatoes': ('fruit', True, 7),
        'pepper': ('vegetable', True, 7),
        'peppers': ('vegetable', True, 7),
        'zucchini': ('vegetable', False, 5),
        'squash': ('vegetable', True, 6),
        'mushroom': ('fungi', True, 8),
        'mushrooms': ('fungi', True, 8),
        'beet': ('vegetable', True, 9),
        'beetroot': ('vegetable', True, 9),
        'sweet potato': ('root', True, 7),
        'potato': ('root', False, 4),
        'potatoes': ('root', False, 4),
        'onion': ('vegetable', True, 7),
        'garlic': ('herb', True, 8),
        'blueberries': ('fruit', True, 10),
        'berries': ('fruit', True, 9),
        'strawberry': ('fruit', True, 8),
        'strawberries': ('fruit', True, 8),
        'raspberry': ('fruit', True, 9),
        'raspberries': ('fruit', True, 9),
        'blackberry': ('fruit', True, 9),
        'blackberries': ('fruit', True, 9),
        'apple': ('fruit', True, 6),
        'banana': ('fruit', False, 4),
        'orange': ('fruit', True, 6),
        'lemon': ('fruit', True, 8),
        'lime': ('fruit', True, 8),
        'walnuts': ('nut', True, 8),
        'almonds': ('nut', True, 7),
        'cashews': ('nut', False, 5),
        'pecans': ('nut', True, 8),
        'pistachios': ('nut', True, 7),
        'pumpkin seeds': ('seed', True, 8),
        'sunflower seeds': ('seed', True, 7),
        'olive oil': ('fat', True, 9),
        'evoo': ('fat', True, 10),
        'beans': ('legume', True, 7),
        'black beans': ('legume', True, 8),
        'kidney beans': ('legume', True, 8),
        'lentils': ('legume', True, 7),
        'chickpeas': ('legume', True, 6),
        'peas': ('legume', True, 6),
        'oats': ('grain', True, 6),
        'oatmeal': ('grain', True, 6),
        'quinoa': ('grain', True, 7),
        'rice': ('grain', False, 3),
        'brown rice': ('grain', True, 6),
        'turmeric': ('spice', True, 9),
        'cinnamon': ('spice', True, 8),
        'ginger': ('herb', True, 9),
        'parsley': ('herb', True, 8),
        'cilantro': ('herb', True, 8),
        'basil': ('herb', True, 8),
        'rosemary': ('herb', True, 9)
    }
    
    upf_keywords = {
        'soda': 'Contains artificial sweeteners, high-fructose corn syrup and phosphoric acid.',
        'diet coke': 'Contains artificial sweeteners (aspartame) and industrial additives.',
        'doritos': 'Hyper-palatable ultra-processed snack with artificial flavor enhancers.',
        'chips': 'Ultra-processed fried snack high in refined industrial oils.',
        'candy': 'High-sugar ultra-processed confection with artificial dyes.',
        'margarine': 'Industrial refined seed oil spread with emulsifiers.',
        'sausage': 'Ultra-processed cured meat with nitrates and industrial preservatives.',
        'hot dog': 'Ultra-processed meat product with synthetic preservatives and emulsifiers.'
    }
    
    # Split text into potential food tokens
    delimiters = [',', ' and ', ' with ', ' side of ', ' a ', ' an ', '\n']
    tokens = [raw_text]
    for d in delimiters:
        new_tokens = []
        for t in tokens:
            new_tokens.extend(t.split(d))
        tokens = new_tokens
        
    for token in tokens:
        clean = token.strip().lower()
        if not clean or len(clean) < 2 or clean in ['had', 'ate', 'drank', 'some', 'fresh', 'raw', 'cooked', 'baked', 'steamed']:
            continue
            
        found_category = False
        
        # Determine protein metadata for clean token
        is_prot = False
        prot_type = None
        for p_key, (p_type, p_flag) in protein_dict.items():
            if p_key in clean:
                is_prot = p_flag
                prot_type = p_type
                break

        # Check Probiotic
        for prob, sub in probiotic_keywords.items():
            if prob in clean:
                items.append(ParsedFoodItem(
                    food_name=clean.title(),
                    category='probiotic',
                    sub_category=sub,
                    is_polyphenol_rich=True,
                    polyphenol_score=8,
                    is_upf=False,
                    upf_reasons="",
                    is_protein=is_prot,
                    protein_type=prot_type
                ))
                found_category = True
                break
        if found_category:
            continue
            
        # Check UPF
        for upf, reason in upf_keywords.items():
            if upf in clean:
                items.append(ParsedFoodItem(
                    food_name=clean.title(),
                    category='upf',
                    sub_category='processed',
                    is_polyphenol_rich=False,
                    polyphenol_score=0,
                    is_upf=True,
                    upf_reasons=reason,
                    is_protein=is_prot,
                    protein_type=prot_type
                ))
                found_category = True
                break
        if found_category:
            continue
            
        # Check Plant
        for plant, (sub, poly, score) in plant_keywords.items():
            if plant in clean:
                items.append(ParsedFoodItem(
                    food_name=clean.title(),
                    category='plant',
                    sub_category=sub,
                    is_polyphenol_rich=poly,
                    polyphenol_score=score,
                    is_upf=False,
                    upf_reasons="",
                    is_protein=is_prot,
                    protein_type=prot_type
                ))
                found_category = True
                break
        if found_category:
            continue
            
        # Default fallback for unlisted single whole foods -> classify as plant vegetable/wholefood
        items.append(ParsedFoodItem(
            food_name=clean.title(),
            category='plant',
            sub_category='vegetable/wholefood',
            is_polyphenol_rich=False,
            polyphenol_score=4,
            is_upf=False,
            upf_reasons="",
            is_protein=is_prot,
            protein_type=prot_type
        ))
        
    if not items:
        items.append(ParsedFoodItem(
            food_name=raw_text.title(),
            category='plant',
            sub_category='wholefood',
            is_polyphenol_rich=False,
            polyphenol_score=4,
            is_upf=False,
            upf_reasons="",
            is_protein=False,
            protein_type=None
        ))
        
    return GeminiFoodParseResult(
        items=items,
        summary_notes="Logged successfully! Add your Gemini API key to .env for AI-powered microbiome auditing."
    )

