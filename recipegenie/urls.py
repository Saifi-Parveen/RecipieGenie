"""
URL configuration for recipegenie project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))\\n"""
from django.contrib import admin
from django.urls import path
from django.conf import settings
from django.conf.urls.static import static

from recipes import views
from recipes import enhanced_views
# New feature views
from recipes import user_recipe_views
from recipes import comment_views
from recipes import forum_views
from recipes import admin_moderation_views
from recipes import social_views

urlpatterns = [
    # Admin
    path('admin/', admin.site.urls),
    
    # Main pages
    path('', views.index, name='index'),
    path('profile/', views.profile_view, name='profile'),
    
    # ========== ORIGINAL RECIPE API ==========
    path('api/recipes/', views.get_recipes, name='get_recipes'),
    path('recipes/get/', views.get_recipes, name='get_recipes_alias'),
    path('ai_recipe/', views.ai_recipe, name='ai_recipe'),
    path('recipes/save/', views.save_recipe, name='save_recipe'),
    path('save_recipe/', views.save_recipe, name='save_recipe_alias'),
    path('recipes/delete/<int:recipe_id>/', views.delete_saved_recipe, name='delete_recipe'),
    
    # Authentication
    path('register/', views.register_view, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    
    # ========== ENHANCED FEATURES (EXISTING) ==========
    path('api/categories/', enhanced_views.get_categories, name='get_categories'),
    path('api/cuisines/', enhanced_views.get_cuisines, name='get_cuisines'),
    path('api/recipes/<int:recipe_id>/rate/', enhanced_views.rate_recipe, name='rate_recipe'),
    path('api/recipes/<int:recipe_id>/ratings/', enhanced_views.get_recipe_ratings, name='get_recipe_ratings'),
    path('api/collections/', enhanced_views.recipe_collections, name='recipe_collections'),
    path('api/collections/<int:collection_id>/add/<int:recipe_id>/', enhanced_views.add_to_collection, name='add_to_collection'),
    path('api/collections/<int:collection_id>/recipes/', enhanced_views.get_collection_recipes, name='get_collection_recipes'),
    path('api/saved-recipes/<int:recipe_id>/', enhanced_views.get_saved_recipe_detail, name='get_saved_recipe_detail'),
    path('api/meal-planner/', enhanced_views.meal_planner, name='meal_planner'),
    path('api/shopping-list/', enhanced_views.shopping_list, name='shopping_list'),
    path('api/shopping-list/<int:item_id>/toggle/', enhanced_views.toggle_shopping_item, name='toggle_shopping_item'),
    path('api/recipes/<int:recipe_id>/like/', enhanced_views.like_recipe, name='like_recipe'),
    path('api/recipes/filter/', enhanced_views.filter_recipes, name='filter_recipes'),
    path('api/user/stats/', enhanced_views.user_stats, name='user_stats'),
    
    # ========== USER-CREATED RECIPES (Feature 1) ==========
    path('create-recipe/', user_recipe_views.create_user_recipe, name='create_user_recipe'),
    path('community/', user_recipe_views.browse_community_recipes, name='community_recipes'),
    path('user-recipe/<int:recipe_id>/', user_recipe_views.user_recipe_detail, name='user_recipe_detail'),
    path('user-recipe/<int:recipe_id>/edit/', user_recipe_views.edit_user_recipe, name='edit_user_recipe'),
    path('user-recipe/<int:recipe_id>/delete/', user_recipe_views.delete_user_recipe, name='delete_user_recipe'),
    
    # ========== COMMENTS SYSTEM (Features 2-3) ==========
    path('api/comments/<int:recipe_id>/', comment_views.get_comments, name='get_comments'),
    path('api/comment/post/', comment_views.post_comment, name='post_comment'),
    path('api/comment/<int:comment_id>/like/', comment_views.like_comment, name='like_comment'),
    path('api/comment/<int:comment_id>/delete/', comment_views.delete_comment, name='delete_comment'),
    path('api/comment/<int:comment_id>/edit/', comment_views.edit_comment, name='edit_comment'),
    
    # ========== FORUM SYSTEM (Feature 4) ==========
    path('forum/', forum_views.forum_index, name='forum_index'),
    path('forum/category/<int:category_id>/', forum_views.category_threads, name='category_threads'),
    path('forum/thread/<int:thread_id>/', forum_views.thread_detail, name='thread_detail'),
    path('forum/category/<int:category_id>/create/', forum_views.create_thread, name='create_thread'),
    path('forum/thread/<int:thread_id>/reply/', forum_views.post_reply, name='post_reply'),
    path('forum/post/<int:post_id>/like/', forum_views.like_post, name='like_forum_post'),
    path('forum/thread/<int:thread_id>/edit/', forum_views.edit_thread, name='edit_thread'),
    path('forum/thread/<int:thread_id>/delete/', forum_views.delete_thread, name='delete_thread'),
    path('forum/post/<int:post_id>/edit/', forum_views.edit_post, name='edit_forum_post'),
    path('forum/post/<int:post_id>/delete/', forum_views.delete_post, name='delete_forum_post'),
    path('forum/search/', forum_views.search_forum, name='search_forum'),
    
    # ========== ADMIN MODERATION (Feature 5) ==========
    path('moderation/', admin_moderation_views.moderation_dashboard, name='moderation_dashboard'),
    path('moderation/recipe/<int:recipe_id>/approve/', admin_moderation_views.approve_recipe, name='approve_recipe'),
    path('moderation/recipe/<int:recipe_id>/reject/', admin_moderation_views.reject_recipe, name='reject_recipe'),
    path('moderation/recipe/<int:recipe_id>/feature/', admin_moderation_views.feature_recipe, name='feature_recipe'),
    
    # ========== NOTIFICATIONS (Feature 7) ==========
    path('api/notifications/', social_views.get_notifications, name='get_notifications'),
    path('api/notifications/<int:notif_id>/read/', social_views.mark_notification_read, name='mark_notification_read'),
    path('api/notifications/mark-all-read/', social_views.mark_all_notifications_read, name='mark_all_notifications_read'),
    
    # ========== SOCIAL FEATURES (Features 8-9) ==========
    path('api/user/<int:user_id>/follow/', social_views.follow_user, name='follow_user'),
    path('api/user/<int:user_id>/followers/', social_views.get_followers, name='get_followers'),
    path('api/user/<int:user_id>/following/', social_views.get_following, name='get_following'),
    path('api/feed/', social_views.activity_feed, name='activity_feed'),
    
    # Recipe Likes & Sharing
    path('api/user-recipe/<int:recipe_id>/like/', social_views.like_user_recipe, name='like_user_recipe'),
    path('api/recipe/<int:recipe_id>/share/', social_views.share_recipe, name='share_recipe'),
    
    # Trending & Analytics
    path('api/trending/', social_views.trending_recipes, name='trending_recipes'),
    path('api/my-stats/', social_views.user_stats, name='my_user_stats'),
]

# Media files (uploaded images) - only in development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
