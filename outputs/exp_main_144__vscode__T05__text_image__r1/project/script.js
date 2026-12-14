const billingButtons = document.querySelectorAll('.billing-option');
const prices = document.querySelectorAll('.price');

billingButtons.forEach((button) => {
  button.addEventListener('click', () => {
    const period = button.dataset.period;

    billingButtons.forEach((item) => {
      const isActive = item === button;
      item.classList.toggle('active', isActive);
      item.setAttribute('aria-pressed', String(isActive));
    });

    prices.forEach((price) => {
      const nextValue = price.dataset[period];
      price.textContent = `$${nextValue}`;
    });
  });
});
