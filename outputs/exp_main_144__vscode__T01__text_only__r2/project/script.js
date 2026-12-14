const form = document.getElementById('login-form');
const emailInput = document.getElementById('email');
const passwordInput = document.getElementById('password');
const emailError = document.getElementById('email-error');
const passwordError = document.getElementById('password-error');
const successMessage = document.getElementById('success-message');
const passwordToggle = document.querySelector('.password-toggle');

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
    setFieldError(emailInput, emailError, 'Email không đúng định dạng.');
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

passwordToggle.addEventListener('click', () => {
  const shouldShow = passwordInput.type === 'password';
  passwordInput.type = shouldShow ? 'text' : 'password';
  passwordToggle.classList.toggle('is-visible', shouldShow);
  passwordToggle.setAttribute('aria-pressed', String(shouldShow));
  passwordToggle.setAttribute('aria-label', shouldShow ? 'Ẩn mật khẩu' : 'Hiển thị mật khẩu');
  passwordInput.focus();
});

emailInput.addEventListener('input', () => {
  if (emailInput.classList.contains('invalid')) validateEmail();
  successMessage.textContent = '';
});

passwordInput.addEventListener('input', () => {
  if (passwordInput.classList.contains('invalid')) validatePassword();
  successMessage.textContent = '';
});

form.addEventListener('submit', (event) => {
  event.preventDefault();
  successMessage.textContent = '';

  const isEmailValid = validateEmail();
  const isPasswordValid = validatePassword();

  if (!isEmailValid || !isPasswordValid) {
    const firstInvalid = !isEmailValid ? emailInput : passwordInput;
    firstInvalid.focus();
    return;
  }

  successMessage.textContent = 'Đăng nhập thành công!';
});
