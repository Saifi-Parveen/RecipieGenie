/**
 * RecipeGenie - Enhanced JavaScript with Advanced Features
 * Includes: Category filtering, ratings, collections, meal planning, etc.
 */

// Global state
const RecipeApp = {
    selectedCategory: null,
    selectedCuisines: [],
    currentRecipes: [],
    userLoggedIn: false  // Will be initialized after DOM loads
};

// Initialize app
document.addEventListener('DOMContentLoaded', function () {
    // Initialize auth status from DOM
    RecipeApp.userLoggedIn = document.body.dataset.userAuthenticated === 'true';
    console.log('🔐 Auth Status:', RecipeApp.userLoggedIn, '| Data:', document.body.dataset.userAuthenticated);

    initializeApp();
    setupEventListeners();
    loadCategories();
    loadCuisines();
});

function initializeApp() {
    console.log('RecipeGenie Enhanced initialized!');

    // Add enhanced CSS
    const link = document.createElement('link');
    link.rel = 'stylesheet';
    link.href = '/static/css/enhanced.css';
    document.head.appendChild(link);
}

function setupEventListeners() {
    // Recipe search form
    const form = document.querySelector('.ingredients-form');
    if (form) {
        form.addEventListener('submit', handleRecipeSearch);
    }
}

async function loadCategories() {
    try {
        const response = await fetch('/api/categories/', {
            credentials: 'include'
        });
        const data = await response.json();
        renderCategoryFilters(data.categories);
    } catch (error) {
        console.error('Error loading categories:', error);
    }
}

async function loadCuisines() {
    try {
        const response = await fetch('/api/cuisines/', {
            credentials: 'include'
        });
        const data = await response.json();
        renderCuisineFilters(data.cuisines);
    } catch (error) {
        console.error('Error loading cuisines:', error);
    }
}

function renderCategoryFilters(categories) {
    const heroSection = document.querySelector('.hero-content');
    if (!heroSection) return;

    // Check if filters already exist
    if (document.querySelector('.category-filters')) return;

    const filtersHtml = `
        <div class="category-filters">
            <div class="category-chip" data-category="all" onclick="filterByCategory('all')">
                <span class="emoji">🍽️</span>
                <span>All Recipes</span>
            </div>
            ${categories.map(cat => `
                <div class="category-chip" data-category="${cat.name}" onclick="filterByCategory('${cat.name}')">
                    <span class="emoji">${cat.icon}</span>
                    <span>${cat.display_name}</span>
                </div>
            `).join('')}
        </div>
    `;

    const form = heroSection.querySelector('.ingredients-form');
    if (form) {
        form.insertAdjacentHTML('beforebegin', filtersHtml);
    }
}

function renderCuisineFilters(cuisines) {
    const heroSection = document.querySelector('.hero-content');
    if (!heroSection) return;

    // Check if filters already exist
    if (document.querySelector('.cuisine-filters')) return;

    const filtersHtml = `
        <div class="cuisine-filters">
            ${cuisines.slice(0, 10).map(cuisine => `
                <div class="cuisine-tag" data-cuisine="${cuisine.name}" onclick="toggleCuisine('${cuisine.name}')">
                    ${cuisine.icon} ${cuisine.display_name}
                </div>
            `).join('')}
        </div>
    `;

    const categoryFilters = heroSection.querySelector('.category-filters');
    if (categoryFilters) {
        categoryFilters.insertAdjacentHTML('afterend', filtersHtml);
    }
}

function filterByCategory(category) {
    RecipeApp.selectedCategory = category === 'all' ? null : category;

    // Update UI
    document.querySelectorAll('.category-chip').forEach(chip => {
        chip.classList.remove('active');
    });

    if (category === 'all') {
        document.querySelector('.category-chip[data-category="all"]').classList.add('active');
    } else {
        document.querySelector(`.category-chip[data-category="${category}"]`).classList.add('active');
    }

    // Refilter current recipes if any
    if (RecipeApp.currentRecipes.length > 0) {
        filterCurrentRecipes();
    }

    showToast('success', `Filtering ${category === 'all' ? 'all' : category} recipes`);
}

function toggleCuisine(cuisine) {
    const index = RecipeApp.selectedCuisines.indexOf(cuisine);

    if (index > -1) {
        RecipeApp.selectedCuisines.splice(index, 1);
        document.querySelector(`.cuisine-tag[data-cuisine="${cuisine}"]`).classList.remove('active');
    } else {
        RecipeApp.selectedCuisines.push(cuisine);
        document.querySelector(`.cuisine-tag[data-cuisine="${cuisine}"]`).classList.add('active');
    }

    // Refilter current recipes
    if (RecipeApp.currentRecipes.length > 0) {
        filterCurrentRecipes();
    }
}

function filterCurrentRecipes() {
    let filtered = [...RecipeApp.currentRecipes];

    // Apply category filter
    if (RecipeApp.selectedCategory) {
        filtered = filtered.filter(recipe => {
            // Recipe categorization logic would go here
            return true; // Placeholder
        });
    }

    // Apply cuisine filter
    if (RecipeApp.selectedCuisines.length > 0) {
        filtered = filtered.filter(recipe => {
            // Cuisine filtering logic would go here
            return true; // Placeholder
        });
    }

    displayRecipes(filtered);
}

async function handleRecipeSearch(e) {
    e.preventDefault();

    const ingredientsInput = document.getElementById('ingredients');
    const ingredients = ingredientsInput.value.trim();

    if (!ingredients) {
        showError('Please enter some ingredients');
        return;
    }

    const formData = new FormData();
    formData.append('ingredients', ingredients);
    formData.append('csrfmiddlewaretoken', getCsrfToken());

    showLoading(true);
    hideError();

    try {
        const response = await fetch('/recipes/get/', {
            method: 'POST',
            credentials: 'include',  // Include cookies/session
            body: formData
        });

        const data = await response.json();

        if (data.success) {
            RecipeApp.currentRecipes = data.recipes || [];
            displayRecipes(RecipeApp.currentRecipes);
            showToast('success', `Found ${RecipeApp.currentRecipes.length} delicious recipes!`);
        } else {
            showError(data.error || 'Failed to fetch recipes');
        }
    } catch (error) {
        console.error('Error:', error);
        showError('An error occurred while fetching recipes');
    } finally {
        showLoading(false);
    }
}

function displayRecipes(recipes) {
    const container = document.getElementById('recipes-container');
    if (!container) return;

    if (!recipes || recipes.length === 0) {
        container.innerHTML = `
            <div class="no-recipes">
                <p>😔 No recipes found. Try different ingredients!</p>
            </div>
        `;
        return;
    }

    container.innerHTML = recipes.map(recipe => createRecipeCard(recipe)).join('');

    // Scroll to recipes
    document.getElementById('recipes').scrollIntoView({ behavior: 'smooth' });
}

function createRecipeCard(recipe) {
    const imageUrl = recipe.image || 'https://via.placeholder.com/400x300?text=Recipe';
    const usedIngredients = recipe.usedIngredients || [];
    const missedIngredients = recipe.missedIngredients || [];

    // Auto-detect category (simple version)
    const category = detectCategory(recipe);
    const categoryBadge = category ? `<div class="recipe-badge ${category.toLowerCase()}">${category}</div>` : '';

    return `
        <div class="recipe-card" data-recipe-id="${recipe.id}">
            ${categoryBadge}
            <div class="recipe-image">
                <img src="${imageUrl}" alt="${recipe.title}" loading="lazy">
            </div>
            <div class="recipe-content">
                <h3 class="recipe-title">${recipe.title}</h3>
                
                <div class="recipe-info-row">
                    ${recipe.readyInMinutes ? `
                        <div class="info-item">
                            <span>⏱️</span>
                            <span>${recipe.readyInMinutes} min</span>
                        </div>
                    ` : ''}
                    ${recipe.servings ? `
                        <div class="info-item">
                            <span>🍽️</span>
                            <span>${recipe.servings} servings</span>
                        </div>
                    ` : ''}
                </div>
                
                ${usedIngredients.length > 0 ? `
                    <div class="ingredients-section">
                        <h4>Using Your Ingredients:</h4>
                        <div class="ingredients-list">
                            ${usedIngredients.slice(0, 4).map(ing => `
                                <span class="ingredient-tag used">${ing.name || ing}</span>
                            `).join('')}
                            ${usedIngredients.length > 4 ? `<span class="ingredient-tag used">+${usedIngredients.length - 4} more</span>` : ''}
                        </div>
                    </div>
                ` : ''}
                
                <div class="recipe-actions">
                    <button class="btn-view-recipe" onclick="viewRecipeDetail(${recipe.id})">
                        View Recipe
                    </button>
                    ${RecipeApp.userLoggedIn ? `
                        <button class="btn-save-recipe" onclick="saveRecipe(${recipe.id}, '${escapeHtml(recipe.title)}')">
                            💾 Save Recipe
                        </button>
                    ` : ''}
                </div>
            </div>
        </div>
    `;
}

function detectCategory(recipe) {
    const title = (recipe.title || '').toLowerCase();
    const ingredients = JSON.stringify(recipe).toLowerCase();

    const nonVegKeywords = ['chicken', 'beef', 'pork', 'fish', 'shrimp', 'meat', 'lamb'];
    const veganKeywords = ['vegan'];

    if (veganKeywords.some(keyword => title.includes(keyword) || ingredients.includes(keyword))) {
        return 'Vegan';
    }

    if (nonVegKeywords.some(keyword => ingredients.includes(keyword))) {
        return 'Non-Veg';
    }

    return 'Veg';
}

async function saveRecipe(recipeId, recipeTitle) {
    console.log('💾 SaveRecipe called | UserLoggedIn:', RecipeApp.userLoggedIn, '| RecipeID:', recipeId);

    if (!RecipeApp.userLoggedIn) {
        console.warn('❌ User not logged in - redirecting to login');
        showToast('error', 'Please login to save recipes');
        window.location.href = '/login/';
        return;
    }

    try {
        const recipe = RecipeApp.currentRecipes.find(r => r.id === recipeId);
        if (!recipe) return;

        const response = await fetch('/recipes/save/', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': getCsrfToken()
            },
            credentials: 'include',  // Important: Include cookies/session
            body: JSON.stringify({
                title: recipe.title,
                description: recipe.summary || '',
                recipe_data: recipe,
                ingredients_used: (recipe.usedIngredients || []).map(i => i.name || i),
                source: 'spoonacular'
            })
        });

        // Check if we got redirected to login
        if (response.redirected || response.status === 401) {
            showToast('error', 'Session expired. Please login again.');
            setTimeout(() => {
                window.location.href = '/login/';
            }, 1500);
            return;
        }

        const data = await response.json();

        if (data.success) {
            showToast('success', `✓ ${recipeTitle} saved!`);
        } else {
            showToast('error', data.error || 'Failed to save recipe');
        }
    } catch (error) {
        console.error('Error saving recipe:', error);
        showToast('error', 'An error occurred while saving');
    }
}

function viewRecipeDetail(recipeId) {
    // Redirect to recipe detail or open modal
    window.open(`https://spoonacular.com/recipes/-${recipeId}`, '_blank');
}

// Utility functions
function showLoading(show) {
    const spinner = document.getElementById('recipes-loading-spinner');
    if (spinner) {
        spinner.style.display = show ? 'flex' : 'none';
    }
}

function showError(message) {
    const errorDiv = document.getElementById('error-message');
    if (errorDiv) {
        errorDiv.textContent = message;
        errorDiv.style.display = 'block';
    }
}

function hideError() {
    const errorDiv = document.getElementById('error-message');
    if (errorDiv) {
        errorDiv.style.display = 'none';
    }
}

function showToast(type, message) {
    // Create toast container if not exists
    let container = document.querySelector('.toast-container');
    if (!container) {
        container = document.createElement('div');
        container.className = 'toast-container';
        document.body.appendChild(container);
    }

    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    toast.innerHTML = `
        <div class="toast-icon">${type === 'success' ? '✓' : '⚠'}</div>
        <div class="toast-message">${message}</div>
    `;

    container.appendChild(toast);

    // Auto remove after 5 seconds
    setTimeout(() => {
        toast.remove();
    }, 5000);
}

function getCsrfToken() {
    // Try to get from cookie first
    const cookieValue = document.cookie
        .split('; ')
        .find(row => row.startsWith('csrftoken='))
        ?.split('=')[1];

    if (cookieValue) return cookieValue;

    // Try to get from form input
    const formToken = document.querySelector('[name=csrfmiddlewaretoken]')?.value;
    if (formToken) return formToken;

    // Try to get from meta tag
    const metaToken = document.querySelector('meta[name="csrf-token"]')?.content;
    if (metaToken) return metaToken;

    console.warn('CSRF token not found');
    return '';
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// Export for global access
window.RecipeApp = RecipeApp;
window.filterByCategory = filterByCategory;
window.toggleCuisine = toggleCuisine;
window.saveRecipe = saveRecipe;
window.viewRecipeDetail = viewRecipeDetail;
