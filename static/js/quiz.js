// Handle Quiz Answer Selection
document.addEventListener('DOMContentLoaded', function() {
    const radioButtons = document.querySelectorAll('input[name="answer"]');
    const submitBtn = document.getElementById('submit-btn');
    
    if (radioButtons.length > 0 && submitBtn) {
        radioButtons.forEach(radio => {
            radio.addEventListener('change', () => {
                submitBtn.disabled = false;
                submitBtn.style.opacity = "1";
                submitBtn.style.cursor = "pointer";
            });
        });
    }
    
    // Add keyboard navigation (1-4 keys for options)
    document.addEventListener('keydown', function(e) {
        const key = e.key;
        const optionIndex = parseInt(key) - 1;
        
        if (optionIndex >= 0 && optionIndex <= 3) {
            const options = document.querySelectorAll('.option-radio');
            if (options[optionIndex]) {
                options[optionIndex].checked = true;
                const event = new Event('change');
                options[optionIndex].dispatchEvent(event);
            }
        }
        
        // Enter key to submit
        if (key === 'Enter' && submitBtn && !submitBtn.disabled) {
            submitBtn.click();
        }
    });
    
    // Handle category selection loader
    const categoryLinks = document.querySelectorAll('.category-link, .category-btn');
    const loader = document.getElementById('loader');
    
    categoryLinks.forEach(link => {
        link.addEventListener('click', function(e) {
            if (loader) {
                loader.removeAttribute('hidden');
                loader.style.display = 'flex';
            }
            
            const nameSpan = this.querySelector('.category-name');
            if (nameSpan) {
                nameSpan.innerText = "Generating questions...";
            }
            this.style.pointerEvents = "none";
            this.style.opacity = "0.6";
        });
    });
});