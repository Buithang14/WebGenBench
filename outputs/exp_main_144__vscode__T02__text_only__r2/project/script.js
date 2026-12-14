const form = document.getElementById('registrationForm');

const fields = {
  fullName: document.getElementById('fullName'),
  email: document.getElementById('email'),
  password: document.getElementById('password'),
  confirmPassword: document.getElementById('confirmPassword'),
  phone: document.getElementById('phone'),
  terms: document.getElementById('terms')
};

const errors = {
  fullName: document.getElementById('fullNameError'),
  email: document.getElementById('emailError'),
  password: document.getElementById('passwordError'),
  confirmPassword: document.getElementById('confirmPasswordError'),
  phone: document.getElementById('phoneError'),
  terms: document.getElementById('termsError')
};

function setError(fieldName, message) {
  const field = fields[fieldName];
  const error = errors[fieldName];
  error.textContent = message;

  if (field.type === 'checkbox') {
    field.setAttribute('aria-invalid', message ? 'true' : 'false');
    return;
  }

  field.setAttribute('aria-invalid', message ? 'true' : 'false');
  const wrap = field.closest('.input-wrap');
  if (wrap) wrap.classList.toggle('invalid', Boolean(message));
}

function validateFullName() {
  const value = fields.fullName.value.trim();
  const message = value ? '' : 'Vui lòng nhập họ và tên.';
  setError('fullName', message);
  return !message;
}

function validateEmail() {
  const value = fields.email.value.trim();
  let message = '';

  if (!value) {
    message = 'Vui lòng nhập email.';
  } else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(value)) {
    message = 'Email không đúng định dạng.';
  }

  setError('email', message);
  return !message;
}

function validatePassword() {
  const value = fields.password.value;
  let message = '';

  if (!value) {
    message = 'Vui lòng nhập mật khẩu.';
  } else if (value.length < 8) {
    message = 'Mật khẩu phải có ít nhất 8 ký tự.';
  }

  setError('password', message);

  if (fields.confirmPassword.value) validateConfirmPassword();
  return !message;
}

function validateConfirmPassword() {
  const value = fields.confirmPassword.value;
  let message = '';

  if (!value) {
    message = 'Vui lòng xác nhận mật khẩu.';
  } else if (value !== fields.password.value) {
    message = 'Mật khẩu xác nhận không khớp.';
  }

  setError('confirmPassword', message);
  return !message;
}

function validatePhone() {
  const value = fields.phone.value.trim();
  const message = value ? '' : 'Vui lòng nhập số điện thoại.';
  setError('phone', message);
  return !message;
}

function validateTerms() {
  const message = fields.terms.checked ? '' : 'Vui lòng đồng ý với điều khoản.';
  setError('terms', message);
  return !message;
}

fields.fullName.addEventListener('blur', validateFullName);
fields.email.addEventListener('blur', validateEmail);
fields.password.addEventListener('blur', validatePassword);
fields.confirmPassword.addEventListener('blur', validateConfirmPassword);
fields.phone.addEventListener('blur', validatePhone);
fields.terms.addEventListener('change', validateTerms);

Object.entries(fields).forEach(([name, field]) => {
  if (field.type === 'checkbox') return;

  field.addEventListener('input', () => {
    if (field.getAttribute('aria-invalid') === 'true') {
      if (name === 'fullName') validateFullName();
      if (name === 'email') validateEmail();
      if (name === 'password') validatePassword();
      if (name === 'confirmPassword') validateConfirmPassword();
      if (name === 'phone') validatePhone();
    }
  });
});

document.querySelectorAll('.toggle-password').forEach((button) => {
  button.addEventListener('click', () => {
    const input = document.getElementById(button.dataset.target);
    const showPassword = input.type === 'password';
    input.type = showPassword ? 'text' : 'password';
    button.setAttribute('aria-pressed', showPassword ? 'true' : 'false');
    button.setAttribute('aria-label', showPassword ? 'Ẩn mật khẩu' : 'Hiện mật khẩu');
  });
});

form.addEventListener('submit', (event) => {
  event.preventDefault();

  const valid = [
    validateFullName(),
    validateEmail(),
    validatePassword(),
    validateConfirmPassword(),
    validatePhone(),
    validateTerms()
  ].every(Boolean);

  if (!valid) {
    const firstInvalid = form.querySelector('[aria-invalid="true"]');
    if (firstInvalid) firstInvalid.focus();
    return;
  }

  const submitButton = form.querySelector('.submit-button');
  const originalText = submitButton.querySelector('span').textContent;
  submitButton.querySelector('span').textContent = 'Đăng ký thành công!';
  submitButton.disabled = true;

  setTimeout(() => {
    submitButton.querySelector('span').textContent = originalText;
    submitButton.disabled = false;
  }, 2200);
});
