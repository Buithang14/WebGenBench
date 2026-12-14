// Analytics Dashboard JavaScript

document.addEventListener('DOMContentLoaded', function() {
    // Mobile menu toggle
    const menuToggle = document.querySelector('.menu-toggle');
    const sidebar = document.querySelector('.sidebar');
    const overlay = document.querySelector('.overlay');
    
    // Create menu toggle button
    if (!menuToggle) {
        const toggleBtn = document.createElement('button');
        toggleBtn.className = 'menu-toggle';
        toggleBtn.innerHTML = `
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <line x1="3" y1="12" x2="21" y2="12"></line>
                <line x1="3" y1="6" x2="21" y2="6"></line>
                <line x1="3" y1="18" x2="21" y2="18"></line>
            </svg>
        `;
        document.body.appendChild(toggleBtn);
        
        toggleBtn.addEventListener('click', function() {
            sidebar.classList.toggle('open');
            overlay.classList.toggle('active');
        });
    }
    
    // Create overlay
    if (!overlay) {
        const overlayDiv = document.createElement('div');
        overlayDiv.className = 'overlay';
        document.body.appendChild(overlayDiv);
        
        overlayDiv.addEventListener('click', function() {
            sidebar.classList.remove('open');
            overlayDiv.classList.remove('active');
        });
    }
    
    // Navigation active state
    const navItems = document.querySelectorAll('.nav-item');
    navItems.forEach(item => {
        item.addEventListener('click', function(e) {
            e.preventDefault();
            navItems.forEach(nav => nav.classList.remove('active'));
            this.classList.add('active');
            
            // Close mobile menu after click
            if (window.innerWidth <= 768) {
                sidebar.classList.remove('open');
                document.querySelector('.overlay').classList.remove('active');
            }
        });
    });
    
    // Search functionality
    const searchInput = document.querySelector('.search-input');
    if (searchInput) {
        searchInput.addEventListener('input', function(e) {
            const searchTerm = e.target.value.toLowerCase();
            console.log('Searching for:', searchTerm);
            // Add search logic here
        });
    }
    
    // Chart filter
    const chartFilter = document.querySelector('.chart-filter');
    if (chartFilter) {
        chartFilter.addEventListener('change', function(e) {
            const period = e.target.value;
            console.log('Filtering chart by:', period);
            updateChart(period);
        });
    }
    
    // View all button
    const viewAllBtn = document.querySelector('.view-all-btn');
    if (viewAllBtn) {
        viewAllBtn.addEventListener('click', function() {
            alert('Xem tất cả giao dịch - Tính năng này sẽ được triển khai sau');
        });
    }
    
    // Initialize chart
    initChart();
    
    // Add hover effects to KPI cards
    const kpiCards = document.querySelectorAll('.kpi-card');
    kpiCards.forEach(card => {
        card.addEventListener('mouseenter', function() {
            this.style.transform = 'translateY(-4px)';
        });
        card.addEventListener('mouseleave', function() {
            this.style.transform = 'translateY(0)';
        });
    });
});

// Simple bar chart implementation (without external libraries)
function initChart() {
    const canvas = document.getElementById('revenueChart');
    if (!canvas) return;
    
    const ctx = canvas.getContext('2d');
    
    // Set canvas size
    const container = canvas.parentElement;
    canvas.width = container.offsetWidth;
    canvas.height = container.offsetHeight;
    
    // Chart data
    const data = [
        { label: 'T2', value: 4500 },
        { label: 'T3', value: 6200 },
        { label: 'T4', value: 5800 },
        { label: 'T5', value: 7100 },
        { label: 'T6', value: 8900 },
        { label: 'T7', value: 6500 },
        { label: 'CN', value: 4200 }
    ];
    
    const maxValue = Math.max(...data.map(d => d.value));
    const padding = 40;
    const chartWidth = canvas.width - padding * 2;
    const chartHeight = canvas.height - padding * 2;
    const barWidth = chartWidth / data.length * 0.6;
    const barGap = chartWidth / data.length * 0.4;
    
    // Clear canvas
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    
    // Draw grid lines
    ctx.strokeStyle = '#e5e7eb';
    ctx.lineWidth = 1;
    
    for (let i = 0; i <= 5; i++) {
        const y = padding + (chartHeight / 5) * i;
        ctx.beginPath();
        ctx.moveTo(padding, y);
        ctx.lineTo(canvas.width - padding, y);
        ctx.stroke();
        
        // Draw y-axis labels
        ctx.fillStyle = '#6b7280';
        ctx.font = '12px sans-serif';
        ctx.textAlign = 'right';
        const value = Math.round(maxValue - (maxValue / 5) * i);
        ctx.fillText('$' + (value / 1000).toFixed(1) + 'k', padding - 10, y + 4);
    }
    
    // Draw bars
    data.forEach((item, index) => {
        const x = padding + index * (barWidth + barGap) + barGap / 2;
        const barHeight = (item.value / maxValue) * chartHeight;
        const y = padding + chartHeight - barHeight;
        
        // Create gradient
        const gradient = ctx.createLinearGradient(x, y, x, y + barHeight);
        gradient.addColorStop(0, '#6366f1');
        gradient.addColorStop(1, '#8b5cf6');
        
        // Draw bar
        ctx.fillStyle = gradient;
        ctx.beginPath();
        ctx.roundRect(x, y, barWidth, barHeight, [8, 8, 0, 0]);
        ctx.fill();
        
        // Draw x-axis labels
        ctx.fillStyle = '#6b7280';
        ctx.font = '12px sans-serif';
        ctx.textAlign = 'center';
        ctx.fillText(item.label, x + barWidth / 2, canvas.height - padding + 20);
        
        // Draw value on top of bar
        ctx.fillStyle = '#1a1a2e';
        ctx.font = 'bold 11px sans-serif';
        ctx.fillText('$' + (item.value / 1000).toFixed(1) + 'k', x + barWidth / 2, y - 8);
    });
}

// Update chart based on filter
function updateChart(period) {
    const canvas = document.getElementById('revenueChart');
    if (!canvas) return;
    
    // Simulate different data based on period
    let data;
    switch(period) {
        case '7 ngày qua':
            data = [
                { label: 'T2', value: 4500 },
                { label: 'T3', value: 6200 },
                { label: 'T4', value: 5800 },
                { label: 'T5', value: 7100 },
                { label: 'T6', value: 8900 },
                { label: 'T7', value: 6500 },
                { label: 'CN', value: 4200 }
            ];
            break;
        case '30 ngày qua':
            data = [
                { label: 'Tuần 1', value: 28000 },
                { label: 'Tuần 2', value: 32000 },
                { label: 'Tuần 3', value: 35000 },
                { label: 'Tuần 4', value: 38000 }
            ];
            break;
        case '90 ngày qua':
            data = [
                { label: 'Tháng 1', value: 95000 },
                { label: 'Tháng 2', value: 112000 },
                { label: 'Tháng 3', value: 128000 }
            ];
            break;
        default:
            data = [
                { label: 'T2', value: 4500 },
                { label: 'T3', value: 6200 },
                { label: 'T4', value: 5800 },
                { label: 'T5', value: 7100 },
                { label: 'T6', value: 8900 },
                { label: 'T7', value: 6500 },
                { label: 'CN', value: 4200 }
            ];
    }
    
    drawChart(canvas, data);
}

// Draw chart with given data
function drawChart(canvas, data) {
    const ctx = canvas.getContext('2d');
    const container = canvas.parentElement;
    canvas.width = container.offsetWidth;
    canvas.height = container.offsetHeight;
    
    const maxValue = Math.max(...data.map(d => d.value));
    const padding = 40;
    const chartWidth = canvas.width - padding * 2;
    const chartHeight = canvas.height - padding * 2;
    const barWidth = chartWidth / data.length * 0.6;
    const barGap = chartWidth / data.length * 0.4;
    
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    
    // Draw grid lines
    ctx.strokeStyle = '#e5e7eb';
    ctx.lineWidth = 1;
    
    for (let i = 0; i <= 5; i++) {
        const y = padding + (chartHeight / 5) * i;
        ctx.beginPath();
        ctx.moveTo(padding, y);
        ctx.lineTo(canvas.width - padding, y);
        ctx.stroke();
        
        ctx.fillStyle = '#6b7280';
        ctx.font = '12px sans-serif';
        ctx.textAlign = 'right';
        const value = Math.round(maxValue - (maxValue / 5) * i);
        ctx.fillText('$' + formatNumber(value), padding - 10, y + 4);
    }
    
    // Draw bars
    data.forEach((item, index) => {
        const x = padding + index * (barWidth + barGap) + barGap / 2;
        const barHeight = (item.value / maxValue) * chartHeight;
        const y = padding + chartHeight - barHeight;
        
        const gradient = ctx.createLinearGradient(x, y, x, y + barHeight);
        gradient.addColorStop(0, '#6366f1');
        gradient.addColorStop(1, '#8b5cf6');
        
        ctx.fillStyle = gradient;
        ctx.beginPath();
        ctx.roundRect(x, y, barWidth, barHeight, [8, 8, 0, 0]);
        ctx.fill();
        
        ctx.fillStyle = '#6b7280';
        ctx.font = '12px sans-serif';
        ctx.textAlign = 'center';
        ctx.fillText(item.label, x + barWidth / 2, canvas.height - padding + 20);
        
        ctx.fillStyle = '#1a1a2e';
        ctx.font = 'bold 11px sans-serif';
        ctx.fillText('$' + formatNumber(item.value), x + barWidth / 2, y - 8);
    });
}

// Format number for display
function formatNumber(num) {
    if (num >= 1000) {
        return (num / 1000).toFixed(1) + 'k';
    }
    return num.toString();
}

// Handle window resize
window.addEventListener('resize', function() {
    initChart();
});

// Add smooth scroll behavior
document.querySelectorAll('a[href^="#"]').forEach(anchor => {
    anchor.addEventListener('click', function(e) {
        e.preventDefault();
        const target = document.querySelector(this.getAttribute('href'));
        if (target) {
            target.scrollIntoView({
                behavior: 'smooth'
            });
        }
    });
});
