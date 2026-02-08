document.addEventListener('DOMContentLoaded', function() {
    const chartCanvas = document.getElementById('salesChart');
    
    if (chartCanvas) {
        // Extraemos los datos que guardamos en los atributos "data-" del HTML
        const labels = JSON.parse(chartCanvas.getAttribute('data-labels'));
        const values = JSON.parse(chartCanvas.getAttribute('data-values'));

        new Chart(chartCanvas, {
            type: 'line',
            data: {
                labels: labels,
                datasets: [{
                    label: 'Ventas ($)',
                    data: values,
                    borderColor: '#0d6efd',
                    backgroundColor: 'rgba(13, 110, 253, 0.05)',
                    borderWidth: 3,
                    fill: true,
                    tension: 0.4,
                    pointRadius: 4,
                    pointBackgroundColor: '#FFF',
                    pointBorderColor: '#0d6efd',
                    pointBorderWidth: 2
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                scales: {
                    y: { 
                        beginAtZero: true, 
                        grid: { color: '#f8f9fa' },
                        ticks: { font: { size: 10 } }
                    },
                    x: { 
                        grid: { display: false },
                        ticks: { font: { size: 10 } }
                    }
                },
                plugins: { 
                    legend: { display: false } 
                }
            }
        });
    }
});