document.addEventListener('DOMContentLoaded', () => {
  let currentStep = 1;
  const form = document.getElementById('checkoutForm');
  const backBtn = document.getElementById('backBtn');
  const nextBtn = document.getElementById('nextBtn');
  const paymentRadios = document.querySelectorAll('[name="payment"]');
  const cardForm = document.getElementById('cardForm');

  const paymentNames = {
    card: 'Thẻ tín dụng',
    wallet: 'Ví điện tử',
    cod: 'Thanh toán khi nhận hàng (COD)' 
  };

  function showStep(step) {
    currentStep = step;
    document.querySelectorAll('.form-step').forEach((panel, index) => {
      panel.classList.toggle('active', index + 1 === step);
    });

    document.querySelectorAll('.step').forEach((item, index) => {
      const number = index + 1;
      item.classList.toggle('active', number === step);
      item.classList.toggle('completed', number < step);
    });

    document.querySelectorAll('.step-line').forEach((line, index) => {
      line.classList.toggle('completed', index + 1 < step);
    });

    backBtn.style.visibility = step === 1 ? 'hidden' : 'visible';
    nextBtn.innerHTML = step === 3 ? 'Hoàn tất <span>✓</span>' : 'Tiếp tục <span>→</span>';

    if (step === 3) {
      const selected = document.querySelector('[name="payment"]:checked').value;
      document.getElementById('successPayment').textContent = paymentNames[selected];
      backBtn.style.visibility = 'hidden';
      nextBtn.style.display = 'none';
    } else {
      nextBtn.style.display = 'inline-block';
    }
  }

  function validateShipping() {
    let valid = true;
    const fullName = document.getElementById('fullName');
    const phone = document.getElementById('phone');
    const address = document.getElementById('address');

    [fullName, phone, address].forEach(input => {
      input.closest('.field').classList.remove('invalid');
    });

    if (fullName.value.trim().length < 2) {
      fullName.closest('.field').classList.add('invalid');
      valid = false;
    }
    const digits = phone.value.replace(/\D/g, '');
    if (digits.length < 9 || digits.length > 11) {
      phone.closest('.field').classList.add('invalid');
      valid = false;
    }
    if (address.value.trim().length < 5) {
      address.closest('.field').classList.add('invalid');
      valid = false;
    }
    return valid;
  }

  function validateCard() {
    const selected = document.querySelector('[name="payment"]:checked').value;
    if (selected !== 'card') return true;

    let valid = true;
    const cardNumber = document.getElementById('cardNumber');
    const expiry = document.getElementById('expiry');
    const cvv = document.getElementById('cvv');
    const cardName = document.getElementById('cardName');

    [cardNumber, expiry, cvv, cardName].forEach(input => input.closest('.field').classList.remove('invalid'));

    if (cardNumber.value.replace(/\D/g, '').length !== 16) {
      cardNumber.closest('.field').classList.add('invalid'); valid = false;
    }
    if (!/^\d{2}\/\d{2}$/.test(expiry.value)) {
      expiry.closest('.field').classList.add('invalid'); valid = false;
    }
    if (!/^\d{3,4}$/.test(cvv.value)) {
      cvv.closest('.field').classList.add('invalid'); valid = false;
    }
    if (cardName.value.trim().length < 2) {
      cardName.closest('.field').classList.add('invalid'); valid = false;
    }
    return valid;
  }

  backBtn.addEventListener('click', () => {
    if (currentStep > 1) showStep(currentStep - 1);
  });

  form.addEventListener('submit', event => {
    event.preventDefault();
    if (currentStep === 1) {
      if (validateShipping()) showStep(2);
    } else if (currentStep === 2) {
      if (validateCard()) showStep(3);
    }
  });

  paymentRadios.forEach(radio => {
    radio.addEventListener('change', () => {
      document.querySelectorAll('.payment-option').forEach(option => option.classList.remove('active'));
      radio.closest('.payment-option').classList.add('active');
      cardForm.classList.toggle('hidden', radio.value !== 'card');
    });
  });

  document.getElementById('cardNumber').addEventListener('input', event => {
    const digits = event.target.value.replace(/\D/g, '').slice(0, 16);
    event.target.value = digits.replace(/(.{4})/g, '$1 ').trim();
  });

  document.getElementById('expiry').addEventListener('input', event => {
    let digits = event.target.value.replace(/\D/g, '').slice(0, 4);
    event.target.value = digits.length > 2 ? digits.slice(0, 2) + '/' + digits.slice(2) : digits;
  });

  showStep(1);
});
