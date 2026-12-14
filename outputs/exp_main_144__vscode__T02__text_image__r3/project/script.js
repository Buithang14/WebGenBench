const form = document.getElementById('registerForm');
const fullName = document.getElementById('fullName');
const phone = document.getElementById('phone');
const email = document.getElementById('email');
const password = document.getElementById('password');
const confirmPassword = document.getElementById('confirmPassword');
const terms = document.getElementById('terms');

const setError = (input, messageId, message) => {
  const error = document.getElementById(messageId);
  error.textContent = message;
  if (input) input.classList.toggle('invalid', Boolean(message));
};

const validateEmail = (value) => /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(value);

function validatePasswordStrength() {
  const value = password.value;
  const strength = document.querySelector('.strength');
  const text = document.getElementById('strengthText');
  let score = 0;

  if (value.length >= 8) score++;
  if (/[a-z]/.test(value) && /[A-Z]/.test(value)) score++;
  if (/\d/.test(value)) score++;
  if (/[^A-Za-z0-9]/.test(value)) score++;

  strength.dataset.level = value ? String(score) : '';
  const labels = ['', 'Yếu', 'Trung bình', 'Khá mạnh', 'Mật khẩu mạnh'];
  text.textContent = value ? labels[score] : 'Ít nhất 8 ký tự';
  text.style.color = score >= 3 ? '#08a98a' : '#ef4444';
}

password.addEventListener('input', () => {
  validatePasswordStrength();
  if (password.value) setError(password, 'passwordError', password.value.length < 8 ? 'Mật khẩu phải có ít nhất 8 ký tự.' : '');
});

confirmPassword.addEventListener('input', () => {
  if (confirmPassword.value) {
    setError(confirmPassword, 'confirmPasswordError', confirmPassword.value !== password.value ? 'Mật khẩu xác nhận không khớp.' : '');
  }
});

email.addEventListener('blur', () => {
  if (email.value && !validateEmail(email.value)) setError(email, 'emailError', 'Email không đúng định dạng.');
});

fullName.addEventListener('input', () => {
  if (fullName.value.trim()) setError(fullName, 'fullNameError', '');
});
phone.addEventListener('input', () => {
  if (phone.value.trim()) setError(phone, 'phoneError', '');
});
email.addEventListener('input', () => {
  if (email.value && validateEmail(email.value)) setError(email, 'emailError', '');
});
terms.addEventListener('change', () => {
  if (terms.checked) setError(null, 'termsError', '');
});

document.querySelectorAll('.toggle-password').forEach((button) => {
  button.addEventListener('click', () => {
    const input = document.getElementById(button.dataset.target);
    const show = input.type === 'password';
    input.type = show ? 'text' : 'password';
    button.setAttribute('aria-pressed', String(show));
    button.setAttribute('aria-label', show ? 'Ẩn mật khẩu' : 'Hiện mật khẩu');
  });
});

form.addEventListener('submit', (event) => {
  event.preventDefault();

  setError(fullName, 'fullNameError', fullName.value.trim() ? '' : 'Vui lòng nhập họ và tên.');
  setError(phone, 'phoneError', phone.value.trim() ? '' : 'Vui lòng nhập số điện thoại.');
  setError(email, 'emailError', !email.value.trim() ? 'Vui lòng nhập email.' : (!validateEmail(email.value) ? 'Email không đúng định dạng.' : ''));
  setError(password, 'passwordError', !password.value ? 'Vui lòng nhập mật khẩu.' : (password.value.length < 8 ? 'Mật khẩu phải có ít nhất 8 ký tự.' : ''));
  setError(confirmPassword, 'confirmPasswordError', !confirmPassword.value ? 'Vui lòng xác nhận mật khẩu.' : (confirmPassword.value !== password.value ? 'Mật khẩu xác nhận không khớp.' : ''));
  setError(null, 'termsError', terms.checked ? '' : 'Vui lòng đồng ý với điều khoản và chính sách.');

  const hasError = document.querySelectorAll('.error:not(:empty)').length > 0;
  if (!hasError) {
    alert('Đăng ký thành công!');
    form.reset();
    document.querySelector('.strength').removeAttribute('data-level');
    document.getElementById('strengthText').textContent = 'Ít nhất 8 ký tự';
  } else {
    const firstInvalid = form.querySelector('.invalid');
    if (firstInvalid) firstInvalid.focus();
  }
});
