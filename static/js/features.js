/**
 * RecipeGenie - Advanced Features Module
 * Logic for Shopping List, Meal Planner, and Collections
 */

// ===== INITIAL LOADERS =====
async function loadAllUserData() {
    if (!App.user.isAuthenticated) return;

    await Promise.all([
        loadShoppingList(),
        loadMealPlan(),
        loadCollections()
    ]);
}

// ===== SHOPPING LIST =====
async function loadShoppingList() {
    try {
        const response = await fetch('/api/shopping-list/');
        const data = await response.json();
        App.shoppingList = data.shopping_list || [];
        return data.shopping_list;
    } catch (error) {
        console.error('Error loading shopping list:', error);
    }
}

async function addIngredientsToShoppingList(recipeId) {
    const recipe = App.recipes.current.find(r => r.id === recipeId);
    if (!recipe) return;

    const ingredients = (recipe.missedIngredients || []).concat(recipe.usedIngredients || []);
    if (ingredients.length === 0) {
        showToast('warning', 'No ingredients found for this recipe');
        return;
    }

    showToast('info', `Adding ${ingredients.length} items to shopping list...`);

    const promises = ingredients.map(ing =>
        fetch('/api/shopping-list/', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': getCsrfToken()
            },
            body: JSON.stringify({ ingredient: ing.original || ing.name })
        })
    );

    try {
        await Promise.all(promises);
        await loadShoppingList();
        showToast('success', '✓ Ingredients added to shopping list!');
    } catch (error) {
        console.error('Error adding to shopping list:', error);
        showToast('error', 'Failed to add items to shopping list');
    }
}

async function toggleShoppingItem(itemId) {
    try {
        const response = await fetch(`/api/shopping-list/${itemId}/toggle/`, {
            method: 'POST',
            headers: { 'X-CSRFToken': getCsrfToken() }
        });
        const data = await response.json();
        if (data.success) {
            await loadShoppingList();
            // If view is open, refresh it
            const modal = document.querySelector('.shopping-list-modal');
            if (modal) renderShoppingListModal(modal);
        }
    } catch (error) {
        console.error('Toggle error:', error);
    }
}

function viewShoppingList() {
    if (!App.user.isAuthenticated) {
        showToast('error', 'Please login to view shopping list');
        return;
    }

    const modal = document.createElement('div');
    modal.className = 'modal-overlay shopping-list-modal';
    document.body.appendChild(modal);
    renderShoppingListModal(modal);
}

function renderShoppingListModal(container) {
    const items = App.shoppingList;

    container.innerHTML = `
        <div class="modal-content">
            <div class="modal-header">
                <h2>🛒 Shopping List</h2>
                <button onclick="this.closest('.modal-overlay').remove()" class="btn-close">&times;</button>
            </div>
            <div class="modal-body">
                <div class="shopping-items" style="max-height: 400px; overflow-y: auto;">
                    ${items.length === 0 ? '<p class="text-center">Your list is empty</p>' :
            items.map(item => `
                        <div class="shopping-item" style="display: flex; align-items: center; gap: 0.75rem; padding: 0.75rem; border-bottom: 1px solid var(--border);">
                            <input type="checkbox" ${item.is_checked ? 'checked' : ''} onchange="toggleShoppingItem(${item.id})">
                            <span style="${item.is_checked ? 'text-decoration: line-through; opacity: 0.6' : ''}">${item.ingredient}</span>
                        </div>
                    `).join('')}
                </div>
                <div style="margin-top: 1.5rem; display: flex; gap: 1rem;">
                    <input type="text" id="new-item-input" placeholder="Add custom item..." class="search-input" style="flex: 1;">
                    <button class="btn-primary" onclick="addCustomShoppingItem()">Add</button>
                </div>
            </div>
        </div>
    `;
}

async function addCustomShoppingItem() {
    const input = document.getElementById('new-item-input');
    const ingredient = input.value.trim();
    if (!ingredient) return;

    try {
        await fetch('/api/shopping-list/', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': getCsrfToken()
            },
            body: JSON.stringify({ ingredient })
        });
        input.value = '';
        await loadShoppingList();
        renderShoppingListModal(document.querySelector('.shopping-list-modal'));
    } catch (error) {
        showToast('error', 'Failed to add item');
    }
}

// ===== MEAL PLANNER =====
async function loadMealPlan() {
    try {
        const response = await fetch('/api/meal-planner/');
        const data = await response.json();
        App.mealPlan = data.meal_plans || [];
        return App.mealPlan;
    } catch (error) {
        console.error('Error loading meal plan:', error);
    }
}

async function addRecipeToMealPlan(recipeId) {
    if (!App.user.isAuthenticated) {
        showToast('error', 'Login to use meal planner');
        return;
    }

    const recipe = App.recipes.current.find(r => r.id === recipeId);
    if (!recipe) return;

    const date = new Date().toISOString().split('T')[0];
    const mealType = prompt('Enter meal type (breakfast, lunch, dinner, snack):', 'dinner')?.toLowerCase();

    if (!['breakfast', 'lunch', 'dinner', 'snack'].includes(mealType)) {
        if (mealType) showToast('error', 'Invalid meal type');
        return;
    }

    try {
        const response = await fetch('/api/meal-planner/', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': getCsrfToken()
            },
            body: JSON.stringify({
                recipe_id: recipe.id,
                title: recipe.title,
                image: recipe.image,
                date: date,
                meal_type: mealType
            })
        });

        const data = await response.json();
        if (data.success) {
            showToast('success', `✓ Added to ${mealType} for today!`);
            await loadMealPlan();
        }
    } catch (error) {
        showToast('error', 'Failed to add to meal plan');
    }
}

function viewMealPlanner() {
    if (!App.user.isAuthenticated) {
        showToast('error', 'Please login to use meal planner');
        return;
    }

    const modal = document.createElement('div');
    modal.className = 'modal-overlay meal-planner-modal';
    document.body.appendChild(modal);
    renderMealPlannerModal(modal);
}

function renderMealPlannerModal(container) {
    const today = new Date();
    const weekDays = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'];
    const days = [];

    for (let i = 0; i < 7; i++) {
        const date = new Date(today);
        date.setDate(today.getDate() + i);
        const dateStr = date.toISOString().split('T')[0];
        const dayMeals = App.mealPlan.filter(p => p.date === dateStr);

        days.push({
            name: weekDays[date.getDay()],
            date: dateStr,
            displayDate: date.toLocaleDateString(),
            meals: dayMeals
        });
    }

    container.innerHTML = `
        <div class="modal-content" style="max-width: 900px;">
            <div class="modal-header">
                <h2>📅 Weekly Meal Planner</h2>
                <button onclick="this.closest('.modal-overlay').remove()" class="btn-close">&times;</button>
            </div>
            <div class="modal-body">
                <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 1rem;">
                    ${days.map(day => `
                        <div style="background: var(--bg-light); padding: 1rem; border-radius: 12px; border: 1px solid var(--border);">
                            <h4 style="margin-bottom: 0.25rem;">${day.name}</h4>
                            <p style="font-size: 0.8rem; color: var(--text-light); margin-bottom: 0.75rem;">${day.displayDate}</p>
                            <div style="font-size: 0.85rem;">
                                ${['breakfast', 'lunch', 'dinner'].map(type => {
        const meal = day.meals.find(m => m.meal_type === type);
        return `
                                        <div style="margin-bottom: 0.5rem; padding: 0.4rem; background: white; border-radius: 6px; border: 1px dashed var(--border);">
                                            <strong>${type.charAt(0).toUpperCase() + type.slice(1)}:</strong>
                                            ${meal ? `<div style="color: var(--primary); font-weight: 500;">${meal.recipe.title}</div>` : '<span style="color: var(--text-light)">Empty</span>'}
                                        </div>
                                    `;
    }).join('')}
                            </div>
                        </div>
                    `).join('')}
                </div>
            </div>
        </div>
    `;
}

// ===== COLLECTIONS =====
async function loadCollections() {
    try {
        const response = await fetch('/api/collections/');
        const data = await response.json();
        App.collections = data.collections || [];
        return App.collections;
    } catch (error) {
        console.error('Error loading collections:', error);
    }
}

async function createCollection(name, description = '') {
    try {
        const response = await fetch('/api/collections/', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': getCsrfToken()
            },
            body: JSON.stringify({ name, description })
        });
        const data = await response.json();
        if (data.success) {
            showToast('success', 'Collection created!');
            await loadCollections();
            return data.collection_id;
        }
    } catch (error) {
        showToast('error', 'Failed to create collection');
    }
}

async function addRecipeToCollectionPrompt(recipeId) {
    if (!App.user.isAuthenticated) {
        showToast('error', 'Login to manage collections');
        return;
    }

    if (App.collections.length === 0) {
        const name = prompt('Create your first collection! Enter name:');
        if (name) {
            await createCollection(name);
        } else {
            return;
        }
    }

    const modal = document.createElement('div');
    modal.className = 'modal-overlay collections-select-modal';
    modal.innerHTML = `
        <div class="modal-content" style="max-width: 400px;">
            <div class="modal-header">
                <h2>📁 Add to Collection</h2>
                <button onclick="this.closest('.modal-overlay').remove()" class="btn-close">&times;</button>
            </div>
            <div class="modal-body">
                <div style="display: flex; flex-direction: column; gap: 0.75rem;">
                    ${App.collections.map(c => `
                        <button class="btn-outline" onclick="addRecipeToCollection(${c.id}, ${recipeId})">
                            ${c.name}
                        </button>
                    `).join('')}
                    <hr>
                    <button class="btn-primary" onclick="const n = prompt('New collection name:'); if(n) createCollection(n).then(() => { this.closest('.modal-overlay').remove(); addRecipeToCollectionPrompt(${recipeId}); })">
                        + New Collection
                    </button>
                </div>
            </div>
        </div>
    `;
    document.body.appendChild(modal);
}

async function addRecipeToCollection(collectionId, recipeId) {
    const recipe = App.recipes.current.find(r => r.id === recipeId);
    if (!recipe) return;

    try {
        const response = await fetch(`/api/collections/${collectionId}/add/${recipeId}/`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': getCsrfToken()
            },
            body: JSON.stringify({
                title: recipe.title,
                image: recipe.image
            })
        });
        const data = await response.json();
        if (data.success) {
            showToast('success', data.message);
            document.querySelector('.collections-select-modal')?.remove();
        }
    } catch (error) {
        showToast('error', 'Failed to add to collection');
    }
}

function viewCollections() {
    if (!App.user.isAuthenticated) {
        showToast('error', 'Please login to view collections');
        return;
    }

    const modal = document.createElement('div');
    modal.className = 'modal-overlay collections-view-modal';
    document.body.appendChild(modal);
    renderCollectionsModal(modal);
}

function renderCollectionsModal(container) {
    container.innerHTML = `
        <div class="modal-content" style="max-width: 800px;">
            <div class="modal-header">
                <h2>📚 My Collections</h2>
                <button onclick="this.closest('.modal-overlay').remove()" class="btn-close">&times;</button>
            </div>
            <div class="modal-body">
                <div style="display: grid; grid-template-columns: repeat(auto-fill, minmax(200px, 1fr)); gap: 1.5rem;">
                    ${App.collections.length === 0 ? '<p>No collections yet</p>' :
            App.collections.map(c => `
                        <div class="collection-card" onclick="viewCollectionRecipes(${c.id})" style="background: white; border-radius: 12px; border: 1px solid var(--border); overflow: hidden; cursor: pointer; position: relative;">
                            <div style="height: 100px; background: var(--primary-gradient); display: flex; align-items: center; justify-content: center; color: white; font-size: 2rem;">📂</div>
                            <div style="padding: 1rem;">
                                <h4 style="margin: 0;">${c.name}</h4>
                                <p style="font-size: 0.8rem; color: var(--text-light);">${c.description || 'No description'}</p>
                                <button class="btn-mini" style="margin-top: 0.5rem; width: 100%;">View Recipes</button>
                            </div>
                        </div>
                    `).join('')}
                </div>
            </div>
        </div>
    `;
}

async function viewCollectionRecipes(collectionId) {
    try {
        const response = await fetch(`/api/collections/${collectionId}/recipes/`);
        const data = await response.json();

        if (data.success) {
            renderCollectionRecipesModal(data.collection, data.recipes);
        } else {
            showToast('error', data.error || 'Failed to load recipes');
        }
    } catch (error) {
        console.error('Error viewing collection:', error);
        showToast('error', 'Network error');
    }
}

function renderCollectionRecipesModal(collection, recipes) {
    const modal = document.createElement('div');
    modal.className = 'modal-overlay collection-recipes-modal';
    modal.style.zIndex = '11000'; // Above the collections list modal (10000)

    modal.innerHTML = `
        <div class="modal-content" style="max-width: 800px;">
            <div class="modal-header">
                <h2>📂 ${collection.name}</h2>
                <button onclick="this.closest('.modal-overlay').remove()" class="btn-close">&times;</button>
            </div>
            <div class="modal-body">
                <div style="display: grid; grid-template-columns: repeat(auto-fill, minmax(200px, 1fr)); gap: 1.5rem;">
                    ${recipes.length === 0 ? '<p>This collection is empty</p>' :
            recipes.map(r => `
                        <div class="recipe-card-mini" style="background: white; border-radius: 12px; border: 1px solid var(--border); overflow: hidden;">
                            <img src="${r.image || 'https://via.placeholder.com/200x150?text=Recipe'}" style="width: 100%; height: 120px; object-fit: cover;">
                            <div style="padding: 0.75rem;">
                                <h4 style="margin: 0; font-size: 0.95rem; line-height: 1.2; height: 2.4em; overflow: hidden;">${r.title}</h4>
                                <div style="margin-top: 0.75rem; display: flex; gap: 0.5rem;">
                                    <button class="btn-primary btn-mini" onclick="viewRecipeDetails(${r.id})">View Details</button>
                                </div>
                            </div>
                        </div>
                    `).join('')}
                </div>
                <div style="margin-top: 1.5rem;">
                    <button class="btn-outline" onclick="this.closest('.modal-overlay').remove()">Back to Collections</button>
                </div>
            </div>
        </div>
    `;
    document.body.appendChild(modal);
}

// ===== RECIPE DETAILS MODAL =====
function viewRecipeDetails(recipeId) {
    const recipe = App.recipes.current.find(r => r.id === recipeId);
    if (!recipe) return;

    const modal = document.createElement('div');
    modal.className = 'modal-overlay';
    modal.style.zIndex = '12000'; // Above everything else
    modal.innerHTML = `
        <div class="modal-content" style="max-width: 600px;">
            <div class="modal-header">
                <h2>${recipe.title}</h2>
                <button onclick="this.closest('.modal-overlay').remove()" class="btn-close">&times;</button>
            </div>
            <div class="modal-body" style="max-height: 70vh; overflow-y: auto;">
                ${recipe.image ? `<img src="${recipe.image}" style="width: 100%; border-radius: 12px; margin-bottom: 1rem;">` : ''}
                
                <div class="recipe-info" style="display: flex; gap: 1rem; flex-wrap: wrap; margin-bottom: 1rem;">
                    ${recipe.readyInMinutes ? `<div class="info-item">⏱️ ${recipe.readyInMinutes} min</div>` : ''}
                    ${recipe.servings ? `<div class="info-item">🍽️ ${recipe.servings} servings</div>` : ''}
                </div>

                <h3>Ingredients</h3>
                <ul style="list-style: none; padding: 0;">
                    ${(recipe.usedIngredients || []).map(ing => `<li style="padding: 0.25rem 0; color: var(--success);">✓ ${ing.original}</li>`).join('')}
                    ${(recipe.missedIngredients || []).map(ing => `<li style="padding: 0.25rem 0; color: var(--text-dark);">+ ${ing.original}</li>`).join('')}
                </ul>
                
                <div style="margin-top: 1.5rem; display: flex; gap: 1rem;">
                    <button class="btn-primary" onclick="window.open('https://spoonacular.com/recipes/-${recipeId}', '_blank')">Full Recipe</button>
                    ${App.user.isAuthenticated ? `<button class="btn-outline" onclick="addIngredientsToShoppingList(${recipeId})">🛒 Add to List</button>` : ''}
                </div>
            </div>
        </div>
    `;
    document.body.appendChild(modal);
}

// ===== EXPORTS =====
window.loadAllUserData = loadAllUserData;
window.viewRecipeDetails = viewRecipeDetails;
window.viewShoppingList = viewShoppingList;
window.viewCollections = viewCollections;
window.viewMealPlanner = viewMealPlanner;
window.addRecipeToMealPlan = addRecipeToMealPlan;
window.viewCollectionRecipes = viewCollectionRecipes;
window.addRecipeToCollectionPrompt = addRecipeToCollectionPrompt;
window.addRecipeToCollection = addRecipeToCollection;
window.addIngredientsToShoppingList = addIngredientsToShoppingList;
window.toggleShoppingItem = toggleShoppingItem;
window.addCustomShoppingItem = addCustomShoppingItem;

// Auto-load if possible
if (App.user.isAuthenticated) {
    loadAllUserData();
}

