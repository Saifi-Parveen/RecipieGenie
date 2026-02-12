/**
 * RecipeGenie Premium - Unified Application
 * Single source of truth for all functionality
 */

// ===== APPLICATION STATE =====
const App = {
    user: {
        isAuthenticated: false
    },
    recipes: {
        current: [],
        categories: [],
        cuisines: []
    },
    filters: {
        selectedCategory: null,
        selectedCuisines: []
    },
    shoppingList: [],
    mealPlan: [],
    collections: []
};

// ===== INITIALIZATION =====
document.addEventListener('DOMContentLoaded', () => {
    // Get auth status from body data attribute
    App.user.isAuthenticated = document.body.dataset.userAuthenticated === 'true';
    console.log('🚀 RecipeGenie Loaded | Auth:', App.user.isAuthenticated);

    // Load data
    loadCategories();
    loadCuisines();

    // Auto-load user data if authenticated
    if (App.user.isAuthenticated && typeof loadAllUserData === 'function') {
        loadAllUserData();
    }

    // Setup event listeners
    setupEventListeners();
});

// ===== EVENT LISTENERS =====
function setupEventListeners() {
    const searchForm = document.getElementById('search-form');
    if (searchForm) {
        searchForm.addEventListener('submit', handleSearch);
    }
}

// ===== API CALLS =====
async function loadCategories() {
    try {
        const response = await fetch('/api/categories/', {
            credentials: 'include'
        });
        const data = await response.json();
        App.recipes.categories = data.categories || [];
        renderCategories();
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
        App.recipes.cuisines = data.cuisines || [];
        renderCuisines();
    } catch (error) {
        console.error('Error loading cuisines:', error);
    }
}

// ===== API CALLS =====
async function fetchRecipes(ingredients, filters = {}) {
    const btn = document.querySelector('#search-form button[type="submit"]');
    const originalText = btn ? btn.textContent : 'Search';
    if (btn) {
        btn.textContent = 'Searching...';
        btn.disabled = true;
    }

    try {
        const formData = new FormData();
        formData.append('ingredients', ingredients);

        // Add cuisine filter
        if (filters.cuisines && filters.cuisines.length > 0) {
            formData.append('cuisine', filters.cuisines.join(','));
        }

        formData.append('csrfmiddlewaretoken', getCsrfToken());

        const response = await fetch('/recipes/get/', {
            method: 'POST',
            credentials: 'include',
            body: formData
        });

        const data = await response.json();

        if (data.success && data.recipes) {
            App.recipes.current = data.recipes;
            // Apply category filter locally if present, as backend handles cuisine
            if (filters.category) {
                // We can rely on applyFilters, or just render here
                // But applyFilters handles rendering. 
                // Let's just set current and call applyFilters?
                // But applyFilters might re-filter by cuisine if we don't update logic.
                // We should update applyFilters logic too.
            }

            // For now, just render all results from backend (which are cuisine filtered)
            // Then apply local category filter if needed
            if (filters.category) {
                const filtered = data.recipes.filter(recipe => {
                    const category = detectCategory(recipe);
                    return category && category.toLowerCase() === filters.category.toLowerCase();
                });
                renderRecipes(filtered);
                showToast('success', `Found ${filtered.length} recipes!`);
            } else {
                renderRecipes(data.recipes);
                showToast('success', `Found ${data.recipes.length} recipes!`);
            }

            // Scroll to recipes
            setTimeout(() => {
                document.getElementById('recipes')?.scrollIntoView({
                    behavior: 'smooth'
                });
            }, 300);
        } else {
            showToast('error', data.error || 'No recipes found');
            renderRecipes([]); // Clear previous results
        }
    } catch (error) {
        console.error('Search error:', error);
        showToast('error', 'Failed to search recipes');
    } finally {
        if (btn) {
            btn.textContent = originalText;
            btn.disabled = false;
        }
    }
}

async function handleSearch(e) {
    if (e) e.preventDefault();

    const input = document.getElementById('ingredients-input');
    const ingredients = input.value.trim();

    if (!ingredients) {
        showToast('error', 'Please enter some ingredients');
        return;
    }

    await fetchRecipes(ingredients, {
        cuisines: App.filters.selectedCuisines,
        category: App.filters.selectedCategory
    });
}

async function saveRecipe(recipeId) {
    if (!App.user.isAuthenticated) {
        showToast('error', 'Please login to save recipes');
        setTimeout(() => window.location.href = '/login/', 1500);
        return;
    }

    const recipe = App.recipes.current.find(r => r.id === recipeId);
    if (!recipe) return;

    try {
        const response = await fetch('/recipes/save/', {
            method: 'POST',
            credentials: 'include',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': getCsrfToken()
            },
            body: JSON.stringify({
                title: recipe.title,
                description: recipe.summary || `Recipe using ${recipe.usedIngredientCount || 0} ingredients`,
                recipe_data: recipe,
                ingredients_used: (recipe.usedIngredients || []).map(i => i.name || i),
                source: 'spoonacular'
            })
        });

        if (response.status === 401) {
            showToast('error', 'Session expired. Please login again.');
            setTimeout(() => window.location.href = '/login/', 1500);
            return;
        }

        const data = await response.json();

        if (data.success) {
            showToast('success', `✓ Recipe saved successfully!`);
            // Update button
            const btn = document.querySelector(`[data-recipe-id="${recipeId}"]`);
            if (btn) {
                btn.textContent = '✓ Saved';
                btn.classList.add('saved');
                btn.disabled = true;
            }
        } else {
            showToast('error', data.error || 'Failed to save recipe');
        }
    } catch (error) {
        console.error('Save error:', error);
        showToast('error', 'Failed to save recipe');
    }
}

// ===== RENDERING FUNCTIONS =====
function renderCategories() {
    const container = document.getElementById('category-filters');
    if (!container || App.recipes.categories.length === 0) return;

    const allChip = `
        <div class="category-chip active" onclick="filterByCategory(null)">
            <span>🍽️</span>
            <span>All Recipes</span>
        </div>
    `;

    const chips = App.recipes.categories.map(cat => `
        <div class="category-chip" onclick="filterByCategory('${cat.name}')">
            <span>${cat.icon}</span>
            <span>${cat.display_name}</span>
        </div>
    `).join('');

    container.innerHTML = allChip + chips;
}

function renderCuisines() {
    const container = document.getElementById('cuisine-filters');
    if (!container || App.recipes.cuisines.length === 0) return;

    const tags = App.recipes.cuisines.slice(0, 12).map(cuisine => `
        <div class="cuisine-tag" onclick="toggleCuisine('${cuisine.name}')">
            ${cuisine.icon} ${cuisine.display_name}
        </div>
    `).join('');

    container.innerHTML = tags;
}

function renderRecipes(recipes) {
    const container = document.getElementById('recipes-grid');
    if (!container) return;

    if (!recipes || recipes.length === 0) {
        container.innerHTML = `
            <div class="text-center" style="grid-column: 1/-1; padding: 3rem;">
                <h3>No recipes found</h3>
                <p style="color: var(--text-light)">Try different ingredients or filters</p>
            </div>
        `;
        return;
    }

    container.innerHTML = recipes.map(recipe => createRecipeCard(recipe)).join('');
}

function createRecipeCard(recipe) {
    const category = detectCategory(recipe);
    const badge = category ? `<div class="recipe-badge ${category.toLowerCase()}">${category}</div>` : '';
    const imageUrl = recipe.image || 'https://via.placeholder.com/400x300?text=Recipe';

    return `
        <div class="recipe-card">
            ${badge}
            <div class="recipe-image">
                <img src="${imageUrl}" alt="${recipe.title}" loading="lazy">
            </div>
            <div class="recipe-content">
                <h3 class="recipe-title">${recipe.title}</h3>
                
                <div class="recipe-info">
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
                    <div class="info-item">
                        <span>✓</span>
                        <span>${recipe.usedIngredientCount || 0} ingredients</span>
                    </div>
                </div>
                
                <div class="recipe-actions">
                    <button class="btn-view" onclick="viewRecipeDetails(${recipe.id})">
                        🔍 Details
                    </button>
                    ${App.user.isAuthenticated ? `
                        <button class="btn-save" data-recipe-id="${recipe.id}" onclick="saveRecipe(${recipe.id})">
                            💾 Save
                        </button>
                    ` : ''}
                </div>
                
                ${App.user.isAuthenticated ? `
                <div class="recipe-actions-secondary" style="margin-top: 0.5rem; display: flex; gap: 0.5rem; flex-wrap: wrap;">
                    <button class="btn-mini" onclick="addRecipeToMealPlan(${recipe.id})" title="Add to Meal Plan">📅</button>
                    <button class="btn-mini" onclick="addRecipeToCollectionPrompt(${recipe.id})" title="Add to Collection">📁</button>
                    <button class="btn-mini" onclick="addIngredientsToShoppingList(${recipe.id})" title="Add ingredients to list">🛒</button>
                </div>
                ` : ''}
            </div>
        </div>
    `;
}

// ===== FILTER FUNCTIONS =====
function filterByCategory(category) {
    App.filters.selectedCategory = category;

    // Update active state
    document.querySelectorAll('.category-chip').forEach(chip => {
        chip.classList.remove('active');
    });

    if (category === null) {
        document.querySelector('.category-chip').classList.add('active');
    } else {
        event.target.classList.add('active');
    }

    applyFilters();
}

function toggleCuisine(cuisine) {
    const index = App.filters.selectedCuisines.indexOf(cuisine);

    if (index > -1) {
        App.filters.selectedCuisines.splice(index, 1);
        event.target.classList.remove('active');
    } else {
        App.filters.selectedCuisines.push(cuisine);
        event.target.classList.add('active');
    }

    applyFilters();
}

function applyFilters() {
    let filtered = [...App.recipes.current];

    // Category filter
    if (App.filters.selectedCategory) {
        filtered = filtered.filter(recipe => {
            const category = detectCategory(recipe);
            return category && category.toLowerCase() === App.filters.selectedCategory;
        });
    }

    // Cuisine filter (if needed in future)
    // Currently Spoonacular API returns recipes, we can add cuisine detection

    renderRecipes(filtered);
    showToast('info', `Showing ${filtered.length} recipes`);
}

// ===== UTILITY FUNCTIONS =====
function detectCategory(recipe) {
    // 1. Check API flags first (most accurate)
    if (recipe.vegan === true) return 'Vegan';
    if (recipe.vegetarian === true) return 'Veg';
    if (recipe.vegetarian === false) return 'Non-Veg';

    // 2. Fallback to keyword matching (if flags missing)
    const title = (recipe.title || '').toLowerCase();
    const ingredients = JSON.stringify(recipe).toLowerCase();

    const nonVegKeywords = ['chicken', 'beef', 'pork', 'fish', 'shrimp', 'meat', 'lamb', 'bacon', 'turkey', 'sausage', 'ham'];
    const veganKeywords = ['vegan', 'plant-based'];

    if (veganKeywords.some(kw => title.includes(kw))) {
        return 'Vegan';
    }

    if (nonVegKeywords.some(kw => ingredients.includes(kw))) {
        return 'Non-Veg';
    }

    return 'Veg'; // Default fallback
}

function getCsrfToken() {
    // Try cookie first
    const cookie = document.cookie
        .split('; ')
        .find(row => row.startsWith('csrftoken='))
        ?.split('=')[1];

    if (cookie) return cookie;

    // Fallback to hidden input
    return document.querySelector('[name=csrfmiddlewaretoken]')?.value || '';
}

function showToast(type, message) {
    // Create container if doesn't exist
    let container = document.querySelector('.toast-container');
    if (!container) {
        container = document.createElement('div');
        container.className = 'toast-container';
        document.body.appendChild(container);
    }

    // Create toast
    const toast = document.createElement('div');
    toast.className = `toast ${type}`;

    const icon = {
        success: '✓',
        error: '✕',
        warning: '⚠',
        info: 'ℹ'
    }[type] || 'ℹ';

    toast.innerHTML = `
        <div style="font-size: 1.25rem;">${icon}</div>
        <div style="flex: 1;">${message}</div>
    `;

    container.appendChild(toast);

    // Auto remove
    setTimeout(() => {
        toast.style.animation = 'slideOut 0.3s ease';
        setTimeout(() => toast.remove(), 300);
    }, 3000);
}

// ===== GLOBAL EXPORTS =====
window.App = App;
window.saveRecipe = saveRecipe;
window.filterByCategory = filterByCategory;
window.toggleCuisine = toggleCuisine;
window.fetchRecipes = fetchRecipes;
