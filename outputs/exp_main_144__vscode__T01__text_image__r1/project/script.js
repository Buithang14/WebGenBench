const form = document.getElementById('login-form');
const emailInput = document.getElementById('email');
const passwordInput = document.getElementById('password');
const emailError = document.getElementById('email-error');
const passwordError = document.getElementById('password-error');
const formStatus = document.getElementById('form-status');
const passwordToggle = document.querySelector('.password-toggle');

const emailPattern = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

function setFieldError(input, errorElement, message) {
  errorElement.textContent = message;
  input.setAttribute('aria-invalid', message ? 'true' : 'false');
}

function validateEmail() {
  const email = emailInput.value.trim();

  if (!email) {
    setFieldError(emailInput, emailError, 'Please enter your email address.');
    return false;
  }

  if (!emailPattern.test(email)) {
    setFieldError(emailInput, emailError, 'Please enter a valid email address.');
    return false;
  }

  setFieldError(emailInput, emailError, '');
  return true;
}

function validatePassword() {
  const password = passwordInput.value;

  if (!password) {
    setFieldError(passwordInput, passwordError, 'Please enter your password.');
    return false;
  }

  if (password.length < 6) {
    setFieldError(passwordInput, passwordError, 'Password must be at least 6 characters.');
    return false;
  }

  setFieldError(passwordInput, passwordError, '');
  return true;
}

passwordToggle.addEventListener('click', () => {
  const isHidden = passwordInput.type === 'password';
  passwordInput.type = isHidden ? 'text' : 'password';
  passwordToggle.setAttribute('aria-label', isHidden ? 'Hide password' : 'Show password');
});

emailInput.addEventListener('blur', validateEmail);
passwordInput.addEventListener('blur', validatePassword);

emailInput.addEventListener('input', () => {
  if (emailInput.getAttribute('aria-invalid') === 'true') validateEmail();
  formStatus.textContent = '';
});

passwordInput.addEventListener('input', () => {
  if (passwordInput.getAttribute('aria-invalid') === 'true') validatePassword();
  formStatus.textContent = '';
});

form.addEventListener('submit', (event) => {
  event.preventDefault();

  const emailValid = validateEmail();
  const passwordValid = validatePassword();

  if (!emailValid || !passwordValid) {
    formStatus.textContent = '';
    (!emailValid ? emailInput : passwordInput).focus();
    return;
  }

  formStatus.textContent = 'Sign-in successful! Redirecting…';
});
