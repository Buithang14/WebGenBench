document.addEventListener('DOMContentLoaded', function() {
    const billingToggle = document.getElementById('billingToggle');
    const priceAmounts = document.querySelectorAll('.amount');

    billingToggle.addEventListener('change', function() {
        const isAnnual = this.checked;

        priceAmounts.forEach(amount => {
            const monthlyPrice = amount.getAttribute('data-monthly');
            const annualPrice = amount.getAttribute('data-annual');

            if (isAnnual) {
                amount.textContent = annualPrice;
            } else {
                amount.textContent = monthlyPrice;
            }
        });
    });
});
