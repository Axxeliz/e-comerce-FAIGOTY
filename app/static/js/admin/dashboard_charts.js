document.addEventListener('DOMContentLoaded', function() {
    const chartCanvas = document.getElementById('salesChart');
    
    if (chartCanvas) {
        // Extraemos los datos
        const labels = JSON.parse(chartCanvas.getAttribute('data-labels') || '[]');
        const values = JSON.parse(chartCanvas.getAttribute('data-values') || '[]');

        new Chart(chartCanvas, {
            type: 'line',
            data: {
                labels: labels,
                datasets: [{
                    label: 'Ventas',
                    data: values,
                    borderColor: '#9b59b6', // Color Lavanda Faigothy
                    backgroundColor: 'rgba(155, 89, 182, 0.1)', // Relleno suave
                    borderWidth: 3,
                    fill: true,
                    tension: 0.4,
                    pointRadius: 4,
                    pointBackgroundColor: '#FFF',
                    pointBorderColor: '#9b59b6',
                    pointBorderWidth: 2,
                    pointHoverRadius: 6
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                scales: {
                    y: { 
                        beginAtZero: true, 
                        grid: { color: '#f8f9fa' },
                        ticks: { 
                            font: { size: 10 },
                            // Formato abreviado (1M, 500k)
                            callback: function(value) {
                                if (value >= 1000000) return (value/1000000).toFixed(1) + 'M';
                                if (value >= 1000) return (value/1000).toFixed(0) + 'k';
                                return value;
                            }
                        }
                    },
                    x: { 
                        grid: { display: false },
                        ticks: { font: { size: 10 } }
                    }
                },
                plugins: { 
                    legend: { display: false },
                    tooltip: {
                        backgroundColor: '#2c3e50',
                        padding: 10,
                        cornerRadius: 8,
                        callbacks: {
                            label: function(context) {
                                let label = context.dataset.label || '';
                                if (label) {
                                    label += ': ';
                                }
                                if (context.parsed.y !== null) {
                                    // Formato Guaraníes
                                    label += new Intl.NumberFormat('es-PY', { style: 'currency', currency: 'PYG' }).format(context.parsed.y);
                                }
                                return label;
                            }
                        }
                    }
                }
            }
        });
    }
});