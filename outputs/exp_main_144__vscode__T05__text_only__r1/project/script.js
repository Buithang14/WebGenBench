const billingOptions = document.querySelectorAll('.billing-option');
const prices = document.querySelectorAll('.price');
const billingNotes = document.querySelectorAll('.billing-note');

billingOptions.forEach((option) => {
  option.addEventListener('click', () => {
    const period = option.dataset.period;

    billingOptions.forEach((button) => {
      const isActive = button === option;
      button.classList.toggle('active', isActive);
      button.setAttribute('aria-pressed', String(isActive));
    });

    prices.forEach((price) => {
      price.classList.add('changing');

      window.setTimeout(() => {
        price.textContent = price.dataset[period];
        price.classList.remove('changing');
      }, 120);
    });

    billingNotes.forEach((note) => {
      note.textContent = period === 'yearly'
        ? 'Thanh toán hàng năm'
        : 'Thanh toán hàng tháng';
    });
  });
});
