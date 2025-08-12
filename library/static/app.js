document.addEventListener('DOMContentLoaded', () => {
    const scrapeBtn = document.getElementById('scrapeBtn');
    const mediaTypeEl = document.getElementById('mediaType');
    const tmdbIdEl = document.getElementById('tmdbId');
    const resultEl = document.getElementById('result');
    const errorEl = document.getElementById('error');
    const loadingEl = document.getElementById('loading');

    scrapeBtn.addEventListener('click', async () => {
        const mediaType = mediaTypeEl.value;
        const tmdbId = tmdbIdEl.value;

        if (!tmdbId) {
            errorEl.textContent = 'Please enter a TMDB ID.';
            errorEl.style.display = 'block';
            return;
        }

        // Reset UI
        resultEl.textContent = '';
        errorEl.style.display = 'none';
        loadingEl.style.display = 'block';

        try {
            const response = await fetch(`/api/v1/scrape/${mediaType}/${tmdbId}`);
            
            if (!response.ok) {
                const errorData = await response.json();
                throw new Error(errorData.detail || `HTTP error! status: ${response.status}`);
            }

            const data = await response.json();
            resultEl.textContent = JSON.stringify(data, null, 2);

        } catch (e) {
            errorEl.textContent = `Error: ${e.message}`;
            errorEl.style.display = 'block';
        } finally {
            loadingEl.style.display = 'none';
        }
    });
});
