const form = document.getElementById('registerForm');

const fields = {
  fullName: {
    input: document.getElementById('fullName'),
    error: document.getElementById('fullNameError'),
    validate(value) {
      return value.trim() ? '' : 'Vui lòng nhập họ và tên.';
    }
  },
  email: {
    input: document.getElementById('email'),
    error: document.getElementById('emailError'),
    validate(value) {
      if (!value.trim()) return 'Vui lòng nhập email.';
      return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(value.trim()) ? '' : 'Email không đúng định dạng.';
    }
  },
  password: {
    input: document.getElementById('password'),
    error: document.getElementById('passwordError'),
    validate(value) {
      if (!value) return 'Vui lòng nhập mật khẩu.';
      return value.length >= 8 ? '' : 'Mật khẩu phải có ít nhất 8 ký tự.';
    }
  },
  confirmPassword: {
    input: document.getElementById('confirmPassword'),
    error: document.getElementById('confirmPasswordError'),
    validate(value) {
      if (!value) return 'Vui lòng xác nhận mật khẩu.';
      return value === fields.password.input.value ? '' : 'Mật khẩu xác nhận không khớp.';
    }
  },
  phone: {
    input: document.getElementById('phone'),
    error: document.getElementById('phoneError'),
    validate(value) {
      return value.trim() ? '' : 'Vui lòng nhập số điện thoại.';
    }
  }
};

const terms = document.getElementById('terms');
const termsError = document.getElementById('termsError');

function setFieldState(field, message) {
  const wrap = field.input.closest('.input-wrap');
  field.error.textContent = message;
  wrap.classList.toggle('invalid', Boolean(message));
  wrap.classList.toggle('valid', !message && Boolean(field.input.value));
  field.input.setAttribute('aria-invalid', message ? 'true' : 'false');
}

Object.values(fields).forEach((field) => {
  field.input.addEventListener('blur', () => {
    setFieldState(field, field.validate(field.input.value));
  });

  field.input.addEventListener('input', () => {
    if (field.error.textContent) {
      setFieldState(field, field.validate(field.input.value));
    }
    if (field.input === fields.password.input && fields.confirmPassword.error.textContent) {
      setFieldState(fields.confirmPassword, fields.confirmPassword.validate(fields.confirmPassword.input.value));
    }
  });
});

document.querySelectorAll('.toggle-password').forEach((button) => {
  button.addEventListener('click', () => {
    const input = document.getElementById(button.dataset.target);
    const show = input.type === 'password';
    input.type = show ? 'text' : 'password';
    button.setAttribute('aria-pressed', show ? 'true' : 'false');
    button.setAttribute('aria-label', show ? 'Ẩn mật khẩu' : 'Hiện mật khẩu');
  });
});

terms.addEventListener('change', () => {
  termsError.textContent = terms.checked ? '' : termsError.textContent;
});

form.addEventListener('submit', (event) => {
  event.preventDefault();
  let firstInvalid = null;

  Object.values(fields).forEach((field) => {
    const message = field.validate(field.input.value);
    setFieldState(field, message);
    if (message && !firstInvalid) firstInvalid = field.input;
  });

  termsError.textContent = terms.checked ? '' : 'Vui lòng đồng ý với điều khoản và chính sách.';
  if (!terms.checked && !firstInvalid) firstInvalid = terms;

  if (firstInvalid) {
    firstInvalid.focus();
    return;
  }

  const submitButton = form.querySelector('.submit-button');
  submitButton.queryContent = submitButton.innerHTML;
  submitButton.innerHTML = '<span>Đăng ký thành công!</span>';
  submitButton.disabled = true;

  setTimeout(() => {
    submitButton.innerHTML = '<span>Đăng Ký Ngay</span><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14m-5-5 5 5-5 5" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>';
    submitButton.disabled = false;
  }, 1800);
});
