// DOM Elements
const sidebar = document.querySelector('.sidebar');
const menuToggle = document.createElement('button');
const navItems = document.querySelectorAll('.nav-item');
const searchInput = document.querySelector('.search-bar input');
const kpiCards = document.querySelectorAll('.kpi-card');

// Create and add mobile menu toggle button
menuToggle.className = 'menu-toggle';
menuToggle.innerHTML = `
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
        <line x1="3" y1="12" x2="21" y2="12"></line>
        <line x1="3" y1="6" x2="21" y2="6"></line>
        <line x1="3" y1="18" x2="21" y2="18"></line>
    </svg>
`;
document.body.appendChild(menuToggle);

// Mobile menu toggle functionality
menuToggle.addEventListener('click', () => {
    sidebar.classList.toggle('open');
});

// Close sidebar when clicking outside on mobile
document.addEventListener('click', (e) => {
    if (window.innerWidth <= 768) {
        if (!sidebar.contains(e.target) && !menuToggle.contains(e.target)) {
            sidebar.classList.remove('open');
        }
    }
});

// Navigation item click handling
navItems.forEach(item => {
    item.addEventListener('click', (e) => {
        e.preventDefault();
        
        // Remove active class from all items
        navItems.forEach(nav => nav.classList.remove('active'));
        
        // Add active class to clicked item
        item.classList.add('active');
        
        // Close sidebar on mobile after selection
        if (window.innerWidth <= 768) {
            sidebar.classList.remove('open');
        }
    });
});

// Search functionality
searchInput.addEventListener('input', (e) => {
    const searchTerm = e.target.value.toLowerCase();
    
    // Filter transaction table rows based on search
    const tableRows = document.querySelectorAll('.transaction-table tbody tr');
    
    tableRows.forEach(row => {
        const rowText = row.textContent.toLowerCase();
        if (rowText.includes(searchTerm)) {
            row.style.display = '';
        } else {
            row.style.display = 'none';
        }
    });
});

// KPI card hover animation enhancement
kpiCards.forEach(card => {
    card.addEventListener('mouseenter', () => {
        card.style.transform = 'translateY(-4px) scale(1.02)';
    });
    
    card.addEventListener('mouseleave', () => {
        card.style.transform = 'translateY(0) scale(1)';
    });
});

// Handle window resize for responsive behavior
let resizeTimer;
window.addEventListener('resize', () => {
    clearTimeout(resizeTimer);
    resizeTimer = setTimeout(() => {
        if (window.innerWidth > 768) {
            sidebar.classList.remove('open');
        }
    }, 250);
});

// Add number animation for KPI values
function animateValue(element, start, end, duration) {
    const startTime = performance.now();
    const isCurrency = element.textContent.includes('$');
    const isPercentage = element.textContent.includes('%');
    
    function update(currentTime) {
        const elapsed = currentTime - startTime;
        const progress = Math.min(elapsed / duration, 1);
        
        const easeOutQuart = 1 - Math.pow(1 - progress, 4);
        const current = start + (end - start) * easeOutQuart;
        
        if (isCurrency) {
            element.textContent = '$' + Math.floor(current).toLocaleString();
        } else if (isPercentage) {
            element.textContent = current.toFixed(1) + '%';
        } else {
            element.textContent = Math.floor(current).toLocaleString();
        }
        
        if (progress < 1) {
            requestAnimationFrame(update);
        }
    }
    
    requestAnimationFrame(update);
}

// Animate KPI values on page load
document.addEventListener('DOMContentLoaded', () => {
    const kpiValues = document.querySelectorAll('.kpi-value');
    
    kpiValues.forEach((value, index) => {
        const text = value.textContent;
        let numericValue;
        
        if (text.includes('$')) {
            numericValue = parseFloat(text.replace(/[$,]/g, ''));
        } else if (text.includes('%')) {
            numericValue = parseFloat(text.replace('%', ''));
        } else {
            numericValue = parseFloat(text.replace(/,/g, ''));
        }
        
        // Start from 0 and animate to the actual value
        setTimeout(() => {
            animateValue(value, 0, numericValue, 1500);
        }, index * 200);
    });
});

// Add click-to-copy functionality for order IDs
const orderIds = document.querySelectorAll('.transaction-table td:first-child');
orderIds.forEach(orderId => {
    orderId.style.cursor = 'pointer';
    orderId.title = 'Click to copy';
    
    orderId.addEventListener('click', () => {
        const text = orderId.textContent;
        navigator.clipboard.writeText(text).then(() => {
            const originalText = orderId.textContent;
            orderId.textContent = 'Đã sao chép!';
            orderId.style.color = 'var(--success-color)';
            
            setTimeout(() => {
                orderId.textContent = originalText;
                orderId.style.color = '';
            }, 1000);
        });
    });
});

// Status filter functionality
const statusFilters = document.createElement('div');
statusFilters.className = 'status-filters';
statusFilters.style.cssText = `
    display: flex;
    gap: 0.5rem;
    margin-bottom: 1rem;
    flex-wrap: wrap;
`;

const filters = [
    { label: 'Tất cả', value: 'all' },
    { label: 'Thành công', value: 'success' },
    { label: 'Đang xử lý', value: 'processing' },
    { label: 'Hủy', value: 'cancelled' }
];

filters.forEach(filter => {
    const button = document.createElement('button');
    button.textContent = filter.label;
    button.className = 'filter-btn';
    button.dataset.filter = filter.value;
    button.style.cssText = `
        padding: 0.5rem 1rem;
        border: 1px solid var(--border-color);
        background: var(--card-bg);
        border-radius: 6px;
        cursor: pointer;
        font-size: 0.875rem;
        transition: all 0.2s ease;
    `;
    
    button.addEventListener('click', () => {
        // Update active state
        document.querySelectorAll('.filter-btn').forEach(btn => {
            btn.style.background = 'var(--card-bg)';
            btn.style.borderColor = 'var(--border-color)';
        });
        button.style.background = 'var(--primary-color)';
        button.style.color = 'white';
        button.style.borderColor = 'var(--primary-color)';
        
        // Filter table rows
        const rows = document.querySelectorAll('.transaction-table tbody tr');
        rows.forEach(row => {
            const statusSpan = row.querySelector('.status');
            const status = statusSpan ? statusSpan.classList[1] : '';
            
            if (filter.value === 'all' || status === filter.value) {
                row.style.display = '';
            } else {
                row.style.display = 'none';
            }
        });
    });
    
    statusFilters.appendChild(button);
});

// Insert filters before the table
const tableContainer = document.querySelector('.table-container');
const sectionHeader = document.querySelector('.transaction-section .section-header');
sectionHeader.appendChild(statusFilters);

// Set initial active filter
statusFilters.querySelector('[data-filter="all"]').click();
