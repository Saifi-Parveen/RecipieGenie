from django.contrib import admin
from django.utils.html import format_html
from .models import (
    RecipeCategory, CuisineType, SavedRecipe, RecipeRating,
    Collection, CollectionRecipe, MealPlan, ShoppingListItem, RecipeNote, RecipeLike,
    
    UserRecipe, RecipeComment, CommentLike, RecipeShare,
    ForumCategory, ForumThread, ForumPost, ForumPostLike,
    Notification, UserFollow, UserRecipeLike, Badge, UserBadge
)
from django.utils import timezone

# Register your models here.

@admin.register(RecipeCategory)
class RecipeCategoryAdmin(admin.ModelAdmin):
    list_display = ['display_name', 'name', 'icon', 'color']
    search_fields = ['display_name', 'name']


@admin.register(CuisineType)
class CuisineTypeAdmin(admin.ModelAdmin):
    list_display = ['display_name', 'name', 'icon']
    search_fields = ['display_name', 'name']


@admin.register(SavedRecipe)
class SavedRecipeAdmin(admin.ModelAdmin):
    list_display = ['title', 'user', 'category', 'cuisine', 'difficulty', 'average_rating', 'total_ratings', 'created_at']
    list_filter = ['category', 'cuisine', 'difficulty', 'source', 'created_at']
    search_fields = ['title', 'description', 'user__username']
    readonly_fields = ['created_at', 'updated_at', 'view_count', 'average_rating', 'total_ratings']
    fieldsets = (
        ('Basic Information', {
            'fields': ('user', 'title', 'description', 'image_url')
        }),
        ('Categorization', {
            'fields': ('category', 'cuisine', 'tags')
        }),
        ('Recipe Details', {
            'fields': ('prep_time', 'cook_time', 'servings', 'difficulty', 'source')
        }),
        ('Nutritional Information', {
            'fields': ('calories', 'protein', 'carbs', 'fat')
        }),
        ('Engagement', {
            'fields': ('average_rating', 'total_ratings', 'view_count', 'is_public')
        }),
        ('Data', {
            'fields': ('recipe_data', 'ingredients_used'),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(RecipeRating)
class RecipeRatingAdmin(admin.ModelAdmin):
    list_display = ['recipe', 'user', 'rating', 'created_at']
    list_filter = ['rating', 'created_at']
    search_fields = ['recipe__title', 'user__username', 'review']
    readonly_fields = ['created_at', 'updated_at']


@admin.register(Collection)
class CollectionAdmin(admin.ModelAdmin):
    list_display = ['name', 'user', 'created_at']
    search_fields = ['name', 'description', 'user__username']
    readonly_fields = ['created_at']


@admin.register(CollectionRecipe)
class CollectionRecipeAdmin(admin.ModelAdmin):
    list_display = ['title', 'collection', 'added_at']
    search_fields = ['title', 'collection__name']
    readonly_fields = ['added_at']


@admin.register(MealPlan)
class MealPlanAdmin(admin.ModelAdmin):
    list_display = ['user', 'date', 'meal_type', 'recipe_title', 'created_at']
    list_filter = ['meal_type', 'date']
    search_fields = ['user__username', 'recipe_title']
    date_hierarchy = 'date'


@admin.register(ShoppingListItem)
class ShoppingListItemAdmin(admin.ModelAdmin):
    list_display = ['ingredient', 'user', 'is_checked', 'created_at']
    list_filter = ['is_checked', 'created_at']
    search_fields = ['ingredient', 'user__username']


@admin.register(RecipeNote)
class RecipeNoteAdmin(admin.ModelAdmin):
    list_display = ['recipe', 'user', 'created_at']
    search_fields = ['recipe__title', 'user__username', 'note']
    readonly_fields = ['created_at', 'updated_at']


@admin.register(RecipeLike)
class RecipeLikeAdmin(admin.ModelAdmin):
    list_display = ['user', 'recipe', 'created_at']
    search_fields = ['user__username', 'recipe__title']
    readonly_fields = ['created_at']


# ============================================================================
# NEW MODEL ADMIN REGISTRATIONS (10 Features)
# ============================================================================


@admin.register(UserRecipe)
class UserRecipeAdmin(admin.ModelAdmin):
    """Admin interface for user-created recipes with verification actions"""
    list_display = ['title', 'user', 'verification_status_badge', 'category', 'cuisine', 'views_count', 'likes_count', 'created_at']
    list_filter = ['verification_status', 'category', 'cuisine', 'difficulty', 'created_at']
    search_fields = ['title', 'description', 'user__username']
    readonly_fields = ['created_at', 'updated_at', 'views_count', 'likes_count', 'comments_count', 'shares_count', 'verified_at']
    actions = ['approve_recipes', 'reject_recipes', 'feature_recipes']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('user', 'title', 'description')
        }),
        ('Recipe Content', {
            'fields': ('ingredients', 'instructions')
        }),
        ('Recipe Details', {
            'fields': ('prep_time', 'cook_time', 'servings', 'difficulty')
        }),
        ('Categorization', {
            'fields': ('category', 'cuisine', 'tags')
        }),
        ('Image', {
            'fields': ('image', 'image_url')
        }),
        ('Verification', {
            'fields': ('verification_status', 'admin_notes', 'verified_by', 'verified_at'),
            'classes': ('wide',)
        }),
        ('Nutritional Info', {
            'fields': ('calories', 'protein', 'carbs', 'fat'),
            'classes': ('collapse',)
        }),
        ('Engagement Metrics', {
            'fields': ('views_count', 'likes_count', 'comments_count', 'shares_count', 'is_public'),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def verification_status_badge(self, obj):
        colors = {
            'pending': 'orange',
            'approved': 'green',
            'rejected': 'red',
            'featured': 'blue',
        }
        return format_html(
            '<span style="background-color: {}; color: white; padding: 3px 10px; border-radius: 3px;">{}</span>',
            colors.get(obj.verification_status, 'gray'),
            obj.get_verification_status_display()
        )
    verification_status_badge.short_description = 'Status'
    
    def approve_recipes(self, request, queryset):
        count = queryset.update(
            verification_status='approved',
            verified_by=request.user,
            verified_at=timezone.now()
        )
        self.message_user(request, f'{count} recipe(s) approved.')
    approve_recipes.short_description = 'Approve selected recipes'
    
    def reject_recipes(self, request, queryset):
        count = queryset.update(
            verification_status='rejected',
            verified_by=request.user,
            verified_at=timezone.now()
        )
        self.message_user(request, f'{count} recipe(s) rejected.')
    reject_recipes.short_description = 'Reject selected recipes'
    
    def feature_recipes(self, request, queryset):
        count = queryset.update(
            verification_status='featured',
            verified_by=request.user,
            verified_at=timezone.now()
        )
        self.message_user(request, f'{count} recipe(s) featured.')
    feature_recipes.short_description = 'Feature selected recipes'


@admin.register(RecipeComment)
class RecipeCommentAdmin(admin.ModelAdmin):
    list_display = ['user', 'get_recipe_title', 'is_reply', 'likes_count', 'is_deleted', 'created_at']
    list_filter = ['is_deleted', 'is_edited', 'created_at']
    search_fields = ['content', 'user__username']
    readonly_fields = ['created_at', 'updated_at', 'likes_count']
    
    def get_recipe_title(self, obj):
        if obj.saved_recipe:
            return f"SavedRecipe: {obj.saved_recipe.title}"
        elif obj.user_recipe:
            return f"UserRecipe: {obj.user_recipe.title}"
        return "N/A"
    get_recipe_title.short_description = 'Recipe'
    
    def is_reply(self, obj):
        return obj.parent_comment is not None
    is_reply.boolean = True


@admin.register(CommentLike)
class CommentLikeAdmin(admin.ModelAdmin):
    list_display = ['user', 'comment', 'created_at']
    search_fields = ['user__username']
    readonly_fields = ['created_at']


@admin.register(RecipeShare)
class RecipeShareAdmin(admin.ModelAdmin):
    list_display = ['user', 'get_recipe_title', 'platform', 'created_at']
    list_filter = ['platform', 'created_at']
    search_fields = ['user__username']
    readonly_fields = ['created_at']
    
    def get_recipe_title(self, obj):
        if obj.saved_recipe:
            return obj.saved_recipe.title
        elif obj.user_recipe:
            return obj.user_recipe.title
        return "N/A"
    get_recipe_title.short_description = 'Recipe'


# Forum Admin
@admin.register(ForumCategory)
class ForumCategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'icon', 'threads_count', 'posts_count', 'is_active', 'order']
    list_editable = ['order', 'is_active']
    search_fields = ['name', 'description']


@admin.register(ForumThread)
class ForumThreadAdmin(admin.ModelAdmin):
    list_display = ['title', 'category', 'user', 'replies_count', 'views_count', 'is_pinned', 'is_locked', 'created_at']
    list_filter = ['category', 'is_pinned', 'is_locked', 'created_at']
    list_editable = ['is_pinned', 'is_locked']
    search_fields = ['title', 'content', 'user__username']
    readonly_fields = ['views_count', 'replies_count', 'created_at', 'updated_at', 'last_post_at']


@admin.register(ForumPost)
class ForumPostAdmin(admin.ModelAdmin):
    list_display = ['thread', 'user', 'likes_count', 'is_deleted', 'created_at']
    list_filter = ['is_deleted', 'is_edited', 'created_at']
    search_fields = ['content', 'user__username', 'thread__title']
    readonly_fields = ['likes_count', 'created_at', 'updated_at']


@admin.register(ForumPostLike)
class ForumPostLikeAdmin(admin.ModelAdmin):
    list_display = ['user', 'post', 'created_at']
    search_fields = ['user__username']
    readonly_fields = ['created_at']


# Notification Admin
@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ['user', 'notification_type', 'is_read', 'created_at']
    list_filter = ['notification_type', 'is_read', 'created_at']
    search_fields = ['user__username', 'message']
    readonly_fields = ['created_at']
    list_editable = ['is_read']


# Social Features Admin
@admin.register(UserFollow)
class UserFollowAdmin(admin.ModelAdmin):
    list_display = ['follower', 'following', 'created_at']
    search_fields = ['follower__username', 'following__username']
    readonly_fields = ['created_at']


@admin.register(UserRecipeLike)
class UserRecipeLikeAdmin(admin.ModelAdmin):
    list_display = ['user', 'recipe', 'created_at']
    search_fields = ['user__username', 'recipe__title']
    readonly_fields = ['created_at']


# Badge System Admin
@admin.register(Badge)
class BadgeAdmin(admin.ModelAdmin):
    list_display = ['name', 'icon', 'order', 'is_active', 'created_at']
    list_editable = ['order', 'is_active']
    search_fields = ['name', 'description']
    readonly_fields = ['created_at']


@admin.register(UserBadge)
class UserBadgeAdmin(admin.ModelAdmin):
    list_display = ['user', 'badge', 'earned_at']
    list_filter = ['badge', 'earned_at']
    search_fields = ['user__username', 'badge__name']
    readonly_fields = ['earned_at']
