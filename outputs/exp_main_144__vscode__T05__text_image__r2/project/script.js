const billingOptions = document.querySelectorAll('.billing-option');
const prices = document.querySelectorAll('.price');
const periodLabels = document.querySelectorAll('.period');

function setBillingPeriod(period) {
  billingOptions.forEach((option) => {
    const isActive = option.dataset.period === period;
    option.classList.toggle('active', isActive);
    option.setAttribute('aria-pressed', String(isActive));
  });

  prices.forEach((price) => {
    price.classList.add('changing');
  });

  window.setTimeout(() => {
    prices.forEach((price) => {
      const nextPrice = price.dataset[period];
      price.textContent = nextPrice;
      price.classList.remove('changing');
    });

    periodLabels.forEach((label) => {
      label.textContent = period === 'annual' ? '/ month, billed yearly' : '/ month';
    });
  }, 150);
}

billingOptions.forEach((option) => {
  option.addEventListener('click', () => setBillingPeriod(option.dataset.period));
});
