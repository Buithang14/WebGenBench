// DOM Elements
const menuToggle = document.querySelector('.menu-toggle');
const sidebar = document.querySelector('.sidebar');
const overlay = document.querySelector('.overlay');
const navItems = document.querySelectorAll('.nav-item');

// Create mobile menu toggle button if it doesn't exist
function createMenuToggle() {
    if (!menuToggle) {
        const toggle = document.createElement('button');
        toggle.className = 'menu-toggle';
        toggle.innerHTML = `
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <line x1="3" y1="12" x2="21" y2="12"></line>
                <line x1="3" y1="6" x2="21" y2="6"></line>
                <line x1="3" y1="18" x2="21" y2="18"></line>
            </svg>
        `;
        document.body.appendChild(toggle);
        return toggle;
    }
    return menuToggle;
}

// Create overlay if it doesn't exist
function createOverlay() {
    if (!overlay) {
        const div = document.createElement('div');
        div.className = 'overlay';
        document.body.appendChild(div);
        return div;
    }
    return overlay;
}

// Toggle sidebar
function toggleSidebar() {
    sidebar.classList.toggle('open');
    const overlayEl = createOverlay();
    overlayEl.classList.toggle('active');
}

// Close sidebar
function closeSidebar() {
    sidebar.classList.remove('open');
    const overlayEl = createOverlay();
    overlayEl.classList.remove('active');
}

// Initialize navigation
function initNavigation() {
    const toggle = createMenuToggle();
    const overlayEl = createOverlay();

    toggle.addEventListener('click', toggleSidebar);
    overlayEl.addEventListener('click', closeSidebar);

    // Handle nav item clicks
    navItems.forEach(item => {
        item.addEventListener('click', (e) => {
            e.preventDefault();
            navItems.forEach(nav => nav.classList.remove('active'));
            item.classList.add('active');
            
            // Close sidebar on mobile after selection
            if (window.innerWidth <= 768) {
                closeSidebar();
            }
        });
    });
}

// Search functionality
function initSearch() {
    const searchInput = document.querySelector('.search-input');
    if (searchInput) {
        searchInput.addEventListener('input', (e) => {
            const searchTerm = e.target.value.toLowerCase();
            const tableRows = document.querySelectorAll('.transactions-table tbody tr');
            
            tableRows.forEach(row => {
                const text = row.textContent.toLowerCase();
                row.style.display = text.includes(searchTerm) ? '' : 'none';
            });
        });
    }
}

// KPI card animation on load
function animateKPI() {
    const kpiCards = document.querySelectorAll('.kpi-card');
    kpiCards.forEach((card, index) => {
        card.style.opacity = '0';
        card.style.transform = 'translateY(20px)';
        
        setTimeout(() => {
            card.style.transition = 'opacity 0.5s ease, transform 0.5s ease';
            card.style.opacity = '1';
            card.style.transform = 'translateY(0)';
        }, index * 100);
    });
}

// Format currency
function formatCurrency(amount) {
    return new Intl.NumberFormat('en-US', {
        style: 'currency',
        currency: 'USD'
    }).format(amount);
}

// Handle window resize
function handleResize() {
    if (window.innerWidth > 768) {
        sidebar.classList.remove('open');
        const overlayEl = createOverlay();
        overlayEl.classList.remove('active');
    }
}

// Initialize everything when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    initNavigation();
    initSearch();
    animateKPI();
});

window.addEventListener('resize', handleResize);
