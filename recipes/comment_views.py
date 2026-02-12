"""
Comment System Views - Handle comments, replies, and likes on recipes
"""
from django.shortcuts import get_object_or_404
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_http_methods
import json

from .models import (
    RecipeComment, CommentLike, SavedRecipe, UserRecipe,
    Notification
)


@require_http_methods(["GET"])
def get_comments(request, recipe_id):
    """Get all comments for a recipe (supports both SavedRecipe and UserRecipe)"""
    recipe_type = request.GET.get('type', 'saved')  # 'saved' or 'user'
    
    if recipe_type == 'user':
        recipe = get_object_or_404(UserRecipe, id=recipe_id)
        comments = RecipeComment.objects.filter(
            user_recipe=recipe,
            parent_comment=None,  # Only top-level comments
            is_deleted=False
        ).select_related('user').order_by('-created_at')
    else:
        recipe = get_object_or_404(SavedRecipe, id=recipe_id)
        comments = RecipeComment.objects.filter(
            saved_recipe=recipe,
            parent_comment=None,
            is_deleted=False
        ).select_related('user').order_by('-created_at')
    
    # Build nested comment structure
    comments_data = []
    for comment in comments:
        comments_data.append(build_comment_dict(comment, request.user))
    
    return JsonResponse({
        'success': True,
        'comments': comments_data,
        'total': len(comments_data)
    })


def build_comment_dict(comment, current_user):
    """Recursively build comment dictionary with replies"""
    # Check if current user liked this comment
    user_liked = False
    if current_user.is_authenticated:
        user_liked = CommentLike.objects.filter(
            user=current_user,
            comment=comment
        ).exists()
    
    # Get replies
    replies = RecipeComment.objects.filter(
        parent_comment=comment,
        is_deleted=False
    ).select_related('user').order_by('created_at')
    
    return {
        'id': comment.id,
        'user': {
            'username': comment.user.username,
            'id': comment.user.id
        },
        'content': comment.content,
        'likes_count': comment.likes_count,
        'user_liked': user_liked,
        'is_edited': comment.is_edited,
        'created_at': comment.created_at.isoformat(),
        'replies': [build_comment_dict(reply, current_user) for reply in replies]
    }


@login_required
@require_http_methods(["POST"])
def post_comment(request):
    """Post a new comment or reply"""
    try:
        data = json.loads(request.body)
        
        recipe_type = data.get('recipe_type', 'saved')
        recipe_id = data.get('recipe_id')
        content = data.get('content', '').strip()
        parent_id = data.get('parent_id')
        
        if not content:
            return JsonResponse({
                'success': False,
                'error': 'Comment content is required'
            }, status=400)
        
        # Create comment
        comment = RecipeComment.objects.create(
            user=request.user,
            content=content
        )
        
        # Link to recipe
        if recipe_type == 'user':
            recipe = get_object_or_404(UserRecipe, id=recipe_id)
            comment.user_recipe = recipe
            comment.save()
            
            # Update recipe comment count
            recipe.comments_count += 1
            recipe.save(update_fields=['comments_count'])
        else:
            recipe = get_object_or_404(SavedRecipe, id=recipe_id)
            comment.saved_recipe = recipe
            comment.save()
        
        # Link parent comment if reply
        if parent_id:
            parent_comment = get_object_or_404(RecipeComment, id=parent_id)
            comment.parent_comment = parent_comment
            comment.save()
            
            # Notify parent comment author
            if parent_comment.user != request.user:
                Notification.objects.create(
                    user=parent_comment.user,
                    notification_type='comment_reply',
                    message=f'{request.user.username} replied to your comment',
                    link=f'/recipe/{recipe_id}/',
                    triggered_by=request.user
                )
        else:
            # Notify recipe owner about new comment
            recipe_owner = recipe.user if hasattr(recipe, 'user') else None
            if recipe_owner and recipe_owner != request.user:
                Notification.objects.create(
                    user=recipe_owner,
                    notification_type='comment',
                    message=f'{request.user.username} commented on your recipe',
                    link=f'/recipe/{recipe_id}/',
                    triggered_by=request.user
                )
        
        return JsonResponse({
            'success': True,
            'message': 'Comment posted successfully',
            'comment': build_comment_dict(comment, request.user)
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)


@login_required
@require_http_methods(["POST"])
def like_comment(request, comment_id):
    """Toggle like on a comment"""
    try:
        comment = get_object_or_404(RecipeComment, id=comment_id)
        
        like, created = CommentLike.objects.get_or_create(
            user=request.user,
            comment=comment
        )
        
        if not created:
            # Already liked, so unlike
            like.delete()
            comment.likes_count = max(0, comment.likes_count - 1)
            comment.save(update_fields=['likes_count'])
            
            return JsonResponse({
                'success': True,
                'liked': False,
                'likes_count': comment.likes_count
            })
        else:
            # Newly liked
            comment.likes_count += 1
            comment.save(update_fields=['likes_count'])
            
            # Notify comment author
            if comment.user != request.user:
                Notification.objects.create(
                    user=comment.user,
                    notification_type='comment_like',
                    message=f'{request.user.username} liked your comment',
                    triggered_by=request.user
                )
            
            return JsonResponse({
                'success': True,
                'liked': True,
                'likes_count': comment.likes_count
            })
            
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)


@login_required
@require_http_methods(["POST"])
def delete_comment(request, comment_id):
    """Delete user's own comment (soft delete)"""
    try:
        comment = get_object_or_404(RecipeComment, id=comment_id, user=request.user)
        
        # Soft delete to preserve thread structure
        comment.is_deleted = True
        comment.content = "[Comment deleted by user]"
        comment.save(update_fields=['is_deleted', 'content'])
        
        return JsonResponse({
            'success': True,
            'message': 'Comment deleted successfully'
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)


@login_required
@require_http_methods(["POST"])
def edit_comment(request, comment_id):
    """Edit user's own comment"""
    try:
        comment = get_object_or_404(RecipeComment, id=comment_id, user=request.user)
        data = json.loads(request.body)
        
        new_content = data.get('content', '').strip()
        if not new_content:
            return JsonResponse({
                'success': False,
                'error': 'Comment content is required'
            }, status=400)
        
        comment.content = new_content
        comment.is_edited = True
        comment.save(update_fields=['content', 'is_edited'])
        
        return JsonResponse({
            'success': True,
            'message': 'Comment updated successfully',
            'comment': build_comment_dict(comment, request.user)
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)
