const form = document.getElementById('login-form');
const emailInput = document.getElementById('email');
const passwordInput = document.getElementById('password');
const emailError = document.getElementById('email-error');
const passwordError = document.getElementById('password-error');
const successMessage = document.getElementById('login-success');
const passwordToggle = document.getElementById('password-toggle');

function isValidEmail(value) {
  return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(value);
}

function validateEmail() {
  const value = emailInput.value.trim();

  if (!value) {
    emailError.textContent = 'Vui lòng nhập địa chỉ email.';
    emailInput.setAttribute('aria-invalid', 'true');
    return false;
  }

  if (!isValidEmail(value)) {
    emailError.textContent = 'Email không đúng định dạng.';
    emailInput.setAttribute('aria-invalid', 'true');
    return false;
  }

  emailError.textContent = '';
  emailInput.setAttribute('aria-invalid', 'false');
  return true;
}

function validatePassword() {
  const value = passwordInput.value;

  if (!value) {
    passwordError.textContent = 'Vui lòng nhập mật khẩu.';
    passwordInput.setAttribute('aria-invalid', 'true');
    return false;
  }

  if (value.length < 6) {
    passwordError.textContent = 'Mật khẩu phải có ít nhất 6 ký tự.';
    passwordInput.setAttribute('aria-invalid', 'true');
    return false;
  }

  passwordError.textContent = '';
  passwordInput.setAttribute('aria-invalid', 'false');
  return true;
}

emailInput.addEventListener('blur', validateEmail);
passwordInput.addEventListener('blur', validatePassword);

emailInput.addEventListener('input', () => {
  if (emailInput.getAttribute('aria-invalid') === 'true') {
    validateEmail();
  }
  successMessage.textContent = '';
});

passwordInput.addEventListener('input', () => {
  if (passwordInput.getAttribute('aria-invalid') === 'true') {
    validatePassword();
  }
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

  successMessage.textContent = '';
  const emailValid = validateEmail();
  const passwordValid = validatePassword();

  if (!emailValid || !passwordValid) {
    const firstInvalid = !emailValid ? emailInput : passwordInput;
    firstInvalid.focus();
    return;
  }

  successMessage.textContent = 'Đăng nhập thành công! Đang chuyển hướng…';
});
