"""
Social Features & Notification Views
"""
from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.views.decorators.http import require_http_methods
from django.db.models import Q, Count
import json

from .models import (
    UserFollow, Notification, UserRecipe, UserRecipeLike,
    RecipeShare, SavedRecipe, Badge
)


# ============= NOTIFICATIONS =============

@login_required
@require_http_methods(["GET"])
def get_notifications(request):
    """Get user's notifications"""
    notifications = Notification.objects.filter(
        user=request.user
    ).select_related('triggered_by').order_by('-created_at')[:50]
    
    unread_count = Notification.objects.filter(
        user=request.user,
        is_read=False
    ).count()
    
    data = [{
        'id': n.id,
        'type': n.notification_type,
        'message': n.message,
        'link': n.link,
        'is_read': n.is_read,
        'created_at': n.created_at.isoformat(),
        'triggered_by': n.triggered_by.username if n.triggered_by else None
    } for n in notifications]
    
    return JsonResponse({
        'success': True,
        'notifications': data,
        'unread_count': unread_count
    })


@login_required
@require_http_methods(["POST"])
def mark_notification_read(request, notif_id):
    """Mark a single notification as read"""
    try:
        notification = get_object_or_404(Notification, id=notif_id, user=request.user)
        notification.is_read = True
        notification.save(update_fields=['is_read'])
        
        return JsonResponse({'success': True})
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=500)


@login_required
@require_http_methods(["POST"])
def mark_all_notifications_read(request):
    """Mark all notifications as read"""
    try:
        Notification.objects.filter(user=request.user, is_read=False).update(is_read=True)
        return JsonResponse({'success': True})
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=500)


# ============= FOLLOWING SYSTEM =============

@login_required
@require_http_methods(["POST"])
def follow_user(request, user_id):
    """Toggle follow/unfollow a user"""
    try:
        user_to_follow = get_object_or_404(User, id=user_id)
        
        if user_to_follow == request.user:
            return JsonResponse({
                'success': False,
                'error': 'You cannot follow yourself'
            }, status=400)
        
        follow, created = UserFollow.objects.get_or_create(
            follower=request.user,
            following=user_to_follow
        )
        
        if not created:
            # Unfollow
            follow.delete()
            return JsonResponse({
                'success': True,
                'following': False,
                'message': f'Unfollowed {user_to_follow.username}'
            })
        else:
            # Notify the followed user
            Notification.objects.create(
                user=user_to_follow,
                notification_type='follow',
               message=f'{request.user.username} started following you',
                link=f'/profile/{request.user.id}/',
                triggered_by=request.user
            )
            
            return JsonResponse({
                'success': True,
                'following': True,
                'message': f'Now following {user_to_follow.username}'
            })
            
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=500)


@require_http_methods(["GET"])
def get_followers(request, user_id):
    """Get list of user's followers"""
    user = get_object_or_404(User, id=user_id)
    
    followers = UserFollow.objects.filter(
        following=user
    ).select_related('follower')[:100]
    
    data = [{
        'id': f.follower.id,
        'username': f.follower.username,
        'followed_at': f.created_at.isoformat()
    } for f in followers]
    
    return JsonResponse({
        'success': True,
        'followers': data,
        'count': len(data)
    })


@require_http_methods(["GET"])
def get_following(request, user_id):
    """Get list of users this user follows"""
    user = get_object_or_404(User, id=user_id)
    
    following = UserFollow.objects.filter(
        follower=user
    ).select_related('following')[:100]
    
    data = [{
        'id': f.following.id,
        'username': f.following.username,
        'followed_at': f.created_at.isoformat()
    } for f in following]
    
    return JsonResponse({
        'success': True,
        'following': data,
        'count': len(data)
    })


@login_required
@require_http_methods(["GET"])
def activity_feed(request):
    """Get activity feed from followed users"""
    # Get users the current user follows
    following_ids = UserFollow.objects.filter(
        follower=request.user
    ).values_list('following_id', flat=True)
    
    # Get recent recipes from followed users
    recent_recipes = UserRecipe.objects.filter(
        user_id__in=following_ids,
        verification_status__in=['approved', 'featured']
    ).select_related('user', 'category').order_by('-created_at')[:20]
    
    activity = [{
        'type': 'recipe_created',
        'user': recipe.user.username,
        'user_id': recipe.user.id,
        'recipe_id': recipe.id,
        'recipe_title': recipe.title,
        'created_at': recipe.created_at.isoformat()
    } for recipe in recent_recipes]
    
    return JsonResponse({
        'success': True,
        'activity': activity
    })


# ============= RECIPE LIKES & SHARING =============

@login_required
@require_http_methods(["POST"])
def like_user_recipe(request, recipe_id):
    """Toggle like on a user recipe"""
    try:
        recipe = get_object_or_404(UserRecipe, id=recipe_id)
        
        like, created = UserRecipeLike.objects.get_or_create(
            user=request.user,
            recipe=recipe
        )
        
        if not created:
            # Unlike
            like.delete()
            recipe.likes_count = max(0, recipe.likes_count - 1)
            recipe.save(update_fields=['likes_count'])
            
            return JsonResponse({
                'success': True,
                'liked': False,
                'likes_count': recipe.likes_count
            })
        else:
            # Like
            recipe.likes_count += 1
            recipe.save(update_fields=['likes_count'])
            
            # Notify recipe owner
            if recipe.user != request.user:
                Notification.objects.create(
                    user=recipe.user,
                    notification_type='recipe_like',
                    message=f'{request.user.username} liked your recipe "{recipe.title}"',
                    link=f'/user-recipe/{recipe.id}/',
                    triggered_by=request.user
                )
            
            return JsonResponse({
                'success': True,
                'liked': True,
                'likes_count': recipe.likes_count
            })
            
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=500)


@login_required
@require_http_methods(["POST"])
def share_recipe(request, recipe_id):
    """Log a recipe share"""
    try:
        data = json.loads(request.body)
        recipe_type = data.get('type', 'user')  # 'user' or 'saved'
        platform = data.get('platform', 'link')
        
        share = RecipeShare.objects.create(
            user=request.user,
            platform=platform
        )
        
        if recipe_type == 'user':
            recipe = get_object_or_404(UserRecipe, id=recipe_id)
            share.user_recipe = recipe
            share.save()
            
            # Update share count
            recipe.shares_count += 1
            recipe.save(update_fields=['shares_count'])
        else:
            recipe = get_object_or_404(SavedRecipe, id=recipe_id)
            share.saved_recipe = recipe
            share.save()
        
        return JsonResponse({
            'success': True,
            'message': 'Share recorded'
        })
        
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=500)


# ============= TRENDING & ANALYTICS =============

@require_http_methods(["GET"])
def trending_recipes(request):
    """Get trending user recipes based on views/likes"""
    # Get recipes from last 7 days, sorted by engagement
    from datetime import timedelta
    from django.utils import timezone
    
    week_ago = timezone.now() - timedelta(days=7)
    
    recipes = UserRecipe.objects.filter(
        verification_status__in=['approved', 'featured'],
        created_at__gte=week_ago
    ).select_related('user', 'category').order_by(
        '-views_count', '-likes_count'
    )[:20]
    
    data = [{
        'id': r.id,
        'title': r.title,
        'user': r.user.username,
        'views': r.views_count,
        'likes': r.likes_count,
        'image_url': r.image_url or (r.image.url if r.image else None)
    } for r in recipes]
    
    return JsonResponse({
        'success': True,
        'recipes': data
    })


@login_required
@require_http_methods(["GET"])
def user_stats(request):
    """Get user's comprehensive statistics"""
    user = request.user
    
    # Recipe stats
    total_recipes = UserRecipe.objects.filter(user=user).count()
    approved_recipes = UserRecipe.objects.filter(
        user=user,
        verification_status__in=['approved', 'featured']
    ).count()
    pending_recipes = UserRecipe.objects.filter(
        user=user,
        verification_status='pending'
    ).count()
    
    # Engagement stats
    total_likes = UserRecipe.objects.filter(user=user).aggregate(
        total=Count('likes')
    )['total'] or 0
    
    total_views = UserRecipe.objects.filter(user=user).aggregate(
        total=Count('id')
    )['total'] or 0
    
    # Social stats
    followers_count = UserFollow.objects.filter(following=user).count()
    following_count = UserFollow.objects.filter(follower=user).count()
    
    # Badges
    badges = Badge.objects.filter(earned_by__user=user).values('name', 'icon', 'description')
    
    return JsonResponse({
        'success': True,
        'stats': {
            'total_recipes': total_recipes,
            'approved_recipes': approved_recipes,
            'pending_recipes': pending_recipes,
            'total_likes_received': total_likes,
            'total_views': total_views,
            'followers': followers_count,
            'following': following_count,
            'badges': list(badges)
        }
    })
