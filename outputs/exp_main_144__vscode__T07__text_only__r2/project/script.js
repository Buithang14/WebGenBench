const form = document.getElementById('checkoutForm');
const panels = [...document.querySelectorAll('.wizard-panel')];
const steps = [...document.querySelectorAll('.step')];
const lines = [...document.querySelectorAll('.step-line')];
const backBtn = document.getElementById('backBtn');
const continueBtn = document.getElementById('continueBtn');
const formActions = document.getElementById('formActions');
const cardForm = document.getElementById('cardForm');
const paymentOptions = [...document.querySelectorAll('.payment-option')];
let currentStep = 1;

function setStep(step) {
  currentStep = step;

  panels.forEach(panel => {
    panel.classList.toggle('active', Number(panel.dataset.panel) === step);
  });

  steps.forEach((item, index) => {
    const number = index + 1;
    item.classList.toggle('active', number === step);
    item.classList.toggle('complete', number < step);
  });

  lines.forEach((line, index) => {
    line.classList.toggle('complete', index + 1 < step);
  });

  backBtn.disabled = step === 1;
  formActions.style.display = step === 3 ? 'none' : 'flex';
  continueBtn.innerHTML = step === 2
    ? 'Hoàn tất <svg viewBox="0 0 24 24"><path d="M9 18l6-6-6-6"/></svg>'
    : 'Tiếp tục <svg viewBox="0 0 24 24"><path d="M9 18l6-6-6-6"/></svg>';

  window.scrollTo({ top: 0, behavior: 'smooth' });
}

function setFieldValidity(input, valid) {
  const field = input.closest('.field');
  if (field) field.classList.toggle('invalid', !valid);
  input.setAttribute('aria-invalid', String(!valid));
  return valid;
}

function validateAddress() {
  let valid = true;

  const name = document.getElementById('fullName');
  valid = setFieldValidity(name, name.value.trim().length >= 2) && valid;

  const phone = document.getElementById('phone');
  const phoneDigits = phone.value.replace(/\D/g, '');
  valid = setFieldValidity(phone, /^\d{10,11}$/.test(phoneDigits)) && valid;

  const address = document.getElementById('address');
  valid = setFieldValidity(address, address.value.trim().length >= 8) && valid;

  const firstInvalid = form.querySelector('.field.invalid input, .field.invalid textarea');
  if (firstInvalid) firstInvalid.focus();
  return valid;
}

function validatePayment() {
  const method = document.querySelector('input[name="payment"]:checked').value;
  if (method !== 'card') return true;

  let valid = true;
  const cardName = document.getElementById('cardName');
  valid = setFieldValidity(cardName, cardName.value.trim().length >= 2) && valid;

  const cardNumber = document.getElementById('cardNumber');
  const digits = cardNumber.value.replace(/\D/g, '');
  valid = setFieldValidity(cardNumber, /^\d{16}$/.test(digits)) && valid;

  const expiry = document.getElementById('expiry');
  const expiryMatch = expiry.value.match(/^([0-1][0-9])\/([0-9]{2})$/);
  let expiryValid = Boolean(expiryMatch);
  if (expiryMatch) {
    const month = Number(expiryMatch[1]);
    expiryValid = month >= 1 && month <= 12;
  }
  valid = setFieldValidity(expiry, expiryValid) && valid;

  const cvv = document.getElementById('cvv');
  valid = setFieldValidity(cvv, /^\d{3,4}$/.test(cvv.value)) && valid;

  const firstInvalid = cardForm.querySelector('.field.invalid input');
  if (firstInvalid) firstInvalid.focus();
  return valid;
}

backBtn.addEventListener('click', () => {
  if (currentStep > 1) setStep(currentStep - 1);
});

form.addEventListener('submit', event => {
  event.preventDefault();

  if (currentStep === 1) {
    if (validateAddress()) setStep(2);
  } else if (currentStep === 2) {
    if (validatePayment()) setStep(3);
  }
});

paymentOptions.forEach(option => {
  option.addEventListener('click', () => {
    paymentOptions.forEach(item => item.classList.remove('selected'));
    option.classList.add('selected');
    cardForm.classList.toggle('hidden', option.querySelector('input').value !== 'card');
  });
});

const cardNumber = document.getElementById('cardNumber');
cardNumber.addEventListener('input', event => {
  const digits = event.target.value.replace(/\D/g, '').slice(0, 16);
  event.target.value = digits.replace(/(.{4})/g, '$1 ').trim();
});

const expiry = document.getElementById('expiry');
expiry.addEventListener('input', event => {
  let digits = event.target.value.replace(/\D/g, '').slice(0, 4);
  if (digits.length >= 3) digits = `${digits.slice(0, 2)}/${digits.slice(2)}`;
  event.target.value = digits;
});

const cvv = document.getElementById('cvv');
cvv.addEventListener('input', event => {
  event.target.value = event.target.value.replace(/\D/g, '').slice(0, 4);
});

const phone = document.getElementById('phone');
phone.addEventListener('input', event => {
  event.target.value = event.target.value.replace(/[^\d\s]/g, '').slice(0, 13);
});

form.querySelectorAll('input, textarea').forEach(input => {
  input.addEventListener('input', () => {
    if (input.closest('.field')) input.closest('.field').classList.remove('invalid');
  });
});

document.getElementById('newOrderBtn').addEventListener('click', () => {
  form.reset();
  cardForm.classList.remove('hidden');
  paymentOptions.forEach((item, index) => item.classList.toggle('selected', index === 0));
  form.querySelectorAll('.field.invalid').forEach(field => field.classList.remove('invalid'));
  setStep(1);
});

setStep(1);
