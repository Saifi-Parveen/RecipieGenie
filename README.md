# RecipeGenie - Premium Recipe Platform 🍳✨

Transform your fridge into a feast! RecipeGenie is a comprehensive recipe discovery and management platform with advanced categorization, meal planning, and social features.

## 🎯 Key Features

### Recipe Categorization
- **Diet Types**: Vegetarian 🥗, Non-Vegetarian 🍗, Vegan 🌱, Pescatarian 🐟, Keto 🥑, Paleo 🥩
- **Cuisines**: Indian 🇮🇳, Chinese 🇨🇳, Italian 🇮🇹, Mexican 🇲🇽, Thai 🇹🇭, Japanese 🇯🇵, and 9 more!
- **Auto-Detection**: Smart ingredient analysis automatically categorizes recipes

### Premium Features
1. ⭐ **Rating & Reviews** - 5-star system with written reviews
2. 📁 **Recipe Collections** - Organize recipes in custom folders
3. 📅 **Meal Planner** - Weekly planning with breakfast/lunch/dinner
4. 🛒 **Shopping Lists** - Auto-generated from recipes
5. 📊 **Nutritional Info** - Calories, protein, carbs, fat tracking
6. 🔍 **Advanced Filters** - Filter by category, cuisine, time, difficulty
7. 👤 **User Dashboard** - Personal analytics and statistics
8. 💾 **Save Favorites** - Build your personal recipe collection

### Beautiful Modern UI
- Vibrant gradient backgrounds
- Glassmorphism effects
- Smooth animations and transitions
- Responsive mobile design
- Dark mode support
- Interactive filter chips
- Category badges on recipes
- Toast notifications

## 🚀 Quick Start

### Setup

```bash
# Install dependencies
pip install -r requirements.txt

# Run migrations
python manage.py migrate

# Populate initial data
python manage.py populate_categories

# Start server
python manage.py runserver
```

Visit: `http://127.0.0.1:8000`

### Usage

1. **Search Recipes**: Enter ingredients (comma-separated) and click "Find Recipes"
2. **Filter**: Click category chips (Veg/Non-Veg/Vegan) or cuisine tags
3. **Save**: Login and save your favorite recipes  
4. **Organize**: Create collections to group recipes
5. **Plan**: Add recipes to your weekly meal planner
6. **Shop**: Generate shopping lists from planned meals

## 📚 API Endpoints

### Core
- `POST /recipes/get/` - Search recipes by ingredients
- `POST /recipes/save/` - Save recipe to profile
- `GET /api/recipes/filter/` - Advanced filtering

### Categories & Features
- `GET /api/categories/` - List diet categories
- `GET /api/cuisines/` - List cuisine types
- `POST /api/recipes/<id>/rate/` - Rate a recipe
- `POST /api/collections/` - Create recipe collection
- `POST /api/meal-planner/` - Add to meal plan
- `GET /api/shopping-list/` - Get shopping list
- `GET /api/user/stats/` - User statistics

[See full API documentation in walkthrough.md]

## 🗄️ Database Models

- **RecipeCategory**: Veg/Non-Veg/Vegan classifications
- **CuisineType**: Global cuisine categories
- **SavedRecipe**: Enhanced with nutrition, ratings, categorization
- **RecipeRating**: User reviews and 5-star ratings
- **RecipeCollection**: Custom recipe folders
- **MealPlan**: Weekly meal planning
- **ShoppingList**: Grocery list management
- **RecipeNote**: Personal recipe notes
- **RecipeLike**: Quick favorites

## 🎨 Design System

### Colors
- Primary: `linear-gradient(135deg, #667eea 0%, #764ba2 100%)`
- Success: `#10b981`
- Warning: `#f59e0b`
- Danger: `#ef4444`

### Components
- Category chips with icons
- Recipe cards with hover effects
- Filter sidebar
- Toast notifications
- Modal overlays
- Rating stars
- Difficulty badges
- Nutrition cards

## 📁 Project Structure

```
recipie/
├── recipes/
│   ├── models.py              # 8 database models
│   ├── views.py               # Core views
│   ├── enhanced_views.py      # Advanced features API
│   ├── utils.py               # Helper functions
│   └── management/commands/   # Data seeding
├── static/
│   ├── css/
│   │   ├── style.css         # Base styles
│   │   └── enhanced.css      # Premium features
│   └── js/
│       ├── script.js         # Core functionality
│       └── enhanced.js       # Advanced features
├── templates/
│   ├── index.html            # Home page
│   └── profile.html          # User profile
└── recipegenie/
    └── urls.py               # 15+ API endpoints
```

## 🔧 Technology Stack

- **Backend**: Django 5.2
- **Database**: SQLite
- **APIs**: Spoonacular (recipes), OpenAI (AI generation)
- **Frontend**: Vanilla JavaScript, Modern CSS
- **Design**: Custom design system with gradients & glassmorphism

## ✨ Highlights

- **3,500+** lines of new code
- **8** new database models  
- **15+** API endpoints
- **100+** CSS classes
- **30+** JavaScript functions
- **6** diet categories
- **15** global cuisines

## 📖 Documentation

- [Walkthrough](walkthrough.md) - Comprehensive feature guide
- [Implementation Plan](implementation_plan.md) - Technical architecture
- [Task List](task.md) - Development breakdown

## 🎯 Future Enhancements

- Recipe import from URLs
- Voice input for ingredients
- Grocery price estimation
- Recipe video tutorials
- Community recipe sharing
- PDF export
- Email sharing

## 📝 License

© 2025 RecipeGenie. All rights reserved.

---

**Status**: ✅ Fully operational
**Server**: Running at `http://127.0.0.1:8000`
**Features**: 15+ major features implemented
**UI**: Premium modern design with animations

Enjoy cooking with RecipeGenie! 👨‍🍳✨
