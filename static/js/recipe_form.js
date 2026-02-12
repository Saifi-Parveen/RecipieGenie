// Recipe Form Handler
let stepCount = 1;

function addIngredient() {
    const container = document.getElementById('ingredients-container');
    const row = document.createElement('div');
    row.className = 'ingredient-row';
    row.innerHTML = `
        <input type="text" placeholder="Ingredient name" class="ingredient-name" required>
        <input type="number" placeholder="Amount" class="ingredient-amount" step="0.01">
        <input type="text" placeholder="Unit (e.g., cups, grams)" class="ingredient-unit">
        <button type="button" class="remove-btn" onclick="removeIngredient(this)">×</button>
    `;
    container.appendChild(row);
}

function removeIngredient(button) {
    const row = button.closest('.ingredient-row');
    const container = document.getElementById('ingredients-container');
    if (container.children.length > 1) {
        row.remove();
    } else {
        alert('You must have at least one ingredient!');
    }
}

function addStep() {
    stepCount++;
    const container = document.getElementById('instructions-container');
    const row = document.createElement('div');
    row.className = 'instruction-row';
    row.innerHTML = `
        <div class="step-number">${stepCount}</div>
        <textarea placeholder="Describe this step in detail..." class="instruction-text" required></textarea>
        <button type="button" class="remove-btn" onclick="removeStep(this)">×</button>
    `;
    container.appendChild(row);
}

function removeStep(button) {
    const row = button.closest('.instruction-row');
    const container = document.getElementById('instructions-container');
    if (container.children.length > 1) {
        row.remove();
        renumberSteps();
    } else {
        alert('You must have at least one instruction step!');
    }
}

function renumberSteps() {
    const steps = document.querySelectorAll('.step-number');
    steps.forEach((step, index) => {
        step.textContent = index + 1;
    });
    stepCount = steps.length;
}

// Image preview
document.addEventListener('DOMContentLoaded', function () {
    const imageInput = document.getElementById('image');
    const preview = document.getElementById('image-preview');

    imageInput.addEventListener('change', function (e) {
        const file = e.target.files[0];
        if (file) {
            const reader = new FileReader();
            reader.onload = function (e) {
                preview.innerHTML = `<img src="${e.target.result}" alt="Preview">`;
            };
            reader.readAsDataURL(file);
        }
    });

    // Form submission
    const form = document.getElementById('recipe-form');
    form.addEventListener('submit', async function (e) {
        e.preventDefault();

        const formData = new FormData(form);

        // Collect ingredients as JSON
        const ingredients = [];
        document.querySelectorAll('.ingredient-row').forEach(row => {
            const name = row.querySelector('.ingredient-name').value.trim();
            const amount = row.querySelector('.ingredient-amount').value;
            const unit = row.querySelector('.ingredient-unit').value.trim();
            if (name) {
                ingredients.push({ name, amount, unit });
            }
        });

        if (ingredients.length === 0) {
            showError('Please add at least one ingredient!');
            return;
        }

        formData.set('ingredients', JSON.stringify(ingredients));

        // Collect instructions as JSON
        const instructions = [];
        document.querySelectorAll('.instruction-text').forEach(textarea => {
            const text = textarea.value.trim();
            if (text) {
                instructions.push(text);
            }
        });

        if (instructions.length === 0) {
            showError('Please add at least one instruction step!');
            return;
        }

        formData.set('instructions', JSON.stringify(instructions));

        // Show loading state
        const submitBtn = form.querySelector('.btn-submit');
        const originalText = submitBtn.textContent;
        submitBtn.textContent = '⏳ Submitting...';
        submitBtn.disabled = true;

        try {
            const response = await fetch('/create-recipe/', {
                method: 'POST',
                body: formData,
                headers: {
                    'X-CSRFToken': getCookie('csrftoken')
                }
            });

            const data = await response.json();

            if (data.success) {
                showSuccess(data.message || 'Recipe submitted successfully! Redirecting...');
                setTimeout(() => {
                    window.location.href = '/community/';
                }, 2000);
            } else {
                showError(data.error || 'Failed to submit recipe. Please try again.');
                submitBtn.textContent = originalText;
                submitBtn.disabled = false;
            }
        } catch (error) {
            console.error('Error:', error);
            showError('An error occurred. Please try again.');
            submitBtn.textContent = originalText;
            submitBtn.disabled = false;
        }
    });
});

function showSuccess(message) {
    const successDiv = document.getElementById('success-message');
    successDiv.textContent = message;
    successDiv.style.display = 'block';
    document.getElementById('error-message').style.display = 'none';
    window.scrollTo({ top: 0, behavior: 'smooth' });
}

function showError(message) {
    const errorDiv = document.getElementById('error-message');
    errorDiv.textContent = message;
    errorDiv.style.display = 'block';
    document.getElementById('success-message').style.display = 'none';
    window.scrollTo({ top: 0, behavior: 'smooth' });
}

function getCookie(name) {
    let cookieValue = null;
    if (document.cookie && document.cookie !== '') {
        const cookies = document.cookie.split(';');
        for (let i = 0; i < cookies.length; i++) {
            const cookie = cookies[i].trim();
            if (cookie.substring(0, name.length + 1) === (name + '=')) {
                cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                break;
            }
        }
    }
    return cookieValue;
}
