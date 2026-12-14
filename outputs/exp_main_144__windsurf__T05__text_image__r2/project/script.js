document.addEventListener('DOMContentLoaded', function() {
    const billingToggle = document.getElementById('billingToggle');
    const priceAmounts = document.querySelectorAll('.amount');
    const monthlyLabel = document.querySelector('.monthly-label');
    const annualLabel = document.querySelector('.annual-label');

    billingToggle.addEventListener('change', function() {
        const isAnnual = this.checked;

        priceAmounts.forEach(price => {
            const monthlyPrice = price.getAttribute('data-monthly');
            const annualPrice = price.getAttribute('data-annual');
            
            if (isAnnual) {
                price.textContent = annualPrice;
            } else {
                price.textContent = monthlyPrice;
            }
        });

        if (isAnnual) {
            monthlyLabel.style.opacity = '0.6';
            annualLabel.style.opacity = '1';
        } else {
            monthlyLabel.style.opacity = '1';
            annualLabel.style.opacity = '0.6';
        }
    });

    const buttons = document.querySelectorAll('.btn');
    buttons.forEach(button => {
        button.addEventListener('click', function() {
            const planName = this.closest('.card').querySelector('.plan-name').textContent;
            const billingType = billingToggle.checked ? 'hàng năm' : 'hàng tháng';
            alert(`Bạn đã chọn gói ${planName} với thanh toán ${billingType}`);
        });
    });
});
