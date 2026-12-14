const form = document.getElementById('registrationForm');
const fullName = document.getElementById('fullName');
const email = document.getElementById('email');
const password = document.getElementById('password');
const confirmPassword = document.getElementById('confirmPassword');
const phone = document.getElementById('phone');
const agreement = document.getElementById('agreement');
const successMessage = document.getElementById('successMessage');

const fields = { fullName, email, password, confirmPassword, phone };

function setError(field, message) {
  const group = field.closest('.field-group');
  const error = document.getElementById(`${field.id}Error`);
  group.classList.toggle('has-error', Boolean(message));
  error.textContent = message;
  field.setAttribute('aria-invalid', message ? 'true' : 'false');
}

function validateEmail(value) {
  return /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(value);
}

function validateField(field) {
  const value = field.value.trim();

  if (field === fullName) {
    setError(field, value ? '' : 'Vui lòng nhập họ và tên.');
  } else if (field === email) {
    if (!value) setError(field, 'Vui lòng nhập email.');
    else if (!validateEmail(value)) setError(field, 'Email không đúng định dạng.');
    else setError(field, '');
  } else if (field === password) {
    if (!value) setError(field, 'Vui lòng nhập mật khẩu.');
    else if (value.length < 8) setError(field, 'Mật khẩu phải có ít nhất 8 ký tự.');
    else setError(field, '');

    if (confirmPassword.value) validateField(confirmPassword);
  } else if (field === confirmPassword) {
    if (!value) setError(field, 'Vui lòng xác nhận mật khẩu.');
    else if (value !== password.value) setError(field, 'Mật khẩu xác nhận không khớp.');
    else setError(field, '');
  } else if (field === phone) {
    setError(field, value ? '' : 'Vui lòng nhập số điện thoại.');
  }
}

Object.values(fields).forEach((field) => {
  field.addEventListener('blur', () => validateField(field));
  field.addEventListener('input', () => {
    if (field.closest('.field-group').classList.contains('has-error')) validateField(field);
    successMessage.classList.remove('show');
  });
});

document.querySelectorAll('.toggle-password').forEach((button) => {
  button.addEventListener('click', () => {
    const input = document.getElementById(button.dataset.target);
    const isPassword = input.type === 'password';
    input.type = isPassword ? 'text' : 'password';
    button.classList.toggle('is-visible', isPassword);
    button.setAttribute('aria-pressed', String(isPassword));
    button.setAttribute('aria-label', isPassword ? 'Ẩn mật khẩu' : 'Hiện mật khẩu');
  });
});

agreement.addEventListener('change', () => {
  agreement.closest('.agreement-wrap').classList.remove('has-error');
  document.getElementById('agreementError').textContent = '';
  successMessage.classList.remove('show');
});

form.addEventListener('submit', (event) => {
  event.preventEvent?.();
  event.preventDefault();
  successMessage.classList.remove('show');

  Object.values(fields).forEach(validateField);

  const agreementWrap = agreement.closest('.agreement-wrap');
  const agreementError = document.getElementById('agreementError');
  if (!agreement.checked) {
    agreementWrap.classList.add('has-error');
    agreementError.textContent = 'Vui lòng đồng ý với điều khoản để tiếp tục.';
  } else {
    agreementWrap.classList.remove('has-error');
    agreementError.textContent = '';
  }

  const hasErrors = document.querySelectorAll('.field-group.has-error').length > 0 || !agreement.checked;
  if (!hasErrors) {
    successMessage.classList.add('show');
    form.reset();
    Object.values(fields).forEach((field) => {
      setError(field, '');
    });
    document.querySelectorAll('.toggle-password').forEach((button) => {
      const input = document.getElementById(button.dataset.target);
      input.type = 'password';
      button.classList.remove('is-visible');
      button.setAttribute('aria-pressed', 'false');
    });
  } else {
    const firstError = form.querySelector('[aria-invalid="true"]') || agreement;
    firstError.focus();
  }
});
