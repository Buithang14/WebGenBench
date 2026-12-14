const form = document.getElementById('login-form');
const emailInput = document.getElementById('email');
const passwordInput = document.getElementById('password');
const emailError = document.getElementById('email-error');
const passwordError = document.getElementById('password-error');
const successMessage = document.getElementById('success-message');
const passwordToggle = document.getElementById('password-toggle');

const emailPattern = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

function setFieldError(input, errorElement, message) {
  input.classList.toggle('invalid', Boolean(message));
  input.setAttribute('aria-invalid', message ? 'true' : 'false');
  errorElement.textContent = message;
}

function validateEmail() {
  const value = emailInput.value.trim();

  if (!value) {
    setFieldError(emailInput, emailError, 'Vui lòng nhập địa chỉ email.');
    return false;
  }

  if (!emailPattern.test(value)) {
    setFieldError(emailInput, emailError, 'Địa chỉ email không hợp lệ.');
    return false;
  }

  setFieldError(emailInput, emailError, '');
  return true;
}

function validatePassword() {
  const value = passwordInput.value;

  if (!value) {
    setFieldError(passwordInput, passwordError, 'Vui lòng nhập mật khẩu.');
    return false;
  }

  if (value.length < 6) {
    setFieldError(passwordInput, passwordError, 'Mật khẩu phải có ít nhất 6 ký tự.');
    return false;
  }

  setFieldError(passwordInput, passwordError, '');
  return true;
}

emailInput.addEventListener('blur', validateEmail);
passwordInput.addEventListener('blur', validatePassword);

emailInput.addEventListener('input', () => {
  if (emailInput.classList.contains('invalid')) validateEmail();
  successMessage.textContent = '';
});

passwordInput.addEventListener('input', () => {
  if (passwordInput.classList.contains('invalid')) validatePassword();
  successMessage.textContent = '';
});

passwordToggle.addEventListener('click', () => {
  const isHidden = passwordInput.type === 'password';
  passwordInput.type = isHidden ? 'text' : 'password';
  passwordToggle.setAttribute('aria-pressed', String(isHidden));
  passwordToggle.setAttribute('aria-label', isHidden ? 'Ẩn mật khẩu' : 'Hiện mật khẩu');
  passwordInput.focus();
});

form.addEventListener('submit', (event) => {
  event.preventDefault();

  const emailValid = validateEmail();
  const passwordValid = validatePassword();

  if (!emailValid || !passwordValid) {
    successMessage.textContent = '';
    const firstInvalid = !emailValid ? emailInput : passwordInput;
    firstInvalid.focus();
    return;
  }

  successMessage.textContent = 'Đăng nhập thành công!';
});

document.getElementById('forgot-link').addEventListener('click', (event) => {
  event.preventDefault();
});
