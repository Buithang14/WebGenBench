// Billing toggle functionality
const billingToggle = document.getElementById('billing-toggle');
const monthlyLabel = document.getElementById('monthly-label');
const yearlyLabel = document.getElementById('yearly-label');
const priceAmounts = document.querySelectorAll('.amount');

// Initialize labels
monthlyLabel.classList.add('active');

billingToggle.addEventListener('change', function() {
    const isYearly = this.checked;
    
    // Update label active states
    if (isYearly) {
        monthlyLabel.classList.remove('active');
        yearlyLabel.classList.add('active');
    } else {
        yearlyLabel.classList.remove('active');
        monthlyLabel.classList.add('active');
    }
    
    // Update prices with animation
    priceAmounts.forEach(amount => {
        const monthlyPrice = amount.dataset.monthly;
        const yearlyPrice = amount.dataset.yearly;
        
        // Add fade out effect
        amount.style.opacity = '0';
        amount.style.transform = 'translateY(-10px)';
        
        setTimeout(() => {
            amount.textContent = isYearly ? yearlyPrice : monthlyPrice;
            // Add fade in effect
            amount.style.opacity = '1';
            amount.style.transform = 'translateY(0)';
        }, 150);
    });
});

// Add transition styles to price amounts for smooth animation
priceAmounts.forEach(amount => {
    amount.style.transition = 'opacity 0.15s ease, transform 0.15s ease';
});

// Button click handlers
document.querySelectorAll('.btn').forEach(button => {
    button.addEventListener('click', function() {
        const planName = this.closest('.pricing-card').querySelector('.plan-name').textContent;
        const isYearly = billingToggle.checked;
        const billingType = isYearly ? 'hàng năm' : 'hàng tháng';
        
        alert(`Bạn đã chọn gói ${planName} với thanh toán ${billingType}!`);
    });
});
