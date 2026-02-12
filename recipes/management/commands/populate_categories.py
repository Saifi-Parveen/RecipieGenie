"""
Management command to populate initial recipe categories and cuisine types
"""
from django.core.management.base import BaseCommand
from recipes.models import RecipeCategory, CuisineType


class Command(BaseCommand):
    help = 'Populate database with initial recipe categories and cuisine types'

    def handle(self, *args, **kwargs):
        self.stdout.write('Populating recipe categories and cuisines...')
        
        # Create Recipe Categories
        categories_data = [
            {
                'name': 'veg',
                'display_name': 'Vegetarian',
                'icon': '🥗',
                'color': '#10b981',
                'description': 'Recipes without meat, fish, or poultry'
            },
            {
                'name': 'non_veg',
                'display_name': 'Non-Vegetarian',
                'icon': '🍗',
                'color': '#ef4444',
                'description': 'Recipes containing meat, fish, or poultry'
            },
            {
                'name': 'vegan',
                'display_name': 'Vegan',
                'icon': '🌱',
                'color': '#22c55e',
                'description': 'Plant-based recipes with no animal products'
            },
            {
                'name': 'pescatarian',
                'display_name': 'Pescatarian',
                'icon': '🐟',
                'color': '#3b82f6',
                'description': 'Vegetarian diet including fish and seafood'
            },
            {
                'name': 'keto',
                'display_name': 'Keto',
                'icon': '🥑',
                'color': '#8b5cf6',
                'description': 'Low-carb, high-fat ketogenic recipes'
            },
            {
                'name': 'paleo',
                'display_name': 'Paleo',
                'icon': '🥩',
                'color': '#f59e0b',
                'description': 'Recipes following paleolithic diet principles'
            },
        ]
        
        for category_data in categories_data:
            category, created = RecipeCategory.objects.get_or_create(
                name=category_data['name'],
                defaults={
                    'display_name': category_data['display_name'],
                    'icon': category_data['icon'],
                    'color': category_data['color'],
                    'description': category_data['description']
                }
            )
            if created:
                self.stdout.write(self.style.SUCCESS(f'✓ Created category: {category.display_name}'))
            else:
                self.stdout.write(f'  Category already exists: {category.display_name}')
        
        # Create Cuisine Types
        cuisines_data = [
            {
                'name': 'indian',
                'display_name': 'Indian',
                'icon': '🇮🇳',
                'description': 'Traditional and modern Indian cuisine'
            },
            {
                'name': 'chinese',
                'display_name': 'Chinese',
                'icon': '🇨🇳',
                'description': 'Authentic Chinese dishes and flavors'
            },
            {
                'name': 'italian',
                'display_name': 'Italian',
                'icon': '🇮🇹',
                'description': 'Classic Italian recipes and pasta dishes'
            },
            {
                'name': 'mexican',
                'display_name': 'Mexican',
                'icon': '🇲🇽',
                'description': 'Spicy and flavorful Mexican cuisine'
            },
            {
                'name': 'thai',
                'display_name': 'Thai',
                'icon': '🇹🇭',
                'description': 'Aromatic Thai curries and stir-fries'
            },
            {
                'name': 'japanese',
                'display_name': 'Japanese',
                'icon': '🇯🇵',
                'description': 'Traditional Japanese dishes and sushi'
            },
            {
                'name': 'american',
                'display_name': 'American',
                'icon': '🇺🇸',
                'description': 'Classic American comfort food'
            },
            {
                'name': 'mediterranean',
                'display_name': 'Mediterranean',
                'icon': '🏖️',
                'description': 'Healthy Mediterranean diet recipes'
            },
            {
                'name': 'french',
                'display_name': 'French',
                'icon': '🇫🇷',
                'description': 'Elegant French cuisine and pastries'
            },
            {
                'name': 'korean',
                'display_name': 'Korean',
                'icon': '🇰🇷',
                'description': 'Spicy and savory Korean dishes'
            },
            {
                'name': 'middle_eastern',
                'display_name': 'Middle Eastern',
                'icon': '🏜️',
                'description': 'Rich Middle Eastern flavors'
            },
            {
                'name': 'greek',
                'display_name': 'Greek',
                'icon': '🇬🇷',
                'description': 'Fresh and healthy Greek cuisine'
            },
            {
                'name': 'spanish',
                'display_name': 'Spanish',
                'icon': '🇪🇸',
                'description': 'Traditional Spanish tapas and paella'
            },
            {
                'name': 'vietnamese',
                'display_name': 'Vietnamese',
                'icon': '🇻🇳',
                'description': 'Light and fresh Vietnamese dishes'
            },
            {
                'name': 'other',
                'display_name': 'Other',
                'icon': '🌍',
                'description': 'International and fusion cuisines'
            },
        ]
        
        for cuisine_data in cuisines_data:
            cuisine, created = CuisineType.objects.get_or_create(
                name=cuisine_data['name'],
                defaults={
                    'display_name': cuisine_data['display_name'],
                    'icon': cuisine_data['icon'],
                    'description': cuisine_data['description']
                }
            )
            if created:
                self.stdout.write(self.style.SUCCESS(f'✓ Created cuisine: {cuisine.display_name}'))
            else:
                self.stdout.write(f'  Cuisine already exists: {cuisine.display_name}')
        
        self.stdout.write(self.style.SUCCESS('\n✅ Successfully populated categories and cuisines!'))
