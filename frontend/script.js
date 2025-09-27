document.addEventListener('DOMContentLoaded', () => {
    const uploadView = document.getElementById('upload-view');
    const loadingView = document.getElementById('loading-view');
    const resultsView = document.getElementById('results-view');
    const imageInput = document.getElementById('image-input');
    const resetButton = document.getElementById('reset-button');
    const imagePreview = document.getElementById('image-preview');
    const ingredientButtonsContainer = document.getElementById('ingredient-buttons-container');
    const detailsViewContainer = document.getElementById('details-view-container');
    const errorContainer = document.getElementById('error-container');
    const backendUrl = 'http://127.0.0.1:5001/analyze_image';

    function showView(viewToShow) {
        uploadView.style.display = 'none';
        loadingView.style.display = 'none';
        resultsView.style.display = 'none';
        viewToShow.style.display = viewToShow === loadingView ? 'flex' : 'block';
    }

    resetButton.addEventListener('click', () => {
        imageInput.click();
    });

    imageInput.addEventListener('change', () => {
        const file = imageInput.files[0];
        if (file) {
            handleFileAnalysis(file);
        }
    });
    
    const dropZone = document.getElementById('drop-zone');
    ['dragenter', 'dragover', 'dragleave', 'drop'].forEach(eventName => dropZone.addEventListener(eventName, e => e.preventDefault()));
    ['dragenter', 'dragover'].forEach(eventName => dropZone.addEventListener(eventName, () => dropZone.classList.add('drag-over')));
    ['dragleave', 'drop'].forEach(eventName => dropZone.addEventListener(eventName, () => dropZone.classList.remove('drag-over')));
    dropZone.addEventListener('drop', (e) => {
        const file = e.dataTransfer.files[0];
        if (file) handleFileAnalysis(file);
    });

    async function handleFileAnalysis(file) {
        showView(loadingView);
        const reader = new FileReader();
        reader.onload = e => { imagePreview.src = e.target.result; };
        reader.readAsDataURL(file);

        const formData = new FormData();
        formData.append('file', file);

        const controller = new AbortController();
        const timeoutId = setTimeout(() => controller.abort(), 180000); // 3-minute timeout

        try {
            const response = await fetch(backendUrl, { method: 'POST', body: formData, signal: controller.signal });
            clearTimeout(timeoutId);
            if (!response.ok) {
                const errData = await response.json().catch(() => null);
                throw new Error(errData?.error || `Server responded with status ${response.status}`);
            }
            const data = await response.json();
            displayAnalysis(data);
            showView(resultsView);
        } catch (error) {
            clearTimeout(timeoutId);
            displayError(error.name === 'AbortError' ? new Error("The analysis took too long and timed out.") : error);
            showView(resultsView);
        }
    }

    function displayAnalysis(data) {
        errorContainer.style.display = 'none';
        displayMetrics(data.metrics);
        populateIngredientButtons(data.ingredients);
        if (data.ingredients && data.ingredients.length > 0) {
            displayIngredientDetails(data.ingredients[0]);
        } else {
            detailsViewContainer.innerHTML = '';
            errorContainer.textContent = 'No ingredients could be recognized in the database.';
            errorContainer.style.display = 'block';
        }
    }

    // ### MODIFIED FUNCTION ###
    function displayMetrics(metrics = {}) {
        document.getElementById('total-ingredients-stat').textContent = metrics.total_ingredients_found || '0';
        document.getElementById('high-risk-stat').textContent = metrics.high_risk_count || '0';
        document.getElementById('medium-risk-stat').textContent = metrics.medium_risk_count || '0';
        document.getElementById('low-risk-stat').textContent = metrics.low_risk_count || '0';

        // Display Dietary Information with attractive icons and text
        const dietaryStatEl = document.getElementById('dietary-type-stat');
        const dietaryType = metrics.dietary_type || 'Uncertain';
        let dietaryContentHtml = `
            <i class="fas fa-question-circle uncertain-icon" title="Dietary type could not be determined."></i>
            <span class="dietary-text">Uncertain</span>`; // Fallback

        if (dietaryType.toLowerCase().includes('non-veg')) {
            dietaryContentHtml = `
                <i class="fas fa-drumstick-bite non-veg-icon" title="Contains Non-Vegetarian Ingredients"></i>
                <span class="dietary-text">Non-Vegetarian</span>`;
        } else if (dietaryType.toLowerCase().includes('veg')) {
            dietaryContentHtml = `
                <i class="fas fa-leaf veg-icon" title="Vegetarian Friendly"></i>
                <span class="dietary-text">Vegetarian</span>`;
        }
        dietaryStatEl.innerHTML = dietaryContentHtml;

        // Display Sugar Summary with attractive icons
        const sugarSummaryEl = document.getElementById('sugar-summary-stat');
        const sugarText = metrics.sugar_summary || 'Not analyzed';
        let sugarIconHtml = `<span class="sugar-icon"><i class="fas fa-cube"></i></span>`; // Default: sugar cube

        // Check for keywords to determine high or low sugar
        if (sugarText.toLowerCase().match(/multiple|high in|many|several forms|contains added/)) {
            sugarIconHtml = `<span class="sugar-icon high-sugar"><i class="fas fa-candy-cane"></i></span>`;
        } else if (sugarText.toLowerCase().match(/low in|no added|sugar-free/)) {
            sugarIconHtml = `<span class="sugar-icon low-sugar"><i class="fas fa-check-circle"></i></span>`;
        }
        sugarSummaryEl.innerHTML = `${sugarIconHtml}<span class="compound-text">${sugarText}</span>`;
    }

    function populateIngredientButtons(ingredients = []) {
        ingredientButtonsContainer.innerHTML = '';
        ingredients.forEach(ingredient => {
            const button = document.createElement('button');
            button.className = `ingredient-btn risk-${ingredient.risk || 1}`;
            button.dataset.name = ingredient.name;
            if (ingredient.is_new) {
                button.classList.add('newly-researched');
                button.title = 'This ingredient was researched live by AI.';
            }
            const icon = document.createElement('i');
            icon.className = ingredient.risk === 3 ? 'fas fa-exclamation-circle' : ingredient.risk === 2 ? 'fas fa-exclamation-triangle' : 'fas fa-check-circle';
            button.appendChild(icon);
            button.appendChild(document.createTextNode(` ${ingredient.name}`));
            button.addEventListener('click', () => displayIngredientDetails(ingredient));
            ingredientButtonsContainer.appendChild(button);
        });
    }

    function displayIngredientDetails(ingredient) {
        document.querySelectorAll('.ingredient-btn').forEach(btn => btn.classList.remove('active'));
        document.querySelector(`.ingredient-btn[data-name="${CSS.escape(ingredient.name)}"]`)?.classList.add('active');
        detailsViewContainer.innerHTML = createDetailCardHTML(ingredient);
    }

    function createDetailCardHTML(details) {
        const riskMap = { 1: 'LOW RISK', 2: 'MEDIUM RISK', 3: 'HIGH RISK' };
        const riskText = riskMap[details.risk] || 'UNKNOWN';
        const benefitsList = (details.benefits || []).map(b => `<li>${b}</li>`).join('') || '<li>None listed</li>';
        const disadvantagesList = (details.disadvantages || []).map(d => `<li>${d}</li>`).join('') || '<li>None listed</li>';
        const newBadge = details.is_new ? '<span class="new-badge"><i class="fas fa-magic"></i> AI-Researched</span>' : '';
        return `<div class="result-card"><div class="card-header"><h3>${details.name || 'Unknown'} ${newBadge}</h3><span class="risk-pill risk-${details.risk || 1}">${riskText}</span></div><div class="card-body"><p>${details.description || 'No description available.'}</p><div class="pros-cons-container"><div class="pros"><strong>Benefits</strong><ul>${benefitsList}</ul></div><div class="cons"><strong>Considerations</strong><ul>${disadvantagesList}</ul></div></div></div></div>`;
    }

    function displayError(error) {
        displayMetrics({});
        ingredientButtonsContainer.innerHTML = '';
        detailsViewContainer.innerHTML = '';
        errorContainer.textContent = `Analysis failed: ${error.message}`;
        errorContainer.style.display = 'block';
    }

    showView(uploadView);
});