const billingButtons = document.querySelectorAll('.billing-option');
const amountElements = document.querySelectorAll('.amount');
const billingNotes = document.querySelectorAll('.billing-note');

billingButtons.forEach((button) => {
  button.addEventListener('click', () => {
    const period = button.dataset.period;

    billingButtons.forEach((item) => {
      const isActive = item === button;
      item.classList.toggle('active', isActive);
      item.setAttribute('aria-pressed', String(isActive));
    });

    amountElements.forEach((amount) => {
      amount.classList.add('changing');

      window.setTimeout(() => {
        amount.textContent = amount.dataset[period];
        amount.classList.remove('changing');
      }, 150);
    });

    billingNotes.forEach((note) => {
      note.textContent = period === 'yearly'
        ? 'Thanh toán hàng năm · tiết kiệm 20%'
        : 'Thanh toán hàng tháng';
    });
  });
});
