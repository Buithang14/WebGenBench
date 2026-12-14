const monthlyBtn = document.getElementById('monthlyBtn');
const annualBtn = document.getElementById('annualBtn');
const prices = document.querySelectorAll('.price');

function setBilling(period) {
  const annual = period === 'annual';

  monthlyBtn.classList.toggle('active', !annual);
  annualBtn.classList.toggle('active', annual);
  monthlyBtn.setAttribute('aria-pressed', String(!annual));
  annualBtn.setAttribute('aria-pressed', String(annual));

  prices.forEach((price) => {
    const nextValue = annual ? price.dataset.annual : price.dataset.monthly;
    price.textContent = `$${nextValue}`;
  });
}

monthlyBtn.addEventListener('click', () => setBilling('monthly'));
annualBtn.addEventListener('click', () => setBilling('annual'));
