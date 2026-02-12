"""
Utility functions for recipe categorization and helper operations
"""
import re
from .models import RecipeCategory, CuisineType


# Ingredient lists for categorization
NON_VEG_INGREDIENTS = [
    'chicken', 'beef', 'pork', 'lamb', 'mutton', 'turkey', 'duck', 'goat',
    'fish', 'salmon', 'tuna', 'cod', 'shrimp', 'prawn', 'crab', 'lobster',
    'meat', 'bacon', 'sausage', 'ham', 'pepperoni', 'chorizo', 'salami',
    'anchovy', 'anchovies', 'clam', 'oyster', 'scallop', 'squid', 'octopus',
    'egg', 'eggs'
]

VEGAN_EXCLUSIONS = [
    'milk', 'cheese', 'butter', 'cream', 'yogurt', 'ghee', 'paneer',
    'egg', 'eggs', 'honey', 'gelatin'
] + NON_VEG_INGREDIENTS

CUISINE_KEYWORDS = {
    'indian': ['curry', 'masala', 'tandoori', 'biryani', 'naan', 'dal', 'paneer', 'tikka', 'samosa', 'chutney', 'raita', 'korma', 'vindaloo', 'rogan josh'],
    'chinese': ['stir fry', 'wok', 'szechuan', 'kung pao', 'sweet and sour', 'chow mein', 'fried rice', 'dumpling', 'spring roll', 'wonton', 'lo mein'],
    'italian': ['pasta', 'pizza', 'risotto', 'lasagna', 'carbonara', 'pesto', 'marinara', 'bruschetta', 'tiramisu', 'parmesan', 'mozzarella', 'bolognese'],
    'mexican': ['taco', 'burrito', 'enchilada', 'quesadilla', 'salsa', 'guacamole', 'tortilla', 'fajita', 'nacho', 'chimichanga', 'tamale'],
    'thai': ['pad thai', 'tom yum', 'green curry', 'red curry', 'thai basil', 'lemongrass', 'galangal', 'coconut milk'],
    'japanese': ['sushi', 'sashimi', 'tempura', 'ramen', 'teriyaki', 'miso', 'udon', 'sake', 'wasabi', 'edamame'],
    'mediterranean': ['hummus', 'falafel', 'tzatziki', 'olive oil', 'feta', 'pita', 'kebab', 'shawarma', 'couscous'],
    'french': ['croissant', 'baguette', 'quiche', 'crepe', 'souffle', 'ratatouille', 'bouillabaisse', 'cassoulet'],
    'korean': ['kimchi', 'bulgogi', 'bibimbap', 'gochujang', 'korean bbq', 'japchae'],
    'american': ['burger', 'hot dog', 'barbecue', 'bbq', 'mac and cheese', 'fried chicken', 'pancake'],
}


def categorize_recipe(ingredients_list):
    """
    Automatically categorize a recipe based on its ingredients.
    
    Args:
        ingredients_list: List of ingredient strings
        
    Returns:
        str: Category code ('veg', 'non_veg', or 'vegan')
    """
    if not ingredients_list:
        return 'veg'
    
    # Convert all ingredients to lowercase for comparison
    ingredients_lower = [str(ing).lower() for ing in ingredients_list]
    ingredients_text = ' '.join(ingredients_lower)
    
    # Check for non-vegetarian ingredients
    for non_veg_item in NON_VEG_INGREDIENTS:
        if non_veg_item in ingredients_text:
            return 'non_veg'
    
    # Check for vegan exclusions (dairy, eggs)
    for vegan_exclusion in VEGAN_EXCLUSIONS:
        if vegan_exclusion in ingredients_text:
            return 'veg'  # Has dairy/eggs but no meat
    
    # If no animal products found, it's vegan
    return 'vegan'


def detect_cuisine(recipe_title, ingredients_list=None):
    """
    Detect the cuisine type based on recipe title and ingredients.
    
    Args:
        recipe_title: String recipe title
        ingredients_list: Optional list of ingredients
        
    Returns:
        str: Cuisine code or 'other'
    """
    if not recipe_title:
        return 'other'
    
    # Combine title and ingredients for detection
    text_to_analyze = recipe_title.lower()
    if ingredients_list:
        text_to_analyze += ' ' + ' '.join([str(ing).lower() for ing in ingredients_list])
    
    # Score each cuisine based on keyword matches
    cuisine_scores = {}
    for cuisine, keywords in CUISINE_KEYWORDS.items():
        score = sum(1 for keyword in keywords if keyword in text_to_analyze)
        if score > 0:
            cuisine_scores[cuisine] = score
    
    # Return cuisine with highest score
    if cuisine_scores:
        return max(cuisine_scores, key=cuisine_scores.get)
    
    return 'other'


def calculate_difficulty(prep_time, cook_time, instructions_count):
    """
    Calculate recipe difficulty based on time and steps.
    
    Args:
        prep_time: Preparation time in minutes
        cook_time: Cooking time in minutes
        instructions_count: Number of instruction steps
        
    Returns:
        str: 'easy', 'medium', or 'hard'
    """
    total_time = (prep_time or 0) + (cook_time or 0)
    steps = instructions_count or 0
    
    # Simple recipes: < 30 min and < 5 steps
    if total_time < 30 and steps < 5:
        return 'easy'
    
    # Hard recipes: > 90 min or > 12 steps
    if total_time > 90 or steps > 12:
        return 'hard'
    
    # Everything else is medium
    return 'medium'


def extract_nutritional_info(recipe_data):
    """
    Extract nutritional information from Spoonacular recipe data.
    
    Args:
        recipe_data: Dict containing recipe data from Spoonacular
        
    Returns:
        dict: Nutritional information (calories, protein, carbs, fat)
    """
    nutrition = {
        'calories': None,
        'protein': None,
        'carbs': None,
        'fat': None
    }
    
    if not recipe_data:
        return nutrition
    
    # Spoonacular provides nutrition in the 'nutrition' key
    if 'nutrition' in recipe_data:
        nutrients = recipe_data['nutrition'].get('nutrients', [])
        for nutrient in nutrients:
            name = nutrient.get('name', '').lower()
            amount = nutrient.get('amount', 0)
            
            if 'calorie' in name:
                nutrition['calories'] = int(amount)
            elif 'protein' in name:
                nutrition['protein'] = int(amount)
            elif 'carbohydrate' in name:
                nutrition['carbs'] = int(amount)
            elif 'fat' in name and 'saturated' not in name:
                nutrition['fat'] = int(amount)
    
    return nutrition


def extract_recipe_times(recipe_data):
    """
    Extract prep and cook times from recipe data.
    
    Args:
        recipe_data: Dict containing recipe data
        
    Returns:
        tuple: (prep_time, cook_time) in minutes
    """
    prep_time = recipe_data.get('preparationMinutes') or recipe_data.get('prepTime')
    cook_time = recipe_data.get('cookingMinutes') or recipe_data.get('cookTime')
    
    # Handle string values
    if isinstance(prep_time, str):
        prep_time = int(re.sub(r'[^\d]', '', prep_time) or 0)
    if isinstance(cook_time, str):
        cook_time = int(re.sub(r'[^\d]', '', cook_time) or 0)
    
    return prep_time, cook_time


def generate_shopping_list(recipes):
    """
    Generate a consolidated shopping list from multiple recipes.
    
    Args:
        recipes: List of SavedRecipe objects
        
    Returns:
        dict: Shopping list grouped by category
    """
    shopping_list = {
        'produce': [],
        'meat': [],
        'dairy': [],
        'bakery': [],
        'pantry': [],
        'spices': [],
        'frozen': [],
        'other': []
    }
    
    for recipe in recipes:
        ingredients = recipe.ingredients_used
        for ingredient in ingredients:
            # Categorize ingredient
            ingredient_lower = ingredient.lower()
            category = categorize_ingredient(ingredient_lower)
            
            # Add to appropriate category
            if ingredient not in shopping_list[category]:
                shopping_list[category].append(ingredient)
    
    return shopping_list


def categorize_ingredient(ingredient):
    """
    Categorize an individual ingredient into shopping list categories.
    
    Args:
        ingredient: String ingredient name
        
    Returns:
        str: Category name
    """
    ingredient = ingredient.lower()
    
    # Produce
    produce_keywords = ['tomato', 'onion', 'garlic', 'lettuce', 'carrot', 'potato', 'pepper', 'cucumber', 
                       'spinach', 'broccoli', 'cauliflower', 'apple', 'banana', 'orange', 'lemon', 'lime']
    if any(keyword in ingredient for keyword in produce_keywords):
        return 'produce'
    
    # Meat & Seafood
    if any(keyword in ingredient for keyword in NON_VEG_INGREDIENTS[:20]):  # Meat items
        return 'meat'
    
    # Dairy
    dairy_keywords = ['milk', 'cheese', 'butter', 'cream', 'yogurt', 'ghee', 'paneer']
    if any(keyword in ingredient for keyword in dairy_keywords):
        return 'dairy'
    
    # Bakery
    bakery_keywords = ['bread', 'bun', 'roll', 'tortilla', 'pita', 'naan']
    if any(keyword in ingredient for keyword in bakery_keywords):
        return 'bakery'
    
    # Spices
    spice_keywords = ['salt', 'pepper', 'spice', 'cumin', 'coriander', 'turmeric', 'paprika', 
                     'cinnamon', 'ginger', 'chili', 'masala', 'herb', 'basil', 'oregano']
    if any(keyword in ingredient for keyword in spice_keywords):
        return 'spices'
    
    # Frozen
    if 'frozen' in ingredient:
        return 'frozen'
    
    # Pantry (default for dry goods)
    pantry_keywords = ['flour', 'rice', 'pasta', 'oil', 'vinegar', 'sauce', 'sugar', 'honey']
    if any(keyword in ingredient for keyword in pantry_keywords):
        return 'pantry'
    
    return 'other'


def get_recipe_image_url(recipe_data):
    """
    Extract image URL from recipe data.
    
    Args:
        recipe_data: Dict containing recipe data
        
    Returns:
        str: Image URL or None
    """
    # Try different possible image keys
    image_keys = ['image', 'imageUrl', 'image_url', 'thumbnail']
    
    for key in image_keys:
        if key in recipe_data and recipe_data[key]:
            return recipe_data[key]
    
    return None
