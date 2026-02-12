// RecipeGenie - JavaScript for fetching and displaying recipes

// Check if user is authenticated (set from template)
const isAuthenticated = typeof window.userAuthenticated !== 'undefined' ? window.userAuthenticated : false;

document.addEventListener('DOMContentLoaded', function () {
    const form = document.querySelector('.ingredients-form');
    const ingredientsInput = document.getElementById('ingredients');
    const recipesContainer = document.getElementById('recipes-container');
    const loadingSpinner = document.getElementById('loading-spinner');
    const recipesLoadingSpinner = document.getElementById('recipes-loading-spinner');
    const errorMessage = document.getElementById('error-message');

    // Handle form submission
    form.addEventListener('submit', async function (e) {
        e.preventDefault();

        const ingredients = ingredientsInput.value.trim();

        if (!ingredients) {
            showError('Please enter at least one ingredient');
            return;
        }

        // Show loading state
        showLoading();
        hideError();
        clearRecipes();

        try {
            // Get CSRF token from the form
            const csrfToken = document.querySelector('[name=csrfmiddlewaretoken]').value;

            // Prepare form data
            const formData = new FormData();
            formData.append('ingredients', ingredients);
            formData.append('csrfmiddlewaretoken', csrfToken);

            // Make API request
            const response = await fetch('/recipes/get/', {
                method: 'POST',
                credentials: 'include',
                body: formData,
                headers: {
                    'X-CSRFToken': csrfToken
                }
            });

            const data = await response.json();

            // Hide loading state
            hideLoading();

            if (data.success && data.recipes) {
                displayRecipes(data.recipes);
                // Scroll to recipes section if not already there
                setTimeout(() => {
                    const recipesSection = document.getElementById('recipes') || document.querySelector('.recipes-section');
                    if (recipesSection) {
                        recipesSection.scrollIntoView({
                            behavior: 'smooth',
                            block: 'start'
                        });
                    }
                }, 100);
            } else {
                showError(data.error || 'Failed to fetch recipes. Please try again.');
            }
        } catch (error) {
            hideLoading();
            showError('Network error: ' + error.message);
            console.error('Error fetching recipes:', error);
        }
    });

    function showLoading() {
        // Show spinner in form
        if (loadingSpinner) {
            loadingSpinner.style.display = 'block';
        }
        // Show spinner in recipes section
        if (recipesLoadingSpinner) {
            recipesLoadingSpinner.style.display = 'block';
        }
        // Clear recipes container
        if (recipesContainer) {
            recipesContainer.innerHTML = '';
        }
        // Disable submit button
        const submitButton = form.querySelector('.btn-find-recipes');
        if (submitButton) {
            submitButton.disabled = true;
            submitButton.textContent = 'Searching...';
        }
        // Scroll to recipes section to show spinner
        setTimeout(() => {
            const recipesSection = document.getElementById('recipes') || document.querySelector('.recipes-section');
            if (recipesSection) {
                recipesSection.scrollIntoView({
                    behavior: 'smooth',
                    block: 'start'
                });
            }
        }, 100);
    }

    function hideLoading() {
        // Hide spinner in form
        if (loadingSpinner) {
            loadingSpinner.style.display = 'none';
        }
        // Hide spinner in recipes section
        if (recipesLoadingSpinner) {
            recipesLoadingSpinner.style.display = 'none';
        }
        // Re-enable submit button
        const submitButton = form.querySelector('.btn-find-recipes');
        if (submitButton) {
            submitButton.disabled = false;
            submitButton.textContent = 'Find Recipes';
        }
    }

    function showError(message) {
        if (errorMessage) {
            errorMessage.textContent = message;
            errorMessage.style.display = 'block';
        } else {
            // Create error message if it doesn't exist
            const errorDiv = document.createElement('div');
            errorDiv.id = 'error-message';
            errorDiv.className = 'error-message';
            errorDiv.textContent = message;
            form.insertBefore(errorDiv, form.firstChild);
        }
    }

    function hideError() {
        if (errorMessage) {
            errorMessage.style.display = 'none';
        }
    }

    function clearRecipes() {
        if (recipesContainer) {
            recipesContainer.innerHTML = '';
        }
    }

    function displayRecipes(recipes) {
        if (!recipesContainer) return;

        if (recipes.length === 0) {
            recipesContainer.innerHTML = `
                <div class="no-recipes">
                    <p>No recipes found for your ingredients. Try different ingredients!</p>
                </div>
            `;
            return;
        }

        // Create recipe cards
        const recipesHTML = recipes.map(recipe => createRecipeCard(recipe)).join('');
        recipesContainer.innerHTML = recipesHTML;
    }

    // Make saveRecipe function available globally
    window.saveRecipe = async function (button, recipeId, recipeTitle, recipeJson) {
        if (!isAuthenticated) {
            alert('Please log in to save recipes');
            window.location.href = '/login/';
            return;
        }

        try {
            const csrfToken = document.querySelector('[name=csrfmiddlewaretoken]').value;

            // Parse recipe JSON if it's a string
            let recipe = recipeJson;
            if (typeof recipeJson === 'string') {
                recipe = JSON.parse(recipeJson.replace(/&quot;/g, '"'));
            }

            // Extract ingredients
            const usedIngredients = (recipe.usedIngredients || []).map(ing => ing.name || ing);
            const allIngredients = [...usedIngredients, ...(recipe.missedIngredients || []).map(ing => ing.name || ing)];

            const recipeData = {
                title: recipeTitle,
                description: `Recipe using ${usedIngredients.length} of your ingredients`,
                recipe_data: recipe,
                ingredients_used: allIngredients,
                source: 'spoonacular'
            };

            button.disabled = true;
            button.textContent = 'Saving...';

            const response = await fetch('/recipes/save/', {
                method: 'POST',
                credentials: 'include',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': csrfToken
                },
                body: JSON.stringify(recipeData)
            });

            const data = await response.json();

            if (data.success) {
                button.textContent = 'Saved!';
                button.style.background = '#6c757d';
            } else {
                alert('Error: ' + (data.error || 'Failed to save recipe'));
                button.disabled = false;
                button.textContent = 'Save Recipe';
            }
        } catch (error) {
            console.error('Error saving recipe:', error);
            alert('Error saving recipe. Please try again.');
            button.disabled = false;
            button.textContent = 'Save Recipe';
        }
    };

    function createRecipeCard(recipe) {
        // Format missing ingredients list
        const missingIngredients = recipe.missedIngredients || [];
        const usedIngredients = recipe.usedIngredients || [];
        const missedCount = missingIngredients.length;
        const usedCount = usedIngredients.length;

        // Create missing ingredients list
        const missingList = missingIngredients
            .map(ing => `<span class="ingredient-tag missing">${ing.name}</span>`)
            .join('');

        // Create used ingredients list
        const usedList = usedIngredients
            .map(ing => `<span class="ingredient-tag used">${ing.name}</span>`)
            .join('');

        // Recipe image URL (Spoonacular provides image URLs)
        const imageUrl = recipe.image || 'https://via.placeholder.com/300x200?text=No+Image';

        // Recipe URL (link to Spoonacular recipe page)
        const recipeUrl = `https://spoonacular.com/recipes/${recipe.title.replace(/\s+/g, '-').toLowerCase()}-${recipe.id}`;

        return `
            <div class="recipe-card">
                <div class="recipe-image">
                    <img src="${imageUrl}" alt="${recipe.title}" loading="lazy">
                </div>
                <div class="recipe-content">
                    <h3 class="recipe-title">${recipe.title}</h3>
                    <div class="recipe-meta">
                        <span class="recipe-meta-item">
                            <strong>Used:</strong> ${usedCount} ingredients
                        </span>
                        ${missedCount > 0 ? `
                            <span class="recipe-meta-item">
                                <strong>Missing:</strong> ${missedCount} ingredients
                            </span>
                        ` : ''}
                    </div>
                    ${usedList ? `
                        <div class="ingredients-section">
                            <h4>Ingredients You Have:</h4>
                            <div class="ingredients-list">${usedList}</div>
                        </div>
                    ` : ''}
                    ${missingList ? `
                        <div class="ingredients-section">
                            <h4>Additional Ingredients Needed:</h4>
                            <div class="ingredients-list">${missingList}</div>
                        </div>
                    ` : ''}
                    <div class="recipe-actions">
                        <a href="${recipeUrl}" target="_blank" class="btn-view-recipe">View Full Recipe</a>
                        ${isAuthenticated ? `
                            <button onclick="saveRecipe(this, ${recipe.id}, '${recipe.title.replace(/'/g, "\\'")}', ${JSON.stringify(recipe).replace(/"/g, '&quot;')})" class="btn-save-recipe">
                                Save Recipe
                            </button>
                        ` : ''}
                    </div>
                </div>
            </div>
        `;
    }
});

