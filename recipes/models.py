from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone
import json

# Create your models here.

class RecipeCategory(models.Model):
    """Model for recipe diet categories (Veg/Non-Veg/Vegan etc.)"""
    DIET_CHOICES = [
        ('veg', 'Vegetarian'),
        ('non_veg', 'Non-Vegetarian'),
        ('vegan', 'Vegan'),
        ('pescatarian', 'Pescatarian'),
        ('keto', 'Keto'),
        ('paleo', 'Paleo'),
    ]
    name = models.CharField(max_length=50, choices=DIET_CHOICES, unique=True)
    display_name = models.CharField(max_length=100)
    icon = models.CharField(max_length=50, default='🍽️')  # Emoji or icon class
    color = models.CharField(max_length=20, default='#667eea')  # Hex color
    description = models.TextField(blank=True)
    
    class Meta:
        verbose_name_plural = 'Recipe Categories'
        ordering = ['name']
    
    def __str__(self):
        return self.display_name


class CuisineType(models.Model):
    """Model for different cuisine types"""
    CUISINE_CHOICES = [
        ('indian', 'Indian'),
        ('chinese', 'Chinese'),
        ('italian', 'Italian'),
        ('mexican', 'Mexican'),
        ('thai', 'Thai'),
        ('japanese', 'Japanese'),
        ('american', 'American'),
        ('mediterranean', 'Mediterranean'),
        ('french', 'French'),
        ('korean', 'Korean'),
        ('middle_eastern', 'Middle Eastern'),
        ('greek', 'Greek'),
        ('spanish', 'Spanish'),
        ('vietnamese', 'Vietnamese'),
        ('other', 'Other'),
    ]
    name = models.CharField(max_length=50, choices=CUISINE_CHOICES, unique=True)
    display_name = models.CharField(max_length=100)
    icon = models.CharField(max_length=50, default='🌍')  # Flag or icon
    description = models.TextField(blank=True)
    
    class Meta:
        ordering = ['display_name']
    
    def __str__(self):
        return self.display_name


class SavedRecipe(models.Model):
    """Enhanced model to store recipes saved by users"""
    DIFFICULTY_CHOICES = [
        ('easy', 'Easy'),
        ('medium', 'Medium'),
        ('hard', 'Hard'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='saved_recipes')
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    recipe_data = models.JSONField()  # Stores the full recipe data
    ingredients_used = models.JSONField(default=list)  # List of ingredients used
    
    # Categorization
    category = models.ForeignKey(RecipeCategory, on_delete=models.SET_NULL, null=True, blank=True, related_name='recipes')
    cuisine = models.ForeignKey(CuisineType, on_delete=models.SET_NULL, null=True, blank=True, related_name='recipes')
    
    # Recipe details
    prep_time = models.IntegerField(null=True, blank=True, help_text='Preparation time in minutes')
    cook_time = models.IntegerField(null=True, blank=True, help_text='Cooking time in minutes')
    servings = models.IntegerField(default=4, validators=[MinValueValidator(1)])
    difficulty = models.CharField(max_length=20, choices=DIFFICULTY_CHOICES, default='medium')
    
    # Nutritional information
    calories = models.IntegerField(null=True, blank=True)
    protein = models.IntegerField(null=True, blank=True, help_text='Protein in grams')
    carbs = models.IntegerField(null=True, blank=True, help_text='Carbohydrates in grams')
    fat = models.IntegerField(null=True, blank=True, help_text='Fat in grams')
    
    # Engagement metrics
    average_rating = models.FloatField(default=0.0, validators=[MinValueValidator(0.0), MaxValueValidator(5.0)])
    total_ratings = models.IntegerField(default=0)
    view_count = models.IntegerField(default=0)
    
    # Additional fields
    source = models.CharField(max_length=50, choices=[
        ('spoonacular', 'Spoonacular'),
        ('ai_generated', 'AI Generated'),
    ], default='spoonacular')
    is_public = models.BooleanField(default=True, help_text='Make this recipe visible to others')
    tags = models.JSONField(default=list, blank=True)  # Additional tags
    image_url = models.URLField(max_length=500, blank=True, null=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        unique_together = ['user', 'title', 'source']  # Prevent duplicate saves
        indexes = [
            models.Index(fields=['-created_at']),
            models.Index(fields=['category', 'cuisine']),
            models.Index(fields=['-average_rating']),
        ]
    
    def __str__(self):
        return f"{self.title} - {self.user.username}"
    
    @property
    def total_time(self):
        """Calculate total cooking time"""
        prep = self.prep_time or 0
        cook = self.cook_time or 0
        return prep + cook


class RecipeRating(models.Model):
    """Model for recipe ratings and reviews"""
    recipe = models.ForeignKey(SavedRecipe, on_delete=models.CASCADE, related_name='ratings')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='recipe_ratings')
    rating = models.IntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])
    review = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        unique_together = ['recipe', 'user']  # One rating per user per recipe
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.user.username} rated {self.recipe.title} - {self.rating}★"





class RecipeNote(models.Model):
    """Model for personal recipe notes and modifications"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='recipe_notes')
    recipe = models.ForeignKey(SavedRecipe, on_delete=models.CASCADE, related_name='notes')
    note = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Note for {self.recipe.title} by {self.user.username}"


class RecipeLike(models.Model):
    """Model for quick recipe likes/favorites"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='recipe_likes')
    recipe = models.ForeignKey(SavedRecipe, on_delete=models.CASCADE, related_name='likes')
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['user', 'recipe']
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.user.username} likes {self.recipe.title}"


class ShoppingListItem(models.Model):
    """Model for user's shopping list"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='shopping_list')
    ingredient = models.CharField(max_length=200)
    is_checked = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
        
    def __str__(self):
        return f"{self.ingredient} ({self.user.username})"


class MealPlan(models.Model):
    """Model for weekly meal planning"""
    MEAL_TYPES = [
        ('breakfast', 'Breakfast'),
        ('lunch', 'Lunch'),
        ('dinner', 'Dinner'),
        ('snack', 'Snack'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='meal_plans')
    date = models.DateField(default=timezone.now)
    meal_type = models.CharField(max_length=20, choices=MEAL_TYPES)
    recipe_id = models.IntegerField(help_text="Spoonacular Recipe ID", default=0)
    recipe_title = models.CharField(max_length=200, default="Unknown")
    recipe_image = models.URLField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['date', 'meal_type']
        
    def __str__(self):
        return f"{self.user.username} - {self.date} - {self.meal_type}"


class Collection(models.Model):
    """Model for user recipe collections (folders)"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='collections')
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    cover_image = models.URLField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['name']
        unique_together = ['user', 'name']
        
    def __str__(self):
        return f"{self.name} ({self.user.username})"


class CollectionRecipe(models.Model):
    """Link between Collection and Recipe"""
    collection = models.ForeignKey(Collection, on_delete=models.CASCADE, related_name='recipes')
    recipe_id = models.IntegerField(help_text="Spoonacular Recipe ID", default=0)
    title = models.CharField(max_length=200, default="Unknown")
    image = models.URLField(blank=True, null=True)
    added_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-added_at']
        unique_together = ['collection', 'recipe_id']
        
    def __str__(self):
        return f"{self.title} in {self.collection.name}"


# ============================================================================
# NEW MODELS FOR COMMUNITY FEATURES (10 Features Enhancement)
# ============================================================================


class UserRecipe(models.Model):
    """User-created recipes with admin verification system"""
    VERIFICATION_STATUS = [
        ('pending', 'Pending Review'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
        ('featured', 'Featured'),
    ]
    
    DIFFICULTY_CHOICES = [
        ('easy', 'Easy'),
        ('medium', 'Medium'),
        ('hard', 'Hard'),
    ]
    
    # Core fields
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_recipes')
    title = models.CharField(max_length=200)
    description = models.TextField()
    
    # Recipe content (stored as JSON for flexibility)
    ingredients = models.JSONField(help_text='List of {name, amount, unit}')
    instructions = models.JSONField(help_text='List of step strings')
    
    # Recipe metadata
    prep_time = models.IntegerField(null=True, blank=True, help_text='Preparation time in minutes')
    cook_time = models.IntegerField(null=True, blank=True, help_text='Cooking time in minutes')
    servings = models.IntegerField(default=4, validators=[MinValueValidator(1)])
    difficulty = models.CharField(max_length=20, choices=DIFFICULTY_CHOICES, default='medium')
    
    # Categorization
    category = models.ForeignKey(RecipeCategory, on_delete=models.SET_NULL, null=True, blank=True, related_name='user_recipes')
    cuisine = models.ForeignKey(CuisineType, on_delete=models.SET_NULL, null=True, blank=True, related_name='user_recipes')
    
    # Image
    image = models.ImageField(upload_to='user_recipes/', blank=True, null=True)
    image_url = models.URLField(max_length=500, blank=True, null=True, help_text='External image URL if no upload')
    
    # Verification and moderation
    verification_status = models.CharField(max_length=20, choices=VERIFICATION_STATUS, default='pending')
    admin_notes = models.TextField(blank=True, help_text='Admin feedback for rejection or notes')
    verified_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='verified_recipes')
    verified_at = models.DateTimeField(null=True, blank=True)
    
    # Engagement metrics
    views_count = models.IntegerField(default=0)
    likes_count = models.IntegerField(default=0)
    comments_count = models.IntegerField(default=0)
    shares_count = models.IntegerField(default=0)
    
    # Privacy
    is_public = models.BooleanField(default=True, help_text='User can keep as private draft')
    
    # Nutritional info (optional)
    calories = models.IntegerField(null=True, blank=True)
    protein = models.IntegerField(null=True, blank=True, help_text='Grams')
    carbs = models.IntegerField(null=True, blank=True, help_text='Grams')
    fat = models.IntegerField(null=True, blank=True, help_text='Grams')
    
    # Tags for additional categorization
    tags = models.JSONField(default=list, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['-created_at']),
            models.Index(fields=['verification_status']),
            models.Index(fields=['-views_count']),
        ]
    
    def __str__(self):
        return f"{self.title} by {self.user.username} ({self.verification_status})"
    
    @property
    def total_time(self):
        """Calculate total cooking time"""
        prep = self.prep_time or 0
        cook = self.cook_time or 0
        return prep + cook
    
    @property
    def is_verified(self):
        """Check if recipe is approved or featured"""
        return self.verification_status in ['approved', 'featured']


class RecipeComment(models.Model):
    """Comments system supporting both SavedRecipe and UserRecipe with nested replies"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='comments')
    
    # Polymorphic relation (comment can be on either recipe type)
    saved_recipe = models.ForeignKey(SavedRecipe, on_delete=models.CASCADE, null=True, blank=True, related_name='comments')
    user_recipe = models.ForeignKey(UserRecipe, on_delete=models.CASCADE, null=True, blank=True, related_name='comments')
    
    # Nested comments (replies)
    parent_comment = models.ForeignKey('self', on_delete=models.CASCADE, null=True, blank=True, related_name='replies')
    
    content = models.TextField()
    likes_count = models.IntegerField(default=0)
    
    # Moderation
    is_edited = models.BooleanField(default=False)
    is_deleted = models.BooleanField(default=False)  # Soft delete to preserve thread structure
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['saved_recipe', '-created_at']),
            models.Index(fields=['user_recipe', '-created_at']),
        ]
    
    def __str__(self):
        recipe_title = self.saved_recipe.title if self.saved_recipe else self.user_recipe.title
        return f"Comment by {self.user.username} on {recipe_title}"


class CommentLike(models.Model):
    """Track who liked which comments"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='comment_likes')
    comment = models.ForeignKey(RecipeComment, on_delete=models.CASCADE, related_name='likes')
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['user', 'comment']
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.user.username} liked comment {self.comment.id}"


class RecipeShare(models.Model):
    """Track recipe shares across platforms"""
    PLATFORM_CHOICES = [
        ('facebook', 'Facebook'),
        ('twitter', 'Twitter'),
        ('whatsapp', 'WhatsApp'),
        ('email', 'Email'),
        ('link', 'Copy Link'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='shares')
    
    # Polymorphic relation
    saved_recipe = models.ForeignKey(SavedRecipe, on_delete=models.CASCADE, null=True, blank=True, related_name='shares')
    user_recipe = models.ForeignKey(UserRecipe, on_delete=models.CASCADE, null=True, blank=True, related_name='shares')
    
    platform = models.CharField(max_length=20, choices=PLATFORM_CHOICES)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        recipe_title = self.saved_recipe.title if self.saved_recipe else self.user_recipe.title
        return f"{self.user.username} shared {recipe_title} on {self.platform}"


# ============================================================================
# FORUM/DISCUSSION SYSTEM
# ============================================================================


class ForumCategory(models.Model):
    """Forum categories for organizing discussions"""
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    icon = models.CharField(max_length=50, default='💬')
    color = models.CharField(max_length=20, default='#667eea')
    order = models.IntegerField(default=0, help_text='Display order (lower first)')
    
    threads_count = models.IntegerField(default=0)
    posts_count = models.IntegerField(default=0)
    
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name_plural = 'Forum Categories'
        ordering = ['order', 'name']
    
    def __str__(self):
        return self.name


class ForumThread(models.Model):
    """Discussion threads within forum categories"""
    category = models.ForeignKey(ForumCategory, on_delete=models.CASCADE, related_name='threads')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='forum_threads')
    
    title = models.CharField(max_length=200)
    content = models.TextField()
    
    # Thread metadata
    is_pinned = models.BooleanField(default=False)
    is_locked = models.BooleanField(default=False)
    
    # Engagement metrics
    views_count = models.IntegerField(default=0)
    replies_count = models.IntegerField(default=0)
    
    # Last activity tracking
    last_post_at = models.DateTimeField(auto_now_add=True)
    last_post_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='last_forum_posts')
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-is_pinned', '-last_post_at']
        indexes = [
            models.Index(fields=['category', '-last_post_at']),
        ]
    
    def __str__(self):
        return self.title


class ForumPost(models.Model):
    """Posts/replies within forum threads"""
    thread = models.ForeignKey(ForumThread, on_delete=models.CASCADE, related_name='posts')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='forum_posts')
    
    content = models.TextField()
    likes_count = models.IntegerField(default=0)
    
    # Moderation
    is_edited = models.BooleanField(default=False)
    is_deleted = models.BooleanField(default=False)  # Soft delete
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['created_at']  # Chronological order in thread
        indexes = [
            models.Index(fields=['thread', 'created_at']),
        ]
    
    def __str__(self):
        return f"Post by {self.user.username} in {self.thread.title}"


class ForumPostLike(models.Model):
    """Track who liked which forum posts"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='forum_post_likes')
    post = models.ForeignKey(ForumPost, on_delete=models.CASCADE, related_name='likes')
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['user', 'post']
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.user.username} liked post {self.post.id}"


# ============================================================================
# NOTIFICATION SYSTEM
# ============================================================================


class Notification(models.Model):
    """User notification system for various activity types"""
    TYPE_CHOICES = [
        ('recipe_approved', 'Recipe Approved'),
        ('recipe_rejected', 'Recipe Rejected'),
        ('recipe_featured', 'Recipe Featured'),
        ('comment', 'New Comment'),
        ('comment_reply', 'Comment Reply'),
        ('comment_like', 'Comment Liked'),
        ('recipe_like', 'Recipe Liked'),
        ('follow', 'New Follower'),
        ('badge_earned', 'Badge Earned'),
        ('forum_reply', 'Forum Reply'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    notification_type = models.CharField(max_length=20, choices=TYPE_CHOICES)
    
    message = models.TextField()
    link = models.CharField(max_length=500, blank=True, help_text='URL to relevant content')
    
    # Optional: reference to triggering user
    triggered_by = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True, related_name='triggered_notifications')
    
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'is_read', '-created_at']),
        ]
    
    def __str__(self):
        return f"{self.notification_type} for {self.user.username}"


# ============================================================================
# SOCIAL FEATURES
# ============================================================================


class UserFollow(models.Model):
    """User following system"""
    follower = models.ForeignKey(User, on_delete=models.CASCADE, related_name='following')
    following = models.ForeignKey(User, on_delete=models.CASCADE, related_name='followers')
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['follower', 'following']
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.follower.username} follows {self.following.username}"


class UserRecipeLike(models.Model):
    """Track who liked which user recipes (distinct from SavedRecipe likes)"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='user_recipe_likes')
    recipe = models.ForeignKey(UserRecipe, on_delete=models.CASCADE, related_name='likes')
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['user', 'recipe']
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.user.username} likes {self.recipe.title}"


# ============================================================================
# BADGE/ACHIEVEMENT SYSTEM
# ============================================================================


class Badge(models.Model):
    """Achievement badges users can earn"""
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField()
    icon = models.CharField(max_length=50, default='🏆')
    color = models.CharField(max_length=20, default='#FFD700')
    
    # Criteria stored as JSON for flexibility
    # Examples: {'type': 'recipe_count', 'value': 10}
    #           {'type': 'likes_received', 'value': 100}
    criteria = models.JSONField(help_text='Achievement criteria as JSON')
    
    # Display order (lower = more important)
    order = models.IntegerField(default=0)
    
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['order', 'name']
    
    def __str__(self):
        return self.name


class UserBadge(models.Model):
    """Badges earned by users"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='badges')
    badge = models.ForeignKey(Badge, on_delete=models.CASCADE, related_name='earned_by')
    earned_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['user', 'badge']
        ordering = ['-earned_at']
    
    def __str__(self):
        return f"{self.user.username} earned {self.badge.name}"
