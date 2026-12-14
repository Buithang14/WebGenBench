document.addEventListener('DOMContentLoaded', () => {
  let currentStep = 1;
  const form = document.getElementById('checkoutForm');
  const continueBtn = document.getElementById('continueBtn');
  const backBtn = document.getElementById('backBtn');
  const steps = [...document.querySelectorAll('.step')];
  const lines = [...document.querySelectorAll('.step-line')];
  const panels = [...document.querySelectorAll('.form-step')];
  const paymentOptions = [...document.querySelectorAll('.payment-option')];
  const cardForm = document.getElementById('cardForm');

  const setStep = (step) => {
    currentStep = step;
    panels.forEach(panel => panel.classList.toggle('active', Number(panel.dataset.panel) === step));

    steps.forEach((item, index) => {
      const number = index + 1;
      item.classList.toggle('active', number === step);
      item.classList.toggle('completed', number < step);
      const button = item.querySelector('.step-number');
      button.disabled = number > step;
      if (number < step) button.disabled = false;
    });

    lines.forEach((line, index) => line.classList.toggle('done', index < step - 1));

    if (step === 1) {
      backBtn.textContent = 'Quay lại giỏ hàng';
      continueBtn.querySelector('span').textContent = 'Tiếp tục thanh toán';
    } else if (step === 2) {
      backBtn.textContent = 'Quay lại';
      continueBtn.querySelector('span').textContent = 'Xác nhận thanh toán';
    } else {
      backBtn.textContent = 'Quay lại';
      continueBtn.querySelector('span').textContent = 'Tiếp tục mua sắm';
    }
  };

  const setFieldInvalid = (field, invalid) => {
    const wrapper = field.closest('.field');
    field.classList.toggle('invalid', invalid);
    if (wrapper) wrapper.classList.toggle('invalid', invalid);
  };

  const validateStepOne = () => {
    const requiredIds = ['firstName', 'lastName', 'phone', 'address', 'city', 'postal'];
    let valid = true;
    requiredIds.forEach(id => {
      const field = document.getElementById(id);
      let invalid = !field.value.trim();
      if (id === 'phone') invalid = !/^\d{9,11}$/.test(field.value.replace(/\s/g, ''));
      setFieldInvalid(field, invalid);
      if (invalid) valid = false;
    });
    if (!valid) {
      const firstInvalid = document.querySelector('#checkoutForm .invalid input');
      if (firstInvalid) firstInvalid.focus();
    }
    return valid;
  };

  const validateStepTwo = () => {
    const selected = document.querySelector('input[name="paymentMethod"]:checked');
    if (!selected || selected.value !== 'card') return true;

    let valid = true;
    const cardName = document.getElementById('cardName');
    const cardNumber = document.getElementById('cardNumber');
    const expiry = document.getElementById('expiry');
    const cvv = document.getElementById('cvv');

    const checks = [
      [cardName, cardName.value.trim().length > 1],
      [cardNumber, cardNumber.value.replace(/\D/g, '').length === 16],
      [expiry, /^(0[1-9]|1[0-2])\/\d{2}$/.test(expiry.value)],
      [cvv, /^\d{3,4}$/.test(cvv.value)]
    ];

    checks.forEach(([field, ok]) => {
      setFieldInvalid(field, !ok);
      if (!ok) valid = false;
    });

    if (!valid) {
      const firstInvalid = cardForm.querySelector('.invalid input');
      if (firstInvalid) firstInvalid.focus();
    }
    return valid;
  };

  form.addEventListener('submit', (event) => {
    event.preventDefault();
    if (currentStep === 1) {
      if (validateStepOne()) setStep(2);
    } else if (currentStep === 2) {
      if (validateStepTwo()) setStep(3);
    } else {
      setStep(1);
      window.scrollTo({ top: 0, behavior: 'smooth' });
    }
  });

  backBtn.addEventListener('click', () => {
    if (currentStep === 1) {
      window.history.length > 1 ? window.history.back() : window.scrollTo({ top: 0, behavior: 'smooth' });
    } else {
      setStep(currentStep - 1);
      window.scrollTo({ top: 0, behavior: 'smooth' });
    }
  });

  steps.forEach((step, index) => {
    step.querySelector('.step-number').addEventListener('click', () => {
      const target = index + 1;
      if (target < currentStep) setStep(target);
    });
  });

  paymentOptions.forEach(option => {
    option.addEventListener('change', () => {
      paymentOptions.forEach(item => item.classList.remove('selected'));
      option.classList.add('selected');
      const method = option.querySelector('input').value;
      cardForm.style.display = method === 'card' ? 'block' : 'none';
    });
  });

  document.getElementById('cardNumber').addEventListener('input', (event) => {
    const digits = event.target.value.replace(/\D/g, '').slice(0, 16);
    event.target.value = digits.replace(/(.{4})/g, '$1 ').trim();
  });

  document.getElementById('expiry').addEventListener('input', (event) => {
    let value = event.target.value.replace(/\D/g, '').slice(0, 4);
    if (value.length >= 3) value = value.slice(0, 2) + '/' + value.slice(2);
    event.target.value = value;
  });

  document.querySelectorAll('#checkoutForm input, #checkoutForm textarea, #checkoutForm select').forEach(field => {
    field.addEventListener('input', () => {
      if (field.value.trim()) setFieldInvalid(field, false);
    });
  });

  setStep(1);
});
