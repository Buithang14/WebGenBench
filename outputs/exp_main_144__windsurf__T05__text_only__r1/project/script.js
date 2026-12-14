// DOM Elements
const billingToggle = document.getElementById('billing-toggle');
const monthlyLabel = document.getElementById('monthly-label');
const priceAmounts = document.querySelectorAll('.amount');

// Update prices based on billing period
function updatePrices() {
    const isYearly = billingToggle.checked;

    priceAmounts.forEach((amount) => {
        const monthlyPrice = amount.getAttribute('data-monthly');
        const yearlyPrice = amount.getAttribute('data-yearly');

        if (isYearly) {
            amount.textContent = yearlyPrice;
        } else {
            amount.textContent = monthlyPrice;
        }
    });

    // Update monthly label styling
    if (isYearly) {
        monthlyLabel.style.opacity = '0.6';
    } else {
        monthlyLabel.style.opacity = '1';
    }
}

// Add event listener to toggle switch
billingToggle.addEventListener('change', updatePrices);

// Initialize prices on page load
document.addEventListener('DOMContentLoaded', updatePrices);

// Add click handlers for buttons
const buttons = document.querySelectorAll('.btn');
buttons.forEach((button) => {
    button.addEventListener('click', (e) => {
        const planName = e.target.closest('.pricing-card').querySelector('.plan-name').textContent;
        const billingPeriod = billingToggle.checked ? 'hàng năm' : 'hàng tháng';
        const price = e.target.closest('.pricing-card').querySelector('.amount').textContent;
        
        alert(`Bạn đã chọn gói ${planName} với giá $${price}/${billingPeriod}`);
    });
});
