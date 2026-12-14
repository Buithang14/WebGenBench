const form = document.getElementById('login-form');
const emailInput = document.getElementById('email');
const passwordInput = document.getElementById('password');
const emailError = document.getElementById('email-error');
const passwordError = document.getElementById('password-error');
const successMessage = document.getElementById('success-message');
const passwordToggle = document.getElementById('password-toggle');

function validateEmail() {
  const email = emailInput.value.trim();
  const emailPattern = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

  if (!email) {
    emailError.textContent = 'Please enter your email address.';
  } else if (!emailPattern.test(email)) {
    emailError.textContent = 'Please enter a valid email address.';
  } else {
    emailError.textContent = '';
    return true;
  }

  emailInput.classList.add('invalid');
  emailInput.setAttribute('aria-invalid', 'true');
  return false;
}

function validatePassword() {
  const password = passwordInput.value;

  if (!password) {
    passwordError.textContent = 'Please enter your password.';
  } else if (password.length < 6) {
    passwordError.textContent = 'Password must be at least 6 characters.';
  } else {
    passwordError.textContent = '';
    return true;
  }

  passwordInput.classList.add('invalid');
  passwordInput.setAttribute('aria-invalid', 'true');
  return false;
}

emailInput.addEventListener('input', () => {
  if (emailInput.classList.contains('invalid')) {
    validateEmail();
  }
  successMessage.textContent = '';
});

passwordInput.addEventListener('input', () => {
  if (passwordInput.classList.contains('invalid')) {
    validatePassword();
  }
  successMessage.textContent = '';
});

passwordToggle.addEventListener('click', () => {
  const isHidden = passwordInput.type === 'password';
  passwordInput.type = isHidden ? 'text' : 'password';
  passwordToggle.setAttribute('aria-label', isHidden ? 'Hide password' : 'Show password');
  passwordToggle.setAttribute('aria-pressed', String(isHidden));
});

form.addEventListener('submit', (event) => {
  event.preventDefault();
  successMessage.textContent = '';

  emailInput.classList.remove('invalid');
  passwordInput.classList.remove('invalid');
  emailInput.removeAttribute('aria-invalid');
  passwordInput.removeAttribute('aria-invalid');

  const emailIsValid = validateEmail();
  const passwordIsValid = validatePassword();

  if (emailIsValid && passwordIsValid) {
    successMessage.textContent = 'Login successful! Welcome back.';
  } else {
    const firstInvalidInput = !emailIsValid ? emailInput : passwordInput;
    firstInvalidInput.focus();
  }
});
