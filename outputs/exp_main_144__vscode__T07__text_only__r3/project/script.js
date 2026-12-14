document.addEventListener('DOMContentLoaded', () => {
  let currentStep = 1;
  const form = document.getElementById('checkoutForm');
  const panels = [...document.querySelectorAll('.wizard-panel')];
  const indicators = [...document.querySelectorAll('.step')];
  const lines = [...document.querySelectorAll('.step-line')];
  const backButton = document.getElementById('backButton');
  const continueButton = document.getElementById('continueButton');
  const paymentOptions = [...document.querySelectorAll('.payment-option')];
  const cardForm = document.getElementById('cardForm');

  function setError(input, message) {
    const field = input.closest('.field');
    if (!field) return;
    field.classList.toggle('invalid', Boolean(message));
    const error = field.querySelector('.error');
    if (error) error.textContent = message;
  }

  function validateAddress() {
    const fields = [
      ['fullName', 'Vui lòng nhập họ và tên'],
      ['phone', 'Vui lòng nhập số điện thoại'],
      ['city', 'Vui lòng chọn tỉnh / thành phố'],
      ['address', 'Vui lòng nhập địa chỉ']
    ];
    let valid = true;

    fields.forEach(([id, message]) => {
      const input = document.getElementById(id);
      if (!input.value.trim()) {
        setError(input, message);
        valid = false;
      } else {
        setError(input, '');
      }
    });

    const phone = document.getElementById('phone');
    if (phone.value.trim() && !/^(0|\+84)[0-9]{9,10}$/.test(phone.value.replace(/\s/g, ''))) {
      setError(phone, 'Số điện thoại không hợp lệ');
      valid = false;
    }

    if (!valid) {
      const firstInvalid = form.querySelector('.field.invalid input, .field.invalid select');
      if (firstInvalid) firstInvalid.focus();
    }
    return valid;
  }

  function validateCard() {
    const selected = document.querySelector('input[name="payment"]:checked').value;
    if (selected !== 'card') return true;

    const cardNumber = document.getElementById('cardNumber');
    const cardName = document.getElementById('cardName');
    const expiry = document.getElementById('expiry');
    const cvv = document.getElementById('cvv');
    let valid = true;

    const numberDigits = cardNumber.value.replace(/\D/g, '');
    if (numberDigits.length < 16) {
      setError(cardNumber, 'Số thẻ phải có ít nhất 16 chữ số'); valid = false;
    } else setError(cardNumber, '');

    if (!cardName.value.trim()) {
      setError(cardName, 'Vui lòng nhập tên chủ thẻ'); valid = false;
    } else setError(cardName, '');

    if (!/^(0[1-9]|1[0-2])\/\d{2}$/.test(expiry.value)) {
      setError(expiry, 'Nhập theo định dạng MM/YY'); valid = false;
    } else setError(expiry, '');

    if (!/^\d{3,4}$/.test(cvv.value)) {
      setError(cvv, 'CVV không hợp lệ'); valid = false;
    } else setError(cvv, '');

    if (!valid) {
      const firstInvalid = cardForm.querySelector('.field.invalid input');
      if (firstInvalid) firstInvalid.focus();
    }
    return valid;
  }

  function showStep(step) {
    currentStep = step;
    panels.forEach(panel => panel.classList.toggle('active', Number(panel.dataset.step) === step));

    indicators.forEach((indicator, index) => {
      const number = index + 1;
      indicator.classList.toggle('active', number === step);
      indicator.classList.toggle('completed', number < step);
      if (number < step) indicator.querySelector('.step-dot').textContent = '✓';
      else indicator.querySelector('.step-dot').textContent = String(number);
    });
    lines.forEach((line, index) => line.classList.toggle('completed', index + 1 < step));

    backButton.classList.toggle('hidden', step === 1);
    if (step === 3) {
      document.querySelector('.form-actions').style.display = 'none';
      document.querySelector('.summary-card').style.display = 'none';
    } else {
      document.querySelector('.form-actions').style.display = 'flex';
      document.querySelector('.summary-card').style.display = '';
    }
    continueButton.innerHTML = step === 2 ? 'Đặt hàng <span>→</span>' : 'Tiếp tục <span>→</span>';
    window.scrollTo({ top: 0, behavior: 'smooth' });
  }

  paymentOptions.forEach(option => {
    option.addEventListener('click', () => {
      paymentOptions.forEach(item => item.classList.remove('selected'));
      option.classList.add('selected');
      const radio = option.querySelector('input');
      radio.checked = true;
      cardForm.classList.toggle('hidden', radio.value !== 'card');
    });
  });

  document.getElementById('cardNumber').addEventListener('input', event => {
    const digits = event.target.value.replace(/\D/g, '').slice(0, 16);
    event.target.value = digits.replace(/(.{4})/g, '$1 ').trim();
  });

  document.getElementById('expiry').addEventListener('input', event => {
    let value = event.target.value.replace(/\D/g, '').slice(0, 4);
    if (value.length >= 3) value = value.slice(0, 2) + '/' + value.slice(2);
    event.target.value = value;
  });

  document.getElementById('cvv').addEventListener('input', event => {
    event.target.value = event.target.value.replace(/\D/g, '').slice(0, 4);
  });

  form.querySelectorAll('input, select, textarea').forEach(input => {
    input.addEventListener('input', () => {
      if (input.closest('.field')) setError(input, '');
    });
  });

  backButton.addEventListener('click', () => {
    if (currentStep > 1) showStep(currentStep - 1);
  });

  form.addEventListener('submit', event => {
    event.preventDefault();
    if (currentStep === 1) {
      if (validateAddress()) showStep(2);
    } else if (currentStep === 2) {
      if (validateCard()) {
        showStep(3);
        const orderNumber = '#NORU-2026-' + Math.floor(100 + Math.random() * 900);
        document.getElementById('orderNumber').textContent = orderNumber;
        document.getElementById('successOrder').textContent = orderNumber;
      }
    }
  });

  document.getElementById('continueShopping').addEventListener('click', () => {
    form.reset();
    paymentOptions.forEach((option, index) => option.classList.toggle('selected', index === 0));
    document.querySelector('input[value="card"]').checked = true;
    cardForm.classList.remove('hidden');
    showStep(1);
  });

  showStep(1);
});
