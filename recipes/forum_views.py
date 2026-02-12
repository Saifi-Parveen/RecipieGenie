"""
Forum Views - Discussion board functionality
"""
from django.shortcuts import render, get_object_or_404, redirect
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_http_methods
from django.core.paginator import Paginator
from django.db.models import F
import json

from .models import (
    ForumCategory, ForumThread, ForumPost, ForumPostLike, Notification
)


@require_http_methods(["GET"])
def forum_index(request):
    """Forum homepage showing all categories"""
    categories = ForumCategory.objects.filter(is_active=True).order_by('order', 'name')
    
    # Get recent threads across all categories
    recent_threads = ForumThread.objects.select_related(
        'category', 'user', 'last_post_by'
    ).order_by('-last_post_at')[:10]
    
    return render(request, 'forum.html', {
        'categories': categories,
        'recent_threads': recent_threads
    })


@require_http_methods(["GET"])
def category_threads(request, category_id):
    """View all threads in a category"""
    category = get_object_or_404(ForumCategory, id=category_id, is_active=True)
    
    threads = ForumThread.objects.filter(
        category=category
    ).select_related('user', 'last_post_by').order_by('-is_pinned', '-last_post_at')
    
    # Pagination
    paginator = Paginator(threads, 20)
    page_number = request.GET.get('page', 1)
    page_obj = paginator.get_page(page_number)
    
    return render(request, 'forum_category.html', {
        'category': category,
        'threads': page_obj
    })


@require_http_methods(["GET"])
def thread_detail(request, thread_id):
    """View a forum thread with all posts"""
    thread = get_object_or_404(
        ForumThread.objects.select_related('category', 'user'),
        id=thread_id
    )
    
    # Increment view count
    thread.views_count = F('views_count') + 1
    thread.save(update_fields=['views_count'])
    thread.refresh_from_db()  # Reload to get actual value
    
    # Get all posts
    posts = ForumPost.objects.filter(
        thread=thread,
        is_deleted=False
    ).select_related('user').order_by('created_at')
    
    # Pagination
    paginator = Paginator(posts, 20)
    page_number = request.GET.get('page', 1)
    page_obj = paginator.get_page(page_number)
    
    # Check if user liked posts (for display)
    user_liked_posts = set()
    if request.user.is_authenticated:
        user_liked_posts = set(
            ForumPostLike.objects.filter(
                user=request.user,
                post__in=page_obj
            ).values_list('post_id', flat=True)
        )
    
    return render(request, 'forum_thread.html', {
        'thread': thread,
        'posts': page_obj,
        'user_liked_posts': user_liked_posts
    })


@login_required
@require_http_methods(["GET", "POST"])
def create_thread(request, category_id):
    """Create a new thread in a category"""
    category = get_object_or_404(ForumCategory, id=category_id, is_active=True)
    
    if request.method == 'GET':
        return render(request, 'forum_create_thread.html', {
            'category': category
        })
    
    elif request.method == 'POST':
        try:
            if request.content_type == 'application/json':
                data = json.loads(request.body)
            else:
                data = request.POST
            
            title = data.get('title', '').strip()
            content = data.get('content', '').strip()
            
            if not title or not content:
                return JsonResponse({
                    'success': False,
                    'error': 'Title and content are required'
                }, status=400)
            
            # Create thread
            thread = ForumThread.objects.create(
                category=category,
                user=request.user,
                title=title,
                content=content
            )
            
            # Update category counts
            category.threads_count = F('threads_count') + 1
            category.save(update_fields=['threads_count'])
            
            if request.content_type == 'application/json':
                return JsonResponse({
                    'success': True,
                    'message': 'Thread created successfully',
                    'thread_id': thread.id
                })
            else:
                return redirect('thread_detail', thread_id=thread.id)
            
        except Exception as e:
            if request.content_type == 'application/json':
                return JsonResponse({
                    'success': False,
                    'error': str(e)
                }, status=500)
            else:
                return render(request, 'forum_create_thread.html', {
                    'category': category,
                    'error': str(e)
                })


@login_required
@require_http_methods(["POST"])
def post_reply(request, thread_id):
    """Post a reply to a thread"""
    try:
        thread = get_object_or_404(ForumThread, id=thread_id)
        
        if thread.is_locked and not request.user.is_staff:
            return JsonResponse({
                'success': False,
                'error': 'This thread is locked'
            }, status=403)
        
        if request.content_type == 'application/json':
            data = json.loads(request.body)
        else:
            data = request.POST
        
        content = data.get('content', '').strip()
        
        if not content:
            return JsonResponse({
                'success': False,
                'error': 'Content is required'
            }, status=400)
        
        # Create post
        post = ForumPost.objects.create(
            thread=thread,
            user=request.user,
            content=content
        )
        
        # Update thread
        thread.replies_count = F('replies_count') + 1
        thread.last_post_at = post.created_at
        thread.last_post_by = request.user
        thread.save(update_fields=['replies_count', 'last_post_at', 'last_post_by'])
        
        # Update category counts
        thread.category.posts_count = F('posts_count') + 1
        thread.category.save(update_fields=['posts_count'])
        
        # Notify thread author
        if thread.user != request.user:
            Notification.objects.create(
                user=thread.user,
                notification_type='forum_reply',
                message=f'{request.user.username} replied to your thread "{thread.title}"',
                link=f'/forum/thread/{thread.id}/',
                triggered_by=request.user
            )
        
        return JsonResponse({
            'success': True,
            'message': 'Reply posted successfully',
            'post_id': post.id
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)


@login_required
@require_http_methods(["POST"])
def like_post(request, post_id):
    """Toggle like on a forum post"""
    try:
        post = get_object_or_404(ForumPost, id=post_id)
        
        like, created = ForumPostLike.objects.get_or_create(
            user=request.user,
            post=post
        )
        
        if not created:
            # Unlike
            like.delete()
            post.likes_count = F('likes_count') - 1
            post.save(update_fields=['likes_count'])
            post.refresh_from_db()
            
            return JsonResponse({
                'success': True,
                'liked': False,
                'likes_count': post.likes_count
            })
        else:
            # Like
            post.likes_count = F('likes_count') + 1
            post.save(update_fields=['likes_count'])
            post.refresh_from_db()
            
            return JsonResponse({
                'success': True,
                'liked': True,
                'likes_count': post.likes_count
            })
            
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)


@require_http_methods(["GET"])
def search_forum(request):
    """Search forum threads and posts"""
    query = request.GET.get('q', '').strip()
    
    if not query:
        return redirect('forum_index')
    
    # Search threads
    threads = ForumThread.objects.filter(
        title__icontains=query
    ).select_related('category', 'user')[:20]
    
    return render(request, 'forum_search.html', {
        'query': query,
        'threads': threads
    })
@login_required
@require_http_methods(["GET", "POST"])
def edit_thread(request, thread_id):
    """Edit an existing forum thread"""
    thread = get_object_or_404(ForumThread, id=thread_id)
    
    # Check permissions
    if thread.user != request.user and not request.user.is_staff:
        return JsonResponse({'success': False, 'error': 'Unauthorized'}, status=403)
        
    if request.method == 'GET':
        return render(request, 'forum_create_thread.html', {
            'thread': thread,
            'category': thread.category,
            'is_edit': True
        })
        
    elif request.method == 'POST':
        try:
            if request.content_type == 'application/json':
                data = json.loads(request.body)
            else:
                data = request.POST
                
            title = data.get('title', '').strip()
            content = data.get('content', '').strip()
            
            if not title or not content:
                return JsonResponse({'success': False, 'error': 'Title and content are required'}, status=400)
                
            thread.title = title
            thread.content = content
            thread.save(update_fields=['title', 'content', 'updated_at'])
            
            if request.content_type == 'application/json':
                return JsonResponse({'success': True, 'message': 'Thread updated'})
            return redirect('thread_detail', thread_id=thread.id)
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)}, status=500)

@login_required
@require_http_methods(["POST"])
def delete_thread(request, thread_id):
    """Delete a forum thread"""
    thread = get_object_or_404(ForumThread, id=thread_id)
    
    if thread.user != request.user and not request.user.is_staff:
        return JsonResponse({'success': False, 'error': 'Unauthorized'}, status=403)
    
    category = thread.category
    thread.delete()
    
    # Update category count
    category.threads_count = max(0, F('threads_count') - 1)
    category.save(update_fields=['threads_count'])
    
    return JsonResponse({'success': True, 'message': 'Thread deleted'})

@login_required
@require_http_methods(["POST"])
def edit_post(request, post_id):
    """Edit a forum post (reply)"""
    post = get_object_or_404(ForumPost, id=post_id)
    
    if post.user != request.user and not request.user.is_staff:
        return JsonResponse({'success': False, 'error': 'Unauthorized'}, status=403)
        
    try:
        data = json.loads(request.body)
        content = data.get('content', '').strip()
        
        if not content:
            return JsonResponse({'success': False, 'error': 'Content required'}, status=400)
            
        post.content = content
        post.is_edited = True
        post.save(update_fields=['content', 'is_edited', 'updated_at'])
        
        return JsonResponse({'success': True, 'message': 'Post updated'})
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=500)

@login_required
@require_http_methods(["POST"])
def delete_post(request, post_id):
    """Soft delete a forum post"""
    post = get_object_or_404(ForumPost, id=post_id)
    
    if post.user != request.user and not request.user.is_staff:
        return JsonResponse({'success': False, 'error': 'Unauthorized'}, status=403)
    
    post.is_deleted = True
    post.save(update_fields=['is_deleted'])
    
    # Update thread count
    thread = post.thread
    thread.replies_count = max(0, F('replies_count') - 1)
    thread.save(update_fields=['replies_count'])
    
    return JsonResponse({'success': True, 'message': 'Post deleted'})
