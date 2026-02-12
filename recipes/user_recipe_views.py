"""
User Recipe Views - Handle user-created recipes with verification
"""
from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_http_methods
from django.core.paginator import Paginator
import json

from .models import (
    UserRecipe, RecipeCategory, CuisineType,
    Notification, UserBadge, Badge
)


@login_required
def create_user_recipe(request):
    """Create a new user recipe - GET shows form, POST saves"""
    if request.method == 'GET':
        categories = RecipeCategory.objects.all()
        cuisines = CuisineType.objects.all()
        return render(request, 'create_recipe.html', {
            'categories': categories,
            'cuisines': cuisines
        })
    
    elif request.method == 'POST':
        try:
            # Handle both multipart form data and JSON
            if request.content_type == 'application/json':
                data = json.loads(request.body)
                image_file = None
            else:
                data = request.POST
                image_file = request.FILES.get('image')
            
            title = data.get('title')
            description = data.get('description')
            
            # Parse JSON fields
            ingredients = json.loads(data.get('ingredients', '[]'))
            instructions = json.loads(data.get('instructions', '[]'))
            tags = json.loads(data.get('tags', '[]'))
            
            # Get category and cuisine
            category_id = data.get('category')
            cuisine_id = data.get('cuisine')
            
            # Create recipe
            recipe = UserRecipe.objects.create(
                user=request.user,
                title=title,
                description=description,
                ingredients=ingredients,
                instructions=instructions,
                prep_time=data.get('prep_time'),
                cook_time=data.get('cook_time'),
                servings=data.get('servings', 4),
                difficulty=data.get('difficulty', 'medium'),
                category_id=category_id if category_id else None,
                cuisine_id=cuisine_id if cuisine_id else None,
                image=image_file,
                image_url=data.get('image_url', ''),
                tags=tags,
                calories=data.get('calories'),
                protein=data.get('protein'),
                carbs=data.get('carbs'),
                fat=data.get('fat'),
                is_public=data.get('is_public', 'true').lower() == 'true',
                verification_status='pending'
            )
            
            # Check for first recipe badge
            check_and_award_badges(request.user)
            
           # Notify user
            Notification.objects.create(
                user=request.user,
                notification_type='recipe_approved',  # Will change based on admin action
                message=f'Your recipe "{title}" has been submitted for review!',
                link=f'/user-recipe/{recipe.id}/'
            )
            
            return JsonResponse({
                'success': True,
                'message': 'Recipe created successfully! It will appear in search results once approved by admin.',
                'recipe_id': recipe.id
            })
            
        except Exception as e:
            return JsonResponse({
                'success': False,
                'error': str(e)
            }, status=500)


@require_http_methods(["GET"])
def browse_community_recipes(request):
    """Browse all approved user-created recipes"""
    # Only show approved and featured recipes for public browse
    recipes = UserRecipe.objects.filter(
        verification_status__in=['approved', 'featured'],
        is_public=True
    ).select_related('user', 'category', 'cuisine')
    
    # Filters
    category = request.GET.get('category')
    if category:
        recipes = recipes.filter(category__name=category)
    
    cuisine = request.GET.get('cuisine')
    if cuisine:
        recipes = recipes.filter(cuisine__name=cuisine)
    
    difficulty = request.GET.get('difficulty')
    if difficulty:
        recipes = recipes.filter(difficulty=difficulty)
    
    # Sorting
    sort_by = request.GET.get('sort', '-created_at')
    recipes = recipes.order_by(sort_by)
    
    # Pagination
    paginator = Paginator(recipes, 12)
    page_number = request.GET.get('page', 1)
    page_obj = paginator.get_page(page_number)
    
    categories = RecipeCategory.objects.all()
    for cat in categories:
        cat.is_selected = (cat.name == category)
        
    cuisines = CuisineType.objects.all()
    for c in cuisines:
        c.is_selected = (c.name == cuisine)
        
    difficulties = [
        {'name': 'easy', 'display': 'Easy', 'selected': difficulty == 'easy'},
        {'name': 'medium', 'display': 'Medium', 'selected': difficulty == 'medium'},
        {'name': 'hard', 'display': 'Hard', 'selected': difficulty == 'hard'},
    ]
    
    sort_options = [
        {'name': '-created_at', 'display': 'Newest First', 'selected': sort_by == '-created_at'},
        {'name': '-views_count', 'display': 'Most Viewed', 'selected': sort_by == '-views_count'},
        {'name': '-likes_count', 'display': 'Most Liked', 'selected': sort_by == '-likes_count'},
    ]
    
    return render(request, 'community_recipes_v2.html', {
        'recipes': page_obj,
        'categories': categories,
        'cuisines': cuisines,
        'difficulties': difficulties,
        'sort_options': sort_options,
        'current_category': category,
        'current_cuisine': cuisine,
        'current_difficulty': difficulty,
        'current_sort': sort_by
    })


@require_http_methods(["GET"])
def user_recipe_detail(request, recipe_id):
    """View a single user recipe"""
    recipe = get_object_or_404(UserRecipe, id=recipe_id)
    
    # Check permissions: owner can always see, others only if approved/featured
    if recipe.user != request.user and not recipe.is_verified:
        return render(request, '403.html', status=403)
    
    # Increment view count
    recipe.views_count += 1
    recipe.save(update_fields=['views_count'])
    
    # Check if current user liked this recipe
    user_liked = False
    if request.user.is_authenticated:
        from .models import UserRecipeLike
        user_liked = UserRecipeLike.objects.filter(
            user=request.user, 
            recipe=recipe
        ).exists()
    
    return render(request, 'recipe_detail.html', {
        'recipe': recipe,
        'is_user_recipe': True,
        'user_liked': user_liked
    })


@login_required
@require_http_methods(["GET", "POST"])
def edit_user_recipe(request, recipe_id):
    """Edit user's own recipe"""
    recipe = get_object_or_404(UserRecipe, id=recipe_id, user=request.user)
    
    if request.method == 'GET':
        categories = RecipeCategory.objects.all()
        cuisines = CuisineType.objects.all()
        return render(request, 'create_recipe.html', {
            'recipe': recipe,
            'categories': categories,
            'cuisines': cuisines,
            'is_edit': True
        })
    
    elif request.method == 'POST':
        try:
            if request.content_type == 'application/json':
                data = json.loads(request.body)
                image_file = None
            else:
                data = request.POST
                image_file = request.FILES.get('image')
            
            # Update fields
            recipe.title = data.get('title', recipe.title)
            recipe.description = data.get('description', recipe.description)
            recipe.ingredients = json.loads(data.get('ingredients', json.dumps(recipe.ingredients)))
            recipe.instructions = json.loads(data.get('instructions', json.dumps(recipe.instructions)))
            recipe.prep_time = data.get('prep_time', recipe.prep_time)
            recipe.cook_time = data.get('cook_time', recipe.cook_time)
            recipe.servings = data.get('servings', recipe.servings)
            recipe.difficulty = data.get('difficulty', recipe.difficulty)
            
            if data.get('category'):
                recipe.category_id = data.get('category')
            if data.get('cuisine'):
                recipe.cuisine_id = data.get('cuisine')
            
            if image_file:
                recipe.image = image_file
            if data.get('image_url'):
                recipe.image_url = data.get('image_url')
            
            recipe.tags = json.loads(data.get('tags', json.dumps(recipe.tags)))
            
            # Reset to pending if was rejected
            if recipe.verification_status == 'rejected':
                recipe.verification_status = 'pending'
                recipe.admin_notes = ''
            
            recipe.save()
            
            return JsonResponse({
                'success': True,
                'message': 'Recipe updated successfully!',
                'recipe_id': recipe.id
            })
            
        except Exception as e:
            return JsonResponse({
                'success': False,
                'error': str(e)
            }, status=500)


@login_required
@require_http_methods(["POST"])
def delete_user_recipe(request, recipe_id):
    """Delete user's own recipe"""
    try:
        recipe = get_object_or_404(UserRecipe, id=recipe_id, user=request.user)
        recipe.delete()
        
        return JsonResponse({
            'success': True,
            'message': 'Recipe deleted successfully'
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)


def check_and_award_badges(user):
    """Check if user earned any badges and award them"""
    from .models import UserRecipe, UserBadge, Badge
    
    # Get user's approved recipe count
    approved_count = UserRecipe.objects.filter(
        user=user,
        verification_status__in=['approved', 'featured']
    ).count()
    
    # Check for recipe count badges
    badges_to_check = Badge.objects.filter(
        is_active=True,
        criteria__type='recipe_count'
    )
    
    for badge in badges_to_check:
        required_count = badge.criteria.get('value', 0)
        if approved_count >= required_count:
            # Award badge if not already earned
            UserBadge.objects.get_or_create(
                user=user,
                badge=badge
            )
            # Notify user
            Notification.objects.create(
                user=user,
                notification_type='badge_earned',
                message=f'🏆 You earned the "{badge.name}" badge!',
                link='/profile/'
            )
