"""
Admin Moderation Views - For staff to approve/reject user recipes
"""
from django.shortcuts import render, get_object_or_404, redirect
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required, user_passes_test
from django.views.decorators.http import require_http_methods
from django.utils import timezone
from django.core.paginator import Paginator
import json

from .models import UserRecipe, Notification


def is_staff_user(user):
    return user.is_staff


@login_required
@user_passes_test(is_staff_user)
@require_http_methods(["GET"])
def moderation_dashboard(request):
    """Admin dashboard for moderating user recipes"""
    # Get filter status
    status = request.GET.get('status', 'pending')
    
    recipes = UserRecipe.objects.select_related(
        'user', 'category', 'cuisine'
    ).order_by('-created_at')
    
    if status:
        recipes = recipes.filter(verification_status=status)
    
    # Pagination
    paginator = Paginator(recipes, 20)
    page_number = request.GET.get('page', 1)
    page_obj = paginator.get_page(page_number)
    
    # Counts for each status
    pending_count = UserRecipe.objects.filter(verification_status='pending').count()
    approved_count = UserRecipe.objects.filter(verification_status='approved').count()
    rejected_count = UserRecipe.objects.filter(verification_status='rejected').count()
    featured_count = UserRecipe.objects.filter(verification_status='featured').count()
    
    return render(request, 'admin_moderation.html', {
        'recipes': page_obj,
        'current_status': status,
        'pending_count': pending_count,
        'approved_count': approved_count,
        'rejected_count': rejected_count,
        'featured_count': featured_count
    })


@login_required
@user_passes_test(is_staff_user)
@require_http_methods(["POST"])
def approve_recipe(request, recipe_id):
    """Approve a user recipe"""
    try:
        recipe = get_object_or_404(UserRecipe, id=recipe_id)
        
        recipe.verification_status = 'approved'
        recipe.verified_by = request.user
        recipe.verified_at = timezone.now()
        recipe.save(update_fields=['verification_status', 'verified_by', 'verified_at'])
        
        # Notify recipe owner
        Notification.objects.create(
            user=recipe.user,
            notification_type='recipe_approved',
            message=f'🎉 Your recipe "{recipe.title}" has been approved and is now visible to everyone!',
            link=f'/user-recipe/{recipe.id}/'
        )
        
        # Check for badges
        from .user_recipe_views import check_and_award_badges
        check_and_award_badges(recipe.user)
        
        return JsonResponse({
            'success': True,
            'message': f'Recipe "{recipe.title}" approved'
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)


@login_required
@user_passes_test(is_staff_user)
@require_http_methods(["POST"])
def reject_recipe(request, recipe_id):
    """Reject a user recipe with optional feedback"""
    try:
        recipe = get_object_or_404(UserRecipe, id=recipe_id)
        data = json.loads(request.body) if request.body else {}
        
        admin_notes = data.get('admin_notes', '')
        
        recipe.verification_status = 'rejected'
        recipe.verified_by = request.user
        recipe.verified_at = timezone.now()
        recipe.admin_notes = admin_notes
        recipe.save(update_fields=['verification_status', 'verified_by', 'verified_at', 'admin_notes'])
        
        # Notify recipe owner
        message = f'Your recipe "{recipe.title}" was not approved.'
        if admin_notes:
            message += f' Reason: {admin_notes}'
        
        Notification.objects.create(
            user=recipe.user,
            notification_type='recipe_rejected',
            message=message,
            link=f'/user-recipe/{recipe.id}/'
        )
        
        return JsonResponse({
            'success': True,
            'message': f'Recipe "{recipe.title}" rejected'
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)


@login_required
@user_passes_test(is_staff_user)
@require_http_methods(["POST"])
def feature_recipe(request, recipe_id):
    """Mark a recipe as featured (special highlight)"""
    try:
        recipe = get_object_or_404(UserRecipe, id=recipe_id)
        
        recipe.verification_status = 'featured'
        recipe.verified_by = request.user
        recipe.verified_at = timezone.now()
        recipe.save(update_fields=['verification_status', 'verified_by', 'verified_at'])
        
        # Notify recipe owner
        Notification.objects.create(
            user=recipe.user,
            notification_type='recipe_featured',
            message=f'⭐ Your recipe "{recipe.title}" has been featured!',
            link=f'/user-recipe/{recipe.id}/'
        )
        
        return JsonResponse({
            'success': True,
            'message': f'Recipe "{recipe.title}" featured'
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)
