const form = document.getElementById('checkoutForm');
let currentStep = 1;

const getStep = (step) => document.querySelector(`.wizard-step[data-step="${step}"]`);

function showStep(step) {
  currentStep = step;
  document.querySelectorAll('.wizard-step').forEach(el => el.classList.toggle('active', Number(el.dataset.step) === step));

  document.querySelectorAll('[data-step-indicator]').forEach(el => {
    const elStep = Number(el.dataset.stepIndicator);
    el.classList.toggle('active', elStep === step);
    el.classList.toggle('completed', elStep < step);
  });

  document.querySelectorAll('.step-line').forEach((line, index) => {
    line.classList.toggle('active', index + 1 < step);
  });

  if (step === 3) {
    document.getElementById('confirmName').textContent = document.getElementById('fullName').value;
    document.getElementById('confirmPhone').textContent = document.getElementById('phone').value;
  }
}

function validateStep(step) {
  let valid = true;

  if (step === 1) {
    const name = document.getElementById('fullName');
    const phone = document.getElementById('phone');
    const address = document.getElementById('address');

    [[name, name.value.trim().length > 1], [phone, /^[0-9+()\s.-]{9,}$/.test(phone.value)], [address, address.value.trim().length > 5]]
      .forEach(([input, isValid]) => {
        input.closest('.field').classList.toggle('invalid', !isValid);
        if (!isValid) valid = false;
      });
  }

  if (step === 2) {
    const selected = document.querySelector('input[name="payment"]:checked').value;
    if (selected === 'card') {
      const cardNumber = document.getElementById('cardNumber');
      const cardName = document.getElementById('cardName');
      const expiry = document.getElementById('expiry');
      const cvv = document.getElementById('cvv');

      const numberValid = cardNumber.value.replace(/\s/g, '').length >= 12;
      const nameValid = cardName.value.trim().length > 1;
      const expiryValid = /^(0[1-9]|1[0-2])\/\d{2}$/.test(expiry.value);
      const cvvValid = /^\d{3,4}$/.test(cvv.value);

      cardNumber.closest('.field').classList.toggle('invalid', !numberValid);
      cardName.closest('.field').classList.toggle('invalid', !nameValid);
      expiry.closest('.card-mini').classList.toggle('invalid', !expiryValid || !cvvValid);
      if (!numberValid || !nameValid || !expiryValid || !cvvValid) valid = false;
    }
  }

  if (!valid) {
    const invalid = getStep(step).querySelector('.invalid input, .field.invalid input');
    if (invalid) invalid.focus();
  }
  return valid;
}

document.querySelectorAll('[data-next]').forEach(button => {
  button.addEventListener('click', () => {
    if (validateStep(currentStep)) showStep(Number(button.dataset.next));
  });
});

document.querySelectorAll('[data-back]').forEach(button => {
  button.addEventListener('click', () => showStep(Number(button.dataset.back)));
});

document.querySelectorAll('.payment-option').forEach(option => {
  option.addEventListener('click', () => {
    document.querySelectorAll('.payment-option').forEach(el => el.classList.remove('active'));
    option.classList.add('active');
    const value = option.querySelector('input').value;
    document.getElementById('cardFields').style.display = value === 'card' ? 'block' : 'none';
    document.getElementById('walletMessage').classList.toggle('active', value === 'wallet');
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
  if (digits.length >= 3) digits = digits.slice(0, 2) + '/' + digits.slice(2);
  expiry.value = digits;
});

const cvv = document.getElementById('cvv');
cvv.addEventListener('input', () => { cvv.value = cvv.value.replace(/\D/g, '').slice(0, 4); });

form.querySelectorAll('input').forEach(input => {
  input.addEventListener('input', () => input.closest('.field')?.classList.remove('invalid'));
});

document.getElementById('returnCart').addEventListener('click', () => {
  window.scrollTo({ top: 0, behavior: 'smooth' });
});

document.getElementById('finishOrder').addEventListener('click', () => {
  const button = document.getElementById('finishOrder');
  button.textContent = 'Đang xử lý...';
  button.disabled = true;
  setTimeout(() => {
    button.textContent = 'Đặt hàng thành công ✓';
  }, 700);
});
