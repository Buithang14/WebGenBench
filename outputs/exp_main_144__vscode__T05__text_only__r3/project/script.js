const toggle = document.querySelector('#billing-toggle');
const prices = document.querySelectorAll('.price');
const billingNotes = document.querySelectorAll('.billing-note');
const monthlyLabel = document.querySelector('#monthly-label');
const yearlyLabel = document.querySelector('#yearly-label');

function updateBilling(isYearly) {
  toggle.setAttribute('aria-checked', String(isYearly));

  prices.forEach((price) => {
    price.textContent = isYearly ? price.dataset.yearly : price.dataset.monthly;
  });

  billingNotes.forEach((note) => {
    note.textContent = isYearly
      ? 'Thanh toán hàng năm — tiết kiệm 20%'
      : 'Thanh toán hàng tháng';
  });

  monthlyLabel.style.color = isYearly ? '#7c879a' : '#1a2a44';
  monthlyLabel.style.fontWeight = isYearly ? '400' : '700';
  yearlyLabel.style.color = isYearly ? '#1a2a44' : '#7c879a';
  yearlyLabel.style.fontWeight = isYearly ? '700' : '400';
}

toggle.addEventListener('click', () => {
  const isYearly = toggle.getAttribute('aria-checked') !== 'true';
  updateBilling(isYearly);
});
