from django.shortcuts import render, redirect
from django.http import JsonResponse
from django.conf import settings
from django.contrib.auth import login, authenticate
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.views.decorators.http import require_http_methods
import requests
import json
from openai import OpenAI
from .models import SavedRecipe

# Create your views here.

def index(request):
    """Render the home page with ingredients form"""
    return render(request, 'index.html')


def get_recipes(request):
    """
    Accept ingredient input, fetch recipes from Spoonacular API, and return JSON data.
    
    Expected POST data:
    - ingredients: comma-separated string of ingredients
    """
    if request.method != 'POST':
        return JsonResponse({'error': 'Method not allowed. Use POST.'}, status=405)
    
    # Get ingredients and filters from request
    ingredients = request.POST.get('ingredients', '').strip()
    cuisine = request.POST.get('cuisine', '').strip()
    
    if not ingredients:
        return JsonResponse({'error': 'Ingredients are required'}, status=400)
    
    # Get API key from settings
    api_key = settings.SPOONACULAR_API_KEY
    
    if not api_key:
        return JsonResponse({
            'error': 'Spoonacular API key not configured. Please set SPOONACULAR_API_KEY environment variable.'
        }, status=500)
    
    try:
        # Prepare API request parameters
        # Split ingredients by comma and clean them
        ingredients_list = [ing.strip() for ing in ingredients.split(',') if ing.strip()]
        ingredients_string = ','.join(ingredients_list)
        
        # Spoonacular API parameters using complexSearch
        params = {
            'includeIngredients': ingredients_string,
            'number': 12,  # Number of recipes to return
            'addRecipeInformation': True, # Get detailed info like readyInMinutes, servings
            'fillIngredients': True, # Get used/missed ingredients breakdown
            'instructionsRequired': True,
            'limitLicense': True,
            'ignorePantry': True,
            'apiKey': api_key
        }
        
        # Add cuisine filter if provided
        if cuisine:
            params['cuisine'] = cuisine
        
        # Make API request
        response = requests.get(
            settings.SPOONACULAR_API_URL,
            params=params,
            timeout=10
        )
        
        # Check if request was successful
        response.raise_for_status()
        
        # Parse JSON response
        data = response.json()
        recipes_data = data.get('results', [])
        
        # Return JSON response
        return JsonResponse({
            'success': True,
            'count': len(recipes_data),
            'recipes': recipes_data
        }, json_dumps_params={'indent': 2})
        
    except requests.exceptions.RequestException as e:
        # Handle API request errors
        error_message = 'Failed to fetch recipes from Spoonacular API'
        is_quota_error = False
        
        if hasattr(e, 'response') and e.response is not None:
            if e.response.status_code in [402, 429]:
                is_quota_error = True
            try:
                error_detail = e.response.json()
                error_message = error_detail.get('message', error_message)
            except:
                error_message = f'API Error: {e.response.status_code}'
        
        # ========== FEATURE 6: API FALLBACK TO VERIFIED USER RECIPES ==========
        # When Spoonacular API fails, show verified community recipes instead
        if is_quota_error or True:  # Fallback on any API error
            from .models import UserRecipe
            
            # Get approved/featured user recipes
            fallback_recipes = UserRecipe.objects.filter(
                verification_status__in=['approved', 'featured'],
                is_public=True
            ).select_related('user', 'category', 'cuisine')
            
            # Apply cuisine filter if provided
            if cuisine:
                fallback_recipes = fallback_recipes.filter(cuisine__name__icontains=cuisine)
            
            # Limit to 12 recipes
            fallback_recipes = fallback_recipes.order_by('-views_count', '-created_at')[:12]
            
            # Format to match Spoonacular API response structure
            formatted_recipes = []
            for recipe in fallback_recipes:
                formatted_recipes.append({
                    'id': f'user_{recipe.id}',  # Prefix to distinguish from API recipes
                    'title': f'{recipe.title} ✓',  # Badge for verified  
                    'image': recipe.image.url if recipe.image else recipe.image_url,
                    'readyInMinutes': recipe.total_time,
                    'servings': recipe.servings,
                    'sourceUrl': f'/user-recipe/{recipe.id}/',
                    'vegetarian': recipe.category.name == 'veg' if recipe.category else False,
                    'vegan': recipe.category.name == 'vegan' if recipe.category else False,
                    'pricePerServing': 0,  # Not tracked for user recipes
                    'spoonacularScore': min(95, 70 + (recipe.likes_count * 2)),  # Approximate score
                    'usedIngredientCount': len(recipe.ingredients) if recipe.ingredients else 0,
                    'missedIngredientCount': 0,
                    'usedIngredients': recipe.ingredients[:3] if recipe.ingredients else [],
                    'missedIngredients': [],
                    # Additional metadata
                    'isUserRecipe': True,
                    'recipeOwner': recipe.user.username,
                    'verificationStatus': recipe.verification_status,
                    'likes': recipe.likes_count,
                    'views': recipe.views_count
                })
            
            return JsonResponse({
                'success': True,
                'count': len(formatted_recipes),
                'recipes': formatted_recipes,
                'warning': 'API Unavailable - Showing Verified Community Recipes',
                'source': 'community'
            }, json_dumps_params={'indent': 2})

        return JsonResponse({
            'success': False,
            'error': error_message
        }, status=500)
        
    except json.JSONDecodeError:
        return JsonResponse({
            'success': False,
            'error': 'Invalid JSON response from API'
        }, status=500)
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': f'An unexpected error occurred: {str(e)}'
        }, status=500)


def ai_recipe(request):
    """
    Accept ingredient input and return an AI-generated custom recipe.
    
    Expected POST data:
    - ingredients: comma-separated string of ingredients
    """
    if request.method != 'POST':
        return JsonResponse({'error': 'Method not allowed. Use POST.'}, status=405)
    
    # Get ingredients from request
    ingredients = request.POST.get('ingredients', '').strip()
    
    if not ingredients:
        return JsonResponse({'error': 'Ingredients are required'}, status=400)
    
    # Get API key from settings
    api_key = settings.OPENAI_API_KEY
    
    if not api_key:
        return JsonResponse({
            'error': 'OpenAI API key not configured. Please set OPENAI_API_KEY environment variable.'
        }, status=500)
    
    try:
        # Initialize OpenAI client
        client = OpenAI(api_key=api_key)
        
        # Prepare ingredients list
        ingredients_list = [ing.strip() for ing in ingredients.split(',') if ing.strip()]
        ingredients_text = ', '.join(ingredients_list)
        
        # Create prompt for AI
        prompt = f"""Create a delicious and detailed recipe using the following ingredients: {ingredients_text}

Please provide a complete recipe in the following JSON format:
{{
    "title": "Recipe name",
    "description": "Brief description of the dish",
    "prep_time": "Preparation time in minutes",
    "cook_time": "Cooking time in minutes",
    "servings": "Number of servings",
    "difficulty": "Easy/Medium/Hard",
    "ingredients": [
        {{"name": "ingredient name", "amount": "quantity", "unit": "unit of measurement"}}
    ],
    "instructions": [
        "Step 1 instruction",
        "Step 2 instruction"
    ],
    "tips": "Optional cooking tips or variations"
}}

Make sure the recipe is creative, well-structured, and uses the provided ingredients as the main components. You may suggest additional common pantry items if needed, but prioritize the given ingredients."""
        
        # Call OpenAI API
        response = client.chat.completions.create(
            model=settings.OPENAI_MODEL,
            messages=[
                {
                    "role": "system",
                    "content": "You are a professional chef and recipe creator. Always respond with valid JSON format for recipes."
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            temperature=0.7,
            max_tokens=1500
        )
        
        # Extract the recipe from the response
        recipe_text = response.choices[0].message.content.strip()
        
        # Try to parse JSON from the response
        # Sometimes the AI wraps JSON in markdown code blocks
        if recipe_text.startswith('```'):
            # Remove markdown code block markers
            recipe_text = recipe_text.replace('```json', '').replace('```', '').strip()
        
        try:
            recipe_data = json.loads(recipe_text)
        except json.JSONDecodeError:
            # If JSON parsing fails, return the text as-is with a note
            return JsonResponse({
                'success': True,
                'recipe': {
                    'title': 'AI Generated Recipe',
                    'raw_response': recipe_text,
                    'note': 'Recipe generated but could not be parsed as JSON'
                }
            })
        
        # Return JSON response
        return JsonResponse({
            'success': True,
            'recipe': recipe_data,
            'ingredients_used': ingredients_list
        }, json_dumps_params={'indent': 2})
        
    except Exception as e:
        # Handle errors
        error_message = 'Failed to generate AI recipe'
        if hasattr(e, 'message'):
            error_message = str(e.message)
        elif hasattr(e, 'response'):
            try:
                error_detail = e.response.json()
                error_message = error_detail.get('error', {}).get('message', error_message)
            except:
                error_message = f'API Error: {str(e)}'
        else:
            error_message = str(e)
        
        return JsonResponse({
            'success': False,
            'error': error_message
        }, status=500)


def register_view(request):
    """User registration view"""
    if request.user.is_authenticated:
        return redirect('index')
    
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            username = form.cleaned_data.get('username')
            messages.success(request, f'Account created for {username}! You can now log in.')
            # Auto-login after registration
            login(request, user)
            return redirect('index')
    else:
        form = UserCreationForm()
    
    return render(request, 'registration/auth.html', {'form': form, 'is_login': False})


def login_view(request):
    """User login view"""
    if request.user.is_authenticated:
        messages.info(request, f'You are already logged in as {request.user.username}. Go to Home.')
        return render(request, 'registration/auth.html', {'is_login': True, 'already_logged_in': True})
    
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        
        if user is not None:
            login(request, user)
            messages.success(request, f'Welcome back, {username}!')
            next_url = request.GET.get('next', 'index')
            return redirect(next_url)
        else:
            messages.error(request, 'Invalid username or password.')
    
    return render(request, 'registration/auth.html', {'is_login': True})


@login_required
def logout_view(request):
    """User logout view"""
    from django.contrib.auth import logout
    logout(request)
    messages.success(request, 'You have been logged out successfully.')
    return redirect('index')


@login_required
def profile_view(request):
    """User profile page showing saved recipes, created recipes, and badges"""
    from .models import SavedRecipe, UserRecipe, UserBadge
    
    saved_recipes = SavedRecipe.objects.filter(user=request.user).order_by('-created_at')
    
    # Get user's created recipes
    created_recipes = UserRecipe.objects.filter(user=request.user).order_by('-created_at')
    
    # Get earned badges
    badges = UserBadge.objects.filter(user=request.user).select_related('badge')
    
    # Calculate stats
    total_likes = sum(r.likes_count for r in created_recipes)
    total_views = sum(r.views_count for r in created_recipes)
    
    return render(request, 'profile.html', {
        'saved_recipes': saved_recipes,
        'created_recipes': created_recipes,
        'badges': badges,
        'total_likes': total_likes,
        'total_views': total_views,
        'user': request.user
    })


@login_required
@require_http_methods(["POST"])
def save_recipe(request):
    """Save a recipe to user's profile"""
    # Explicit authentication check for AJAX requests
    if not request.user.is_authenticated:
        return JsonResponse({
            'success': False,
            'error': 'Please login to save recipes',
            'redirect': '/login/'
        }, status=401)
    
    try:
        # Get recipe data from request
        recipe_data = json.loads(request.body) if request.body else {}
        
        title = recipe_data.get('title', '')
        description = recipe_data.get('description', '')
        recipe_json = recipe_data.get('recipe_data', {})
        ingredients_used = recipe_data.get('ingredients_used', [])
        source = recipe_data.get('source', 'spoonacular')
        
        if not title:
            return JsonResponse({
                'success': False,
                'error': 'Recipe title is required'
            }, status=400)
        
        # Check if recipe already exists for this user
        existing_recipe = SavedRecipe.objects.filter(
            user=request.user,
            title=title,
            source=source
        ).first()
        
        if existing_recipe:
            return JsonResponse({
                'success': False,
                'error': 'Recipe already saved'
            }, status=400)
        
        # Create and save the recipe
        saved_recipe = SavedRecipe.objects.create(
            user=request.user,
            title=title,
            description=description,
            recipe_data=recipe_json,
            ingredients_used=ingredients_used,
            source=source
        )
        
        return JsonResponse({
            'success': True,
            'message': 'Recipe saved successfully',
            'recipe_id': saved_recipe.id
        })
        
    except json.JSONDecodeError:
        return JsonResponse({
            'success': False,
            'error': 'Invalid JSON data'
        }, status=400)
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': f'Failed to save recipe: {str(e)}'
        }, status=500)


@login_required
@require_http_methods(["POST"])
def delete_saved_recipe(request, recipe_id):
    """Delete a saved recipe"""
    try:
        recipe = SavedRecipe.objects.get(id=recipe_id, user=request.user)
        recipe.delete()
        return JsonResponse({
            'success': True,
            'message': 'Recipe deleted successfully'
        })
    except SavedRecipe.DoesNotExist:
        return JsonResponse({
            'success': False,
            'error': 'Recipe not found'
        }, status=404)
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': f'Failed to delete recipe: {str(e)}'
        }, status=500)