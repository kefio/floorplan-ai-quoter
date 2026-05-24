class FloorplanAnalyzer {
    constructor() {
        this.form = document.getElementById('uploadForm');
        this.resultContainer = document.querySelector('.results-container');
        this.csrfToken = this.getCookie('csrftoken');
        this.initializeEventListeners();
    }

    getCookie(name) {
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

    initializeEventListeners() {
        this.form.addEventListener('submit', (e) => this.handleSubmit(e));
    }

    async handleSubmit(e) {
        e.preventDefault();  // Prevenire il comportamento predefinito del form
        const formData = new FormData(this.form);
        
        try {
            this.showLoading();
            
            const response = await fetch('/dwg2quotation/upload/', {  // Assicurati che questo URL sia corretto
                method: 'POST',
                body: formData,
                headers: {
                    'X-CSRFToken': this.csrfToken
                }
            });

            const data = await response.json();
            
            if (response.ok) {
                this.displayResults(data.data);
            } else {
                this.showError(data.message);
            }
        } catch (error) {
            this.showError('Si è verificato un errore durante l\'elaborazione');
        } finally {
            this.hideLoading();
        }
    }

    showLoading() {
        this.resultContainer.innerHTML = `
            <div class="text-center py-5">
                <div class="spinner-border text-primary" role="status">
                    <span class="visually-hidden">Caricamento...</span>
                </div>
                <p class="mt-2">Analisi in corso...</p>
            </div>
        `;
    }

    hideLoading() {
        // Il contenuto verrà sostituito dai risultati
    }

    showError(message) {
        const alertHtml = `
            <div class="alert alert-danger" role="alert">
                ${message}
            </div>
        `;
        this.resultContainer.innerHTML = alertHtml;
    }

    displayResults(data) {
        const resultsHtml = `
            <div class="card-header bg-white">
                <h4 class="mb-0 results-header">Analisi AI della Planimetria</h4>
            </div>
            <div class="card-body">
                <div class="row mb-4">
                    <div class="col-md-4">
                        <h5 class="border-bottom pb-2">Progetto Architetto</h5>
                        <img src="${data.original_image}" class="img-fluid architect-plan" alt="Progetto Architetto">
                    </div>
                    <div class="col-md-8">
                        <h5 class="border-bottom pb-2">Elaborazione AI</h5>
                        <img src="${data.processed_image}" class="img-fluid ai-processed-image" alt="Elaborazione AI">
                    </div>
                </div>
                
                ${this.renderGroupedPredictions(data.grouped_predictions)}
                ${this.renderDetailedPredictions(data.analysis_results.predictions)}
            </div>
        `;
        
        this.resultContainer.innerHTML = resultsHtml;
    }

    renderGroupedPredictions(grouped) {
        const items = Object.entries(grouped).map(([name, count]) => `
            <div class="col-md-4 mb-3">
                <div class="d-flex justify-content-between align-items-center p-3 bg-white rounded shadow-sm">
                    <span>${name}</span>
                    <span class="badge bg-primary rounded-pill">${count}</span>
                </div>
            </div>
        `).join('');

        return `
            <div class="mt-4 prediction-details">
                <h5 class="results-header">Riepilogo Elementi Rilevati</h5>
                <div class="row">
                    ${items}
                </div>
            </div>
        `;
    }

    renderDetailedPredictions(predictions) {
        const items = predictions.map(pred => `
            <li class="list-group-item prediction-item">
                <div class="d-flex justify-content-between align-items-center mb-2">
                    <h6 class="mb-0">${pred.class}</h6>
                    <span class="badge confidence-badge">Confidenza: ${pred.confidence.toFixed(2)}</span>
                </div>
                <div class="d-flex gap-2 mt-2">
                    <span class="badge coordinates-badge">
                        <i class="fas fa-map-marker-alt me-1"></i> Coordinate: ${pred.x}, ${pred.y}
                    </span>
                    <span class="badge dimensions-badge">
                        <i class="fas fa-expand-arrows-alt me-1"></i> Dimensioni: ${pred.width}x${pred.height}
                    </span>
                </div>
            </li>
        `).join('');

        return `
            <div class="mt-4 prediction-details">
                <h5 class="results-header">Dettagli Rilevamento</h5>
                <ul class="list-group">
                    ${items}
                </ul>
            </div>
        `;
    }
}

document.addEventListener('DOMContentLoaded', () => {
    new FloorplanAnalyzer();
});
