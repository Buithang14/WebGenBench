let currentStep = 1;

const formSteps = [...document.querySelectorAll('.form-step')];
const stepItems = [...document.querySelectorAll('.step')];
const stepLines = [...document.querySelectorAll('.step-line')];
const nextBtn = document.getElementById('nextBtn');
const backBtn = document.getElementById('backBtn');
const formActions = document.getElementById('form-actions');
const paymentOptions = [...document.querySelectorAll('.payment-option')];
const cardForm = document.getElementById('card-form');

function showStep(step) {
  currentStep = step;

  formSteps.forEach(el => el.classList.toggle('active', Number(el.dataset.step) === step));
  stepItems.forEach(el => {
    const number = Number(el.dataset.step);
    el.classList.toggle('active', number === step);
    el.classList.toggle('completed', number < step);
  });
  stepLines.forEach((el, index) => el.classList.toggle('done', index < step - 1));

  backBtn.classList.toggle('hidden', step === 1);

  if (step === 3) {
    formActions.style.display = 'none';
  } else {
    formActions.style.display = 'flex';
  }

  window.scrollTo({ top: 0, behavior: 'smooth' });
}

function setInvalid(input, invalid) {
  const field = input.closest('.field');
  if (field) field.classList.toggle('invalid', invalid);
}

function validateStepOne() {
  const name = document.getElementById('fullName');
  const phone = document.getElementById('phone');
  const address = document.getElementById('address');
  const phoneValid = /^[0-9+(). -]{9,}$/.test(phone.value.trim());

  const checks = [
    [name, name.value.trim().length >= 2],
    [phone, phoneValid],
    [address, address.value.trim().length >= 5]
  ];

  checks.forEach(([input, valid]) => setInvalid(input, !valid));
  const firstInvalid = checks.find(([, valid]) => !valid);
  if (firstInvalid) firstInvalid[0].focus();
  return !firstInvalid;
}

function validateCard() {
  const selected = document.querySelector('input[name="payment"]:checked').value;
  if (selected !== 'card') return true;

  const cardName = document.getElementById('cardName');
  const cardNumber = document.getElementById('cardNumber');
  const expiry = document.getElementById('expiry');
  const cvv = document.getElementById('cvv');

  const digits = cardNumber.value.replace(/\D/g, '');
  const checks = [
    [cardName, cardName.value.trim().length >= 2],
    [cardNumber, digits.length >= 16],
    [expiry, /^\d{2}\/\d{2}$/.test(expiry.value)],
    [cvv, /^\d{3,4}$/.test(cvv.value)]
  ];

  checks.forEach(([input, valid]) => setInvalid(input, !valid));
  const firstInvalid = checks.find(([, valid]) => !valid);
  if (firstInvalid) firstInvalid[0].focus();
  return !firstInvalid;
}

nextBtn.addEventListener('click', () => {
  if (currentStep === 1 && !validateStepOne()) return;
  if (currentStep === 2 && !validateCard()) return;
  if (currentStep < 3) showStep(currentStep + 1);
});

backBtn.addEventListener('click', () => {
  if (currentStep > 1) showStep(currentStep - 1);
});

paymentOptions.forEach(option => {
  option.addEventListener('click', () => {
    paymentOptions.forEach(el => el.classList.remove('selected'));
    option.classList.add('selected');
    const selected = option.querySelector('input').value;
    cardForm.classList.toggle('hidden', selected !== 'card');
  });
});

const cardNumber = document.getElementById('cardNumber');
cardNumber.addEventListener('input', () => {
  const digits = cardNumber.value.replace(/\D/g, '').slice(0, 16);
  cardNumber.value = digits.replace(/(.{4})/g, '$1 ').trim();
});

const expiry = document.getElementById('expiry');
expiry.addEventListener('input', () => {
  let digits = expiry.value.replace(/\D/g, '').slice(0, 4);
  if (digits.length > 2) digits = digits.slice(0, 2) + '/' + digits.slice(2);
  expiry.value = digits;
});

document.querySelectorAll('input, textarea').forEach(input => {
  input.addEventListener('input', () => setInvalid(input, false));
});

document.getElementById('continue-shopping').addEventListener('click', () => {
  showStep(1);
  document.getElementById('checkout-form').reset();
  paymentOptions.forEach((el, index) => el.classList.toggle('selected', index === 0));
  cardForm.classList.remove('hidden');
});

showStep(1);
