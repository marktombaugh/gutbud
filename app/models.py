from pydantic import BaseModel, Field
from typing import List, Optional

class ParsedFoodItem(BaseModel):
    food_name: str = Field(..., description="Name of the food item identified")
    category: str = Field(..., description="One of: 'plant', 'probiotic', 'upf', 'other'")
    sub_category: Optional[str] = Field(None, description="Detailed category, e.g. vegetable, fruit, nut, seed, grain, legume, herb, spice, fermented, beverage, dark_chocolate, processed")
    is_polyphenol_rich: bool = Field(False, description="True if rich in polyphenols (deep colors, dark chocolate >70%, EVOO, berries, brassica)")
    polyphenol_score: int = Field(0, description="Polyphenol score rating from 0 (none) to 10 (exceptionally high)")
    is_upf: bool = Field(False, description="True if identified as an ultra-processed food with emulsifiers, artificial sweeteners, or hyper-palatable industrial additives")
    upf_reasons: Optional[str] = Field("", description="Detailed explanation if marked as UPF")
    is_protein: bool = Field(False, description="True if food is a significant protein source (fermented dairy like yogurt/kefir, legumes, eggs, fish, meat, tofu, tempeh, nuts)")
    protein_type: Optional[str] = Field(None, description="Type of protein: e.g., 'fermented_dairy', 'plant_legume', 'plant_soy', 'nut_seed', 'fish_seafood', 'poultry', 'eggs', 'meat'")


class GeminiFoodParseResult(BaseModel):
    items: List[ParsedFoodItem] = Field(..., description="List of individual foods extracted from the entry")
    summary_notes: Optional[str] = Field(None, description="Brief microbiome insight or nutritional compliment based on Dr. Spector's principles")

class LogCreateRequest(BaseModel):
    raw_text: str = Field(..., min_length=2, description="Natural language food entry text")

class FastingLogRequest(BaseModel):
    date: str = Field(..., description="Date in YYYY-MM-DD format")
    fasting_hours: float = Field(..., ge=0, le=24, description="Fasting duration in hours")
