// Mobile Menu Toggle
const mobileMenuToggle = document.createElement('button');
mobileMenuToggle.className = 'mobile-menu-toggle';
mobileMenuToggle.innerHTML = `
    <svg width="24" height="24" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
        <path d="M4 6h16M4 12h16M4 18h16" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
    </svg>
`;

// Insert mobile menu toggle before search bar
const header = document.querySelector('.header');
const searchBar = document.querySelector('.search-bar');
header.insertBefore(mobileMenuToggle, searchBar);

// Create overlay
const overlay = document.createElement('div');
overlay.className = 'overlay';
document.body.appendChild(overlay);

// Toggle sidebar
function toggleSidebar() {
    const sidebar = document.querySelector('.sidebar');
    sidebar.classList.toggle('open');
    overlay.classList.toggle('active');
}

mobileMenuToggle.addEventListener('click', toggleSidebar);
overlay.addEventListener('click', toggleSidebar);

// Navigation active state
const navItems = document.querySelectorAll('.nav-item');
navItems.forEach(item => {
    item.addEventListener('click', function(e) {
        e.preventDefault();
        navItems.forEach(nav => nav.classList.remove('active'));
        this.classList.add('active');
        
        // Close sidebar on mobile after selection
        if (window.innerWidth <= 768) {
            toggleSidebar();
        }
    });
});

// Search functionality
const searchInput = document.querySelector('.search-bar input');
searchInput.addEventListener('input', function(e) {
    const searchTerm = e.target.value.toLowerCase();
    const tableRows = document.querySelectorAll('.transactions-table tbody tr');
    
    tableRows.forEach(row => {
        const text = row.textContent.toLowerCase();
        if (text.includes(searchTerm)) {
            row.style.display = '';
        } else {
            row.style.display = 'none';
        }
    });
});

// Notification click handler
const notification = document.querySelector('.notification');
notification.addEventListener('click', function() {
    alert('Bạn có 3 thông báo mới!');
});

// View All button handler
const viewAllBtn = document.querySelector('.btn-view-all');
viewAllBtn.addEventListener('click', function() {
    alert('Chức năng xem tất cả giao dịch đang được phát triển!');
});

// KPI Card hover animation enhancement
const kpiCards = document.querySelectorAll('.kpi-card');
kpiCards.forEach(card => {
    card.addEventListener('mouseenter', function() {
        this.style.transform = 'translateY(-4px)';
    });
    
    card.addEventListener('mouseleave', function() {
        this.style.transform = 'translateY(0)';
    });
});

// Add ripple effect to buttons
function createRipple(event) {
    const button = event.currentTarget;
    const circle = document.createElement('span');
    const diameter = Math.max(button.clientWidth, button.clientHeight);
    const radius = diameter / 2;
    
    circle.style.width = circle.style.height = `${diameter}px`;
    circle.style.left = `${event.clientX - button.getBoundingClientRect().left - radius}px`;
    circle.style.top = `${event.clientY - button.getBoundingClientRect().top - radius}px`;
    circle.classList.add('ripple');
    
    const ripple = button.getElementsByClassName('ripple')[0];
    if (ripple) {
        ripple.remove();
    }
    
    button.appendChild(circle);
}

// Apply ripple effect to all buttons
const buttons = document.querySelectorAll('button');
buttons.forEach(button => {
    button.addEventListener('click', createRipple);
});

// Add CSS for ripple effect
const style = document.createElement('style');
style.textContent = `
    button {
        position: relative;
        overflow: hidden;
    }
    
    .ripple {
        position: absolute;
        border-radius: 50%;
        transform: scale(0);
        animation: ripple 0.6s linear;
        background-color: rgba(255, 255, 255, 0.3);
        pointer-events: none;
    }
    
    @keyframes ripple {
        to {
            transform: scale(4);
            opacity: 0;
        }
    }
`;
document.head.appendChild(style);

// Format currency function
function formatCurrency(amount) {
    return new Intl.NumberFormat('en-US', {
        style: 'currency',
        currency: 'USD'
    }).format(amount);
}

// Animate numbers on page load
function animateValue(element, start, end, duration) {
    const startTimestamp = performance.now();
    const step = (timestamp) => {
        const progress = Math.min((timestamp - startTimestamp) / duration, 1);
        const current = Math.floor(progress * (end - start) + start);
        element.textContent = formatCurrency(current);
        if (progress < 1) {
            window.requestAnimationFrame(step);
        }
    };
    window.requestAnimationFrame(step);
}

// Animate KPI values on load
window.addEventListener('load', function() {
    const kpiValues = document.querySelectorAll('.kpi-value');
    kpiValues.forEach((value, index) => {
        value.style.opacity = '0';
        value.style.transform = 'translateY(10px)';
        
        setTimeout(() => {
            value.style.transition = 'all 0.5s ease';
            value.style.opacity = '1';
            value.style.transform = 'translateY(0)';
        }, index * 100);
    });
});

// Handle window resize
let resizeTimer;
window.addEventListener('resize', function() {
    clearTimeout(resizeTimer);
    resizeTimer = setTimeout(function() {
        const sidebar = document.querySelector('.sidebar');
        if (window.innerWidth > 768) {
            sidebar.classList.remove('open');
            overlay.classList.remove('active');
        }
    }, 250);
});

// Table row click handler
const tableRows = document.querySelectorAll('.transactions-table tbody tr');
tableRows.forEach(row => {
    row.style.cursor = 'pointer';
    row.addEventListener('click', function() {
        const orderId = this.cells[0].textContent;
        const customer = this.cells[1].textContent;
        const status = this.cells[2].textContent;
        const amount = this.cells[3].textContent;
        
        alert(`Chi tiết đơn hàng:\n\nMã đơn: ${orderId}\nKhách hàng: ${customer}\nTrạng thái: ${status}\nSố tiền: ${amount}`);
    });
});

// Add keyboard shortcut for search
document.addEventListener('keydown', function(e) {
    // Ctrl/Cmd + K to focus search
    if ((e.ctrlKey || e.metaKey) && e.key === 'k') {
        e.preventDefault();
        searchInput.focus();
    }
    
    // Escape to close sidebar on mobile
    if (e.key === 'Escape') {
        const sidebar = document.querySelector('.sidebar');
        if (sidebar.classList.contains('open')) {
            toggleSidebar();
        }
    }
});

// Console welcome message
console.log('%c Analytics Dashboard ', 'background: #4F46E5; color: white; font-size: 14px; padding: 4px 8px; border-radius: 4px;');
console.log('Keyboard shortcuts:');
console.log('- Ctrl/Cmd + K: Focus search');
console.log('- Escape: Close sidebar (mobile)');
