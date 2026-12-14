document.addEventListener('DOMContentLoaded', function() {
    const billingToggle = document.getElementById('billing-toggle');
    const monthlyLabel = document.getElementById('monthly-label');
    const annualLabel = document.getElementById('annual-label');
    const priceAmounts = document.querySelectorAll('.amount');

    // Set initial state
    monthlyLabel.classList.add('active');

    billingToggle.addEventListener('change', function() {
        const isAnnual = this.checked;

        // Update label styles
        if (isAnnual) {
            monthlyLabel.classList.remove('active');
            annualLabel.classList.add('active');
        } else {
            annualLabel.classList.remove('active');
            monthlyLabel.classList.add('active');
        }

        // Update prices with animation
        priceAmounts.forEach(amount => {
            const monthlyPrice = amount.getAttribute('data-monthly');
            const annualPrice = amount.getAttribute('data-annual');
            
            // Add fade effect
            amount.style.opacity = '0';
            amount.style.transform = 'translateY(-10px)';
            
            setTimeout(() => {
                amount.textContent = isAnnual ? annualPrice : monthlyPrice;
                amount.style.opacity = '1';
                amount.style.transform = 'translateY(0)';
            }, 150);
        });
    });

    // Add transition styles to price amounts
    priceAmounts.forEach(amount => {
        amount.style.transition = 'opacity 0.15s ease, transform 0.15s ease';
    });
});
