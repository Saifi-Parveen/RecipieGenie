"""
Enhanced views for RecipeGenie - Additional API endpoints for new features
"""
from django.shortcuts import get_object_or_404
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_http_methods
from django.db.models import Q, Avg
from datetime import datetime, timedelta
import json

from .models import (
    SavedRecipe, RecipeCategory, CuisineType, RecipeRating,
    Collection, CollectionRecipe, MealPlan, ShoppingListItem, RecipeNote, RecipeLike
)
from .utils import (
    categorize_recipe, detect_cuisine, calculate_difficulty,
    extract_nutritional_info, get_recipe_image_url
)


@require_http_methods(["GET"])
def get_categories(request):
    """Get all recipe categories"""
    categories = RecipeCategory.objects.all()
    data = [{
        'name': cat.name,
        'display_name': cat.display_name,
        'icon': cat.icon,
        'color': cat.color,
        'description': cat.description
    } for cat in categories]
    return JsonResponse({'categories': data})


@require_http_methods(["GET"])
def get_cuisines(request):
    """Get all cuisine types"""
    cuisines = CuisineType.objects.all()
    data = [{
        'name': cuisine.name,
        'display_name': cuisine.display_name,
        'icon': cuisine.icon,
        'description': cuisine.description
    } for cuisine in cuisines]
    return JsonResponse({'cuisines': data})


@require_http_methods(["POST"])
@login_required
def rate_recipe(request, recipe_id):
    """Rate and review a recipe"""
    try:
        recipe = get_object_or_404(SavedRecipe, id=recipe_id)
        data = json.loads(request.body)
        
        rating_value = data.get('rating')
        review_text = data.get('review', '')
        
        if not rating_value or rating_value < 1 or rating_value > 5:
            return JsonResponse({'error': 'Valid rating (1-5) is required'}, status=400)
        
        # Create or update rating
        rating, created = RecipeRating.objects.update_or_create(
            recipe=recipe,
            user=request.user,
            defaults={
                'rating': rating_value,
                'review': review_text
            }
        )
        
        # Update recipe's average rating
        avg_rating = RecipeRating.objects.filter(recipe=recipe).aggregate(Avg('rating'))['rating__avg']
        total_ratings = RecipeRating.objects.filter(recipe=recipe).count()
        
        recipe.average_rating = avg_rating or 0
        recipe.total_ratings = total_ratings
        recipe.save()
        
        return JsonResponse({
            'success': True,
            'message': 'Rating submitted successfully',
            'average_rating': recipe.average_rating,
            'total_ratings': recipe.total_ratings
        })
        
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@require_http_methods(["GET"])
def get_recipe_ratings(request, recipe_id):
    """Get all ratings for a recipe"""
    recipe = get_object_or_404(SavedRecipe, id=recipe_id)
    ratings = RecipeRating.objects.filter(recipe=recipe).select_related('user')
    
    data = [{
        'user': rating.user.username,
        'rating': rating.rating,
        'review': rating.review,
        'created_at': rating.created_at.isoformat()
    } for rating in ratings]
    
    return JsonResponse({
        'ratings': data,
        'average': recipe.average_rating,
        'total': recipe.total_ratings
    })


@require_http_methods(["GET", "POST"])
@login_required
def recipe_collections(request):
    """List all collections or create a new one"""
    if request.method == 'GET':
        collections = Collection.objects.filter(user=request.user)
        data = [{
            'id': coll.id,
            'name': coll.name,
            'description': coll.description,
            'created_at': coll.created_at.isoformat()
        } for coll in collections]
        return JsonResponse({'collections': data})
    
    else:  # POST
        try:
            data = json.loads(request.body)
            name = data.get('name')
            description = data.get('description', '')
            
            if not name:
                return JsonResponse({'error': 'Collection name is required'}, status=400)
            
            collection = Collection.objects.create(
                user=request.user,
                name=name,
                description=description
            )
            
            return JsonResponse({
                'success': True,
                'collection_id': collection.id,
                'message': 'Collection created successfully'
            })
        
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)


@require_http_methods(["POST"])
@login_required
def add_to_collection(request, collection_id, recipe_id):
    """Add a recipe to a collection"""
    try:
        collection = get_object_or_404(Collection, id=collection_id, user=request.user)
        
        # We need recipe details, but here we might just have ID from frontend (Spoonacular ID)
        # So we need to fetch recipe title/image from frontend or handle it differently
        # For now assuming request sends title and image
        
        data = json.loads(request.body)
        title = data.get('title', 'Unknown Recipe')
        image = data.get('image', '')
        
        # Check if already exists
        if CollectionRecipe.objects.filter(collection=collection, recipe_id=recipe_id).exists():
             return JsonResponse({'success': True, 'message': 'Recipe already in collection'})

        CollectionRecipe.objects.create(
            collection=collection,
            recipe_id=recipe_id,
            title=title,
            image=image
        )
        
        return JsonResponse({
            'success': True,
            'message': f'Recipe added to {collection.name}'
        })
    
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@require_http_methods(["GET"])
@login_required
def get_collection_recipes(request, collection_id):
    """Get all recipes in a specific collection"""
    try:
        collection = get_object_or_404(Collection, id=collection_id, user=request.user)
        recipes = collection.recipes.all()
        
        data = [{
            'id': r.recipe_id,
            'title': r.title,
            'image': r.image,
            'added_at': r.added_at.isoformat()
        } for r in recipes]
        
        return JsonResponse({
            'success': True,
            'collection': {
                'id': collection.id,
                'name': collection.name
            },
            'recipes': data
        })
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)
@require_http_methods(["GET"])
@login_required
def get_saved_recipe_detail(request, recipe_id):
    """Get full details of a saved recipe"""
    try:
        recipe = get_object_or_404(SavedRecipe, id=recipe_id, user=request.user)
        return JsonResponse({
            'success': True,
            'recipe': recipe.recipe_data
        })
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)



@require_http_methods(["GET", "POST"])
@login_required
def meal_planner(request):
    """Get meal plans for a week or create a new meal plan"""
    if request.method == 'GET':
        # Get date range (default to current week)
        today = datetime.now().date()
        start_date = today - timedelta(days=today.weekday())
        end_date = start_date + timedelta(days=6)
        
        meal_plans = MealPlan.objects.filter(
            user=request.user,
            date__gte=start_date,
            date__lte=end_date
        )
        
        data = [{
            'id': plan.id,
            'date': plan.date.isoformat(),
            'meal_type': plan.meal_type,
            'recipe': {
                'id': plan.recipe_id,
                'title': plan.recipe_title,
                'image_url': plan.recipe_image
            },
        } for plan in meal_plans]
        
        return JsonResponse({'meal_plans': data})
    
    else:  # POST
        try:
            data = json.loads(request.body)
            recipe_id = data.get('recipe_id')
            title = data.get('title', '')
            image = data.get('image', '')
            date = datetime.fromisoformat(data.get('date')).date()
            meal_type = data.get('meal_type')
            
            # Allow multiple items per meal slot? Yes.
            
            meal_plan = MealPlan.objects.create(
                user=request.user,
                date=date,
                meal_type=meal_type,
                recipe_id=recipe_id,
                recipe_title=title,
                recipe_image=image
            )
            
            return JsonResponse({
                'success': True,
                'message': 'Meal plan created successfully'
            })
        
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)


@require_http_methods(["GET", "POST"])
@login_required
def shopping_list(request):
    """Get shopping list or add items"""
    if request.method == 'GET':
        items = ShoppingListItem.objects.filter(user=request.user)
        
        # Return simple list, frontend can group
        data = [{
            'id': item.id,
            'ingredient': item.ingredient,
            'is_checked': item.is_checked,
            'created_at': item.created_at.isoformat()
        } for item in items]
        
        return JsonResponse({'shopping_list': data})
    
    else:  # POST
        try:
            data = json.loads(request.body)
            ingredient = data.get('ingredient')
            
            ShoppingListItem.objects.create(
                user=request.user,
                ingredient=ingredient
            )
            
            return JsonResponse({
                'success': True,
                'message': 'Item added to shopping list'
            })
        
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)


@require_http_methods(["POST"])
@login_required
def toggle_shopping_item(request, item_id):
    """Toggle shopping list item as checked/unchecked"""
    try:
        item = get_object_or_404(ShoppingListItem, id=item_id, user=request.user)
        item.is_checked = not item.is_checked
        item.save()
        
        return JsonResponse({
            'success': True,
            'is_checked': item.is_checked
        })
    
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@require_http_methods(["POST"])
@login_required
def like_recipe(request, recipe_id):
    """Like or unlike a recipe"""
    try:
        recipe = get_object_or_404(SavedRecipe, id=recipe_id)
        
        like, created = RecipeLike.objects.get_or_create(
            user=request.user,
            recipe=recipe
        )
        
        if not created:
            # Already liked, so unlike
            like.delete()
            return JsonResponse({
                'success': True,
                'liked': False,
                'message': 'Recipe unliked'
            })
        
        return JsonResponse({
            'success': True,
            'liked': True,
            'message': 'Recipe liked'
        })
    
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@require_http_methods(["GET"])
def filter_recipes(request):
    """Advanced recipe filtering"""
    recipes = SavedRecipe.objects.filter(is_public=True)
    
    # Filter by category
    category = request.GET.get('category')
    if category:
        recipes = recipes.filter(category__name=category)
    
    # Filter by cuisine
    cuisine = request.GET.get('cuisine')
    if cuisine:
        recipes = recipes.filter(cuisine__name=cuisine)
    
    # Filter by difficulty
    difficulty = request.GET.get('difficulty')
    if difficulty:
        recipes = recipes.filter(difficulty=difficulty)
    
    # Filter by max cooking time
    max_time = request.GET.get('max_time')
    if max_time:
        recipes = recipes.filter(
            prep_time__lte=int(max_time),
            cook_time__lte=int(max_time)
        )
    
    # Search by title or ingredients
    search = request.GET.get('search')
    if search:
        recipes = recipes.filter(
            Q(title__icontains=search) |
            Q(description__icontains=search)
        )
    
    # Order by rating or date
    order_by = request.GET.get('order_by', '-created_at')
    recipes = recipes.order_by(order_by)
    
    # Limit results
    limit = int(request.GET.get('limit', 20))
    recipes = recipes[:limit]
    
    data = [{
        'id': recipe.id,
        'title': recipe.title,
        'description': recipe.description,
        'category': recipe.category.display_name if recipe.category else None,
        'cuisine': recipe.cuisine.display_name if recipe.cuisine else None,
        'difficulty': recipe.difficulty,
        'prep_time': recipe.prep_time,
        'cook_time': recipe.cook_time,
        'total_time': recipe.total_time,
        'servings': recipe.servings,
        'calories': recipe.calories,
        'average_rating': recipe.average_rating,
        'total_ratings': recipe.total_ratings,
        'image_url': recipe.image_url,
        'created_at': recipe.created_at.isoformat()
    } for recipe in recipes]
    
    return JsonResponse({'recipes': data, 'count': len(data)})


@require_http_methods(["GET"])
@login_required
def user_stats(request):
    """Get user cooking statistics"""
    user = request.user
    
    saved_count = SavedRecipe.objects.filter(user=user).count()
    collections_count = Collection.objects.filter(user=user).count()
    ratings_given = RecipeRating.objects.filter(user=user).count()
    
    # Favorite cuisine (most common in saved recipes)
    cuisine_counts = {}
    for recipe in SavedRecipe.objects.filter(user=user):
        if recipe.cuisine:
            cuisine_name = recipe.cuisine.display_name
            cuisine_counts[cuisine_name] = cuisine_counts.get(cuisine_name, 0) + 1
    
    favorite_cuisine = max(cuisine_counts, key=cuisine_counts.get) if cuisine_counts else None
    
    stats = {
        'total_recipes_saved': saved_count,
        'total_collections': collections_count,
        'total_ratings_given': ratings_given,
        'favorite_cuisine': favorite_cuisine,
        'cuisine_breakdown': cuisine_counts
    }
    
    return JsonResponse(stats)
