"""
Automatic Food Classification Engine (Step Phase 4).
Classifies raw food names into standardized food categories.
Extensible interface allowing local dictionary matching and future AI augmentation.
"""

from typing import Tuple, Dict, List

# Standard Food Categories
CATEGORY_VEGETABLES = "vegetables"
CATEGORY_FRUITS = "fruits"
CATEGORY_COOKED_MEALS = "cooked_meals"
CATEGORY_DAIRY = "dairy"
CATEGORY_BAKERY = "bakery"
CATEGORY_PACKAGED = "packaged_foods"
CATEGORY_OTHER = "other"

# Known Food Keyword Mappings
FOOD_KEYWORD_MAP: Dict[str, List[str]] = {
    CATEGORY_VEGETABLES: [
        "tomato", "tomatoes", "potato", "potatoes", "onion", "onions", "carrot", "carrots",
        "spinach", "cabbage", "cauliflower", "broccoli", "cucumber", "capsicum", "pepper",
        "peppers", "lettuce", "garlic", "ginger", "veg", "vegetable", "vegetables", "peas",
        "beans", "brinjal", "eggplant", "zucchini"
    ],
    CATEGORY_FRUITS: [
        "apple", "apples", "banana", "bananas", "orange", "oranges", "mango", "mangoes",
        "grape", "grapes", "strawberry", "pineapple", "watermelon", "fruit", "fruits",
        "papaya", "guava", "lemon", "lime", "peach", "pear", "plum"
    ],
    CATEGORY_COOKED_MEALS: [
        "rice", "cooked rice", "biryani", "pulao", "paneer butter masala", "curry",
        "dal", "sambar", "roti", "naan", "chapati", "pasta", "noodle", "noodles", "pizza",
        "burger", "soup", "stew", "fried rice", "gravy", "meal", "meals", "thali", "dosa",
        "idli", "cooked", "cooked meal", "cooked meals", "chicken curry", "butter chicken"
    ],
    CATEGORY_DAIRY: [
        "milk", "cheese", "butter", "curd", "yogurt", "yoghurt", "cream", "paneer", "ghee",
        "buttermilk", "cottage cheese"
    ],
    CATEGORY_BAKERY: [
        "bread", "bun", "cake", "muffin", "croissant", "pastry", "bagel", "cookie", "cookies",
        "toast", "doughnut", "donut", "pie", "loaf"
    ],
    CATEGORY_PACKAGED: [
        "biscuit", "biscuits", "packaged biscuits", "chips", "cereal", "canned", "noodle pack",
        "snack", "snacks", "chocolate", "wafers", "packed food", "packaged food"
    ]
}


class FoodClassifier:
    """
    Extensible Classifier for Food Names.
    Can be replaced or augmented by an AI model in future phases.
    """

    def __init__(self, custom_mappings: Dict[str, List[str]] = None):
        self.mappings = custom_mappings or FOOD_KEYWORD_MAP

        # Pre-compile flattened keyword list sorted by length descending
        self._compiled_keywords: List[Tuple[str, str]] = []
        for cat, keywords in self.mappings.items():
            for kw in keywords:
                self._compiled_keywords.append((kw.lower(), cat))
        # Sort by keyword length descending so multi-word phrases match before single words
        self._compiled_keywords.sort(key=lambda x: len(x[0]), reverse=True)

    def classify(self, raw_food_name: str) -> Tuple[str, str]:
        """
        Classifies a raw food name string into (normalized_name, category).
        
        Examples:
        - "Tomatoes" -> ("tomatoes", "vegetables")
        - "Paneer Butter Masala" -> ("paneer butter masala", "cooked_meals")
        - "Unknown dish xyz" -> ("unknown dish xyz", "other")
        """
        if not raw_food_name or not raw_food_name.strip():
            return "", CATEGORY_OTHER

        normalized = raw_food_name.strip().lower()

        # Match longest matching phrase/keyword first
        for kw, cat in self._compiled_keywords:
            if kw == normalized or kw in normalized or normalized in kw:
                return normalized, cat

        # Fallback for unknown foods
        return normalized, CATEGORY_OTHER


# Global Singleton Classifier Instance
food_classifier = FoodClassifier()


def classify_food_item(food_name: str) -> Tuple[str, str]:
    """Convenience helper function to classify a food name."""
    return food_classifier.classify(food_name)
