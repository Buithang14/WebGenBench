const form = document.getElementById('registrationForm');
const fullName = document.getElementById('fullName');
const phone = document.getElementById('phone');
const email = document.getElementById('email');
const password = document.getElementById('password');
const confirmPassword = document.getElementById('confirmPassword');
const agreement = document.getElementById('agreement');

const fields = {
  fullName,
  phone,
  email,
  password,
  confirmPassword,
  agreement
};

function setError(field, message) {
  const error = document.getElementById(`${field.id}Error`);
  if (error) error.textContent = message;
  if (field.type !== 'checkbox') {
    field.classList.toggle('invalid', Boolean(message));
  }
}

function validateEmail(value) {
  return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(value);
}

function validateField(field) {
  let message = '';
  const value = field.value.trim();

  if (field === fullName && !value) message = 'Vui lòng nhập họ và tên.';
  if (field === phone && !value) message = 'Vui lòng nhập số điện thoại.';
  if (field === email) {
    if (!value) message = 'Vui lòng nhập email.';
    else if (!validateEmail(value)) message = 'Email không đúng định dạng.';
  }
  if (field === password) {
    if (!value) message = 'Vui lòng nhập mật khẩu.';
    else if (value.length < 8) message = 'Mật khẩu phải có ít nhất 8 ký tự.';
  }
  if (field === confirmPassword) {
    if (!value) message = 'Vui lòng xác nhận mật khẩu.';
    else if (value !== password.value) message = 'Mật khẩu xác nhận không khớp.';
  }
  if (field === agreement && !field.checked) message = 'Vui lòng đồng ý với điều khoản.';

  setError(field, message);
  return !message;
}

Object.values(fields).forEach(field => {
  const eventName = field.type === 'checkbox' ? 'change' : 'input';
  field.addEventListener(eventName, () => {
    validateField(field);
    if (field === password && confirmPassword.value) validateField(confirmPassword);
  });
  field.addEventListener('blur', () => validateField(field));
});

document.querySelectorAll('.toggle-password').forEach(button => {
  button.addEventListener('click', () => {
    const input = document.getElementById(button.dataset.target);
    const show = input.type === 'password';
    input.type = show ? 'text' : 'password';
    button.setAttribute('aria-pressed', String(show));
    button.setAttribute('aria-label', show ? 'Ẩn mật khẩu' : 'Hiển thị mật khẩu');
  });
});

const strengthBars = document.querySelectorAll('.password-strength span');
const strengthText = document.getElementById('strengthText');

password.addEventListener('input', () => {
  const value = password.value;
  let score = 0;
  if (value.length >= 8) score++;
  if (/[a-z]/.test(value) && /[A-Z]/.test(value)) score++;
  if (/\d/.test(value)) score++;
  if (/[^A-Za-z0-9]/.test(value)) score++;

  strengthBars.forEach((bar, index) => bar.classList.toggle('active', index < score));
  if (!value) strengthText.textContent = '';
  else if (score <= 1) strengthText.textContent = 'Weak password';
  else if (score <= 3) strengthText.textContent = 'Medium password';
  else strengthText.textContent = 'Strong password';
});

form.addEventListener('submit', event => {
  event.preventDefault();
  const valid = Object.values(fields).map(validateField).every(Boolean);

  if (valid) {
    const submitButton = form.querySelector('.submit-button');
    submitButton.textContent = 'Đăng ký thành công!';
    submitButton.disabled = true;
  }
});
