#Scans keywords to look for allergens

import re
from typing import Dict, List, Any


class AllergenDetector:
    """Analyzes extracted ingredient text for allergens and dietary flags."""

    #Scans for allergens

    ALLERGEN_KEYWORDS: Dict[str, List[str]] = {
        "milk": [
            "milk", "cream", "butter", "cheese", "whey", "casein", "caseinate",
            "lactose", "lactalbumin", "ghee", "yogurt", "curds", "custard",
            "half-and-half", "pudding", "sour cream", "dairy",
        ],
        "eggs": [
            "egg", "eggs", "albumin", "globulin", "lysozyme", "mayonnaise",
            "meringue", "ovalbumin", "ovomucin", "ovomucoid", "ovovitellin",
            "surimi", "eggnog",
        ],
        "peanuts": [
            "peanut", "peanuts", "arachis oil", "groundnut", "groundnuts",
            "beer nuts", "mixed nuts", "monkey nuts", "nut meat",
        ],
        "tree_nuts": [
            "almond", "almonds", "cashew", "cashews", "walnut", "walnuts",
            "pecan", "pecans", "pistachio", "pistachios", "macadamia",
            "brazil nut", "hazelnut", "hazelnuts", "filbert", "chestnut",
            "chestnuts", "pine nut", "pine nuts", "praline", "marzipan",
            "nougat", "gianduja", "tree nut", "tree nuts",
        ],
        "wheat": [
            "wheat", "flour", "bread", "breadcrumbs", "bulgur", "couscous",
            "durum", "einkorn", "emmer", "farina", "kamut", "semolina",
            "spelt", "triticale", "gluten",
        ],
        "soy": [
            "soy", "soya", "soybean", "soybeans", "edamame", "miso", "tempeh",
            "tofu", "soy lecithin", "soy sauce", "soy protein",
            "textured vegetable protein",
        ],
        "fish": [
            "fish", "cod", "salmon", "tuna", "bass", "catfish", "flounder",
            "haddock", "halibut", "herring", "mackerel", "perch", "pike",
            "pollock", "snapper", "sole", "swordfish", "tilapia", "trout",
            "anchovy", "anchovies", "sardine", "sardines", "fish sauce",
            "fish oil", "omega-3",
        ],
        "shellfish": [
            "shellfish", "shrimp", "crab", "lobster", "crawfish", "crayfish",
            "prawn", "prawns", "scallop", "scallops", "clam", "clams",
            "mussel", "mussels", "oyster", "oysters", "squid", "calamari",
            "snail", "escargot", "abalone", "shellfish extract",
        ],
        "sesame": [
            "sesame", "sesame seeds", "sesame oil", "tahini", "halvah",
            "hummus", "benne seeds",
        ],
        "sulfites": [
            "sulfite", "sulfites", "sulphite", "sulphites", "sulfur dioxide",
            "sodium sulfite", "sodium bisulfite", "sodium metabisulfite",
            "potassium bisulfite", "potassium metabisulfite",
        ],
        "mustard": [
            "mustard", "mustard seed", "mustard flour", "mustard oil",
        ],
        "celery": [
            "celery", "celeriac", "celery salt", "celery seed",
        ],
        "lupin": [
            "lupin", "lupine", "lupini",
        ],
    }

    # Scans for vegan/kosher and other stuff

    NON_VEGAN_KEYWORDS: List[str] = [
        "milk", "cream", "butter", "cheese", "whey", "casein", "lactose",
        "egg", "eggs", "albumin", "honey", "beeswax", "gelatin", "gelatine",
        "lard", "tallow", "suet", "anchovy", "anchovies", "carmine",
        "cochineal", "isinglass", "shellac", "lanolin", "ghee", "yogurt",
        "dairy", "meat", "beef", "pork", "chicken", "turkey", "duck",
        "lamb", "veal", "venison", "fish", "salmon", "tuna", "cod",
        "shrimp", "crab", "lobster", "oyster", "mussel", "squid",
        "pepsin", "rennet", "vitamin d3", "omega-3",
    ]

    NON_VEGETARIAN_KEYWORDS: List[str] = [
        "meat", "beef", "pork", "chicken", "turkey", "duck", "lamb",
        "veal", "venison", "bacon", "ham", "sausage", "salami",
        "pepperoni", "prosciutto", "gelatin", "gelatine", "lard",
        "tallow", "suet", "anchovy", "anchovies", "fish", "salmon",
        "tuna", "cod", "shrimp", "crab", "lobster", "oyster",
        "mussel", "squid", "rennet", "isinglass", "cochineal",
        "carmine", "pepsin",
    ]

    GLUTEN_KEYWORDS: List[str] = [
        "wheat", "barley", "rye", "oats", "oat", "spelt", "kamut",
        "triticale", "semolina", "durum", "farina", "bulgur",
        "couscous", "seitan", "malt", "brewer's yeast", "gluten",
        "flour",
    ]

    KETO_UNFRIENDLY_KEYWORDS: List[str] = [
        "sugar", "corn syrup", "high fructose", "dextrose", "maltose",
        "sucrose", "honey", "molasses", "agave", "maple syrup",
        "brown rice syrup", "cane sugar", "rice", "potato", "corn starch",
        "bread", "flour", "wheat",
    ]

    HALAL_CONCERNS: List[str] = [
        "pork", "bacon", "ham", "lard", "gelatin", "gelatine",
        "pepsin", "alcohol", "wine", "beer", "rum", "liquor",
        "vanilla extract", "prosciutto", "salami", "pepperoni",
    ]

    KOSHER_CONCERNS: List[str] = [
        "pork", "bacon", "ham", "lard", "shellfish", "shrimp", "crab",
        "lobster", "oyster", "mussel", "clam", "squid", "gelatin",
        "gelatine", "rennet",
    ]

    def get_available_filters(self) -> List[Dict[str, str]]:
        """Return list of available filter categories with descriptions."""
        return [
            {"id": "allergens", "name": "Common Allergens", "description": "FDA Big 9 + additional allergens"},
            {"id": "vegan", "name": "Vegan", "description": "Detects animal-derived ingredients"},
            {"id": "vegetarian", "name": "Vegetarian", "description": "Detects meat and animal byproducts"},
            {"id": "gluten_free", "name": "Gluten-Free", "description": "Detects gluten-containing grains"},
            {"id": "keto", "name": "Keto-Friendly", "description": "Flags high-carb/sugar ingredients"},
            {"id": "halal", "name": "Halal", "description": "Flags non-halal ingredients"},
            {"id": "kosher", "name": "Kosher", "description": "Flags non-kosher ingredients"},
        ]

    def analyze(self, text: str, filters: List[str]) -> Dict[str, Any]:

        text_lower = text.lower()
        results = {}

        for filter_id in filters:
            if filter_id == "allergens":
                results["allergens"] = self._detect_allergens(text_lower)
            elif filter_id == "vegan":
                results["vegan"] = self._check_dietary(
                    text_lower, self.NON_VEGAN_KEYWORDS, "vegan"
                )
            elif filter_id == "vegetarian":
                results["vegetarian"] = self._check_dietary(
                    text_lower, self.NON_VEGETARIAN_KEYWORDS, "vegetarian"
                )
            elif filter_id == "gluten_free":
                results["gluten_free"] = self._check_dietary(
                    text_lower, self.GLUTEN_KEYWORDS, "gluten-free"
                )
            elif filter_id == "keto":
                results["keto"] = self._check_dietary(
                    text_lower, self.KETO_UNFRIENDLY_KEYWORDS, "keto-friendly"
                )
            elif filter_id == "halal":
                results["halal"] = self._check_dietary(
                    text_lower, self.HALAL_CONCERNS, "halal"
                )
            elif filter_id == "kosher":
                results["kosher"] = self._check_dietary(
                    text_lower, self.KOSHER_CONCERNS, "kosher"
                )

        return results

    def _detect_allergens(self, text: str) -> Dict[str, Any]:
        """Detect all allergen categories present in text."""
        found = {}
        for allergen, keywords in self.ALLERGEN_KEYWORDS.items():
            matches = []
            for keyword in keywords:
                # Word boundary matching to reduce false positives
                pattern = r"\b" + re.escape(keyword) + r"\b"
                if re.search(pattern, text):
                    matches.append(keyword)
            if matches:
                found[allergen] = {
                    "detected": True,
                    "matched_keywords": matches,
                }

        return {
            "allergens_found": list(found.keys()),
            "count": len(found),
            "details": found,
            "safe": len(found) == 0,
        }

    def _check_dietary(
        self, text: str, keywords: List[str], diet_name: str
    ) -> Dict[str, Any]:
        """Check text against a dietary keyword list."""
        flagged = []
        for keyword in keywords:
            pattern = r"\b" + re.escape(keyword) + r"\b"
            if re.search(pattern, text):
                flagged.append(keyword)

        is_compatible = len(flagged) == 0
        return {
            "compatible": is_compatible,
            "status": f"Appears {diet_name}" if is_compatible else f"Not {diet_name}",
            "flagged_ingredients": flagged,
            "flag_count": len(flagged),
        }
