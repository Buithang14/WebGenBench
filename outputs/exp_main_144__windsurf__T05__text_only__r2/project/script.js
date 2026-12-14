document.addEventListener('DOMContentLoaded', function() {
    const billingToggle = document.getElementById('billingToggle');
    const priceAmounts = document.querySelectorAll('.amount');
    const monthlyLabel = document.querySelector('.monthly-label');
    const yearlyLabel = document.querySelector('.yearly-label');

    billingToggle.addEventListener('change', function() {
        const isYearly = this.checked;

        priceAmounts.forEach(amount => {
            const monthlyPrice = amount.getAttribute('data-monthly');
            const yearlyPrice = amount.getAttribute('data-yearly');
            
            if (isYearly) {
                amount.textContent = yearlyPrice;
            } else {
                amount.textContent = monthlyPrice;
            }
        });

        if (isYearly) {
            monthlyLabel.style.opacity = '0.6';
            yearlyLabel.style.opacity = '1';
        } else {
            monthlyLabel.style.opacity = '1';
            yearlyLabel.style.opacity = '0.6';
        }
    });

    const buttons = document.querySelectorAll('.btn');
    buttons.forEach(button => {
        button.addEventListener('click', function() {
            const planName = this.closest('.pricing-card').querySelector('.plan-name').textContent;
            const isYearly = billingToggle.checked;
            const billingType = isYearly ? 'hàng năm' : 'hàng tháng';
            
            if (this.textContent === 'Liên hệ chúng tôi') {
                alert(`Cảm ơn bạn quan tâm đến gói ${planName}! Vui lòng liên hệ với chúng tôi để nhận báo giá chi tiết.`);
            } else {
                alert(`Bạn đã chọn gói ${planName} - Thanh toán ${billingType}. Chuyển hướng đến trang đăng ký...`);
            }
        });
    });
});
