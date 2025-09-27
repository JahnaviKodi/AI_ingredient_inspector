document.addEventListener('DOMContentLoaded', () => {
    const tableBody = document.getElementById('ingredient-table-body');
    const totalCountSpan = document.getElementById('total-count');

    // Assumes database.json is in a 'backend' folder, one level up
    fetch('../backend/database.json')
        .then(response => {
            if (!response.ok) {
                throw new Error(`HTTP error! Status: ${response.status}`);
            }
            return response.json();
        })
        .then(data => {
            // Sort data alphabetically by the main ingredient key
            const sortedKeys = Object.keys(data).sort();
            
            totalCountSpan.textContent = sortedKeys.length;

            if (sortedKeys.length === 0) {
                tableBody.innerHTML = '<tr><td colspan="4">Database is empty.</td></tr>';
                return;
            }

            // Clear any existing rows
            tableBody.innerHTML = '';

            sortedKeys.forEach(key => {
                const ingredient = data[key];
                const row = document.createElement('tr');

                // --- THIS IS THE NEW LOGIC FOR POPULATING THE ROW ---

                // 1. Ingredient Name Cell
                const nameCell = document.createElement('td');
                nameCell.textContent = ingredient.name || key; // Use name, fallback to key

                // 2. Aliases Cell
                const aliasesCell = document.createElement('td');
                const aliases = ingredient.aliases || [];
                if (aliases.length > 0) {
                    // Create nice-looking badges for each alias
                    aliasesCell.innerHTML = aliases.map(alias => `<span class="alias-badge">${alias}</span>`).join(' ');
                } else {
                    aliasesCell.textContent = 'None listed.';
                }

                // 3. Benefits Cell
                const benefitsCell = document.createElement('td');
                const benefits = ingredient.benefits || [];
                if (benefits.length > 0) {
                    benefitsCell.innerHTML = `<ul>${benefits.map(b => `<li>${b}</li>`).join('')}</ul>`;
                } else {
                    benefitsCell.textContent = 'None listed.';
                }

                // 4. Disadvantages Cell
                const disadvantagesCell = document.createElement('td');
                const disadvantages = ingredient.disadvantages || [];
                if (disadvantages.length > 0) {
                    disadvantagesCell.innerHTML = `<ul>${disadvantages.map(d => `<li>${d}</li>`).join('')}</ul>`;
                } else {
                    disadvantagesCell.textContent = 'None listed.';
                }
                
                row.appendChild(nameCell);
                row.appendChild(aliasesCell);
                row.appendChild(benefitsCell);
                row.appendChild(disadvantagesCell);

                tableBody.appendChild(row);
            });
        })
        .catch(error => {
            console.error('Error fetching or parsing database.json:', error);
            totalCountSpan.textContent = '0';
            tableBody.innerHTML = `<tr><td colspan="4">Error loading database: ${error.message}</td></tr>`;
        });
});