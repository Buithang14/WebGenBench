const form = document.getElementById("registrationForm");

const fields = {
  fullName: document.getElementById("fullName"),
  phone: document.getElementById("phone"),
  email: document.getElementById("email"),
  password: document.getElementById("password"),
  confirmPassword: document.getElementById("confirmPassword"),
  terms: document.getElementById("terms")
};

const errors = {
  fullName: document.getElementById("fullNameError"),
  phone: document.getElementById("phoneError"),
  email: document.getElementById("emailError"),
  password: document.getElementById("passwordError"),
  confirmPassword: document.getElementById("confirmPasswordError"),
  terms: document.getElementById("termsError")
};

function setError(fieldName, message) {
  const field = fields[fieldName];
  errors[fieldName].textContent = message;

  if (fieldName !== "terms") {
    field.classList.toggle("invalid", Boolean(message));
    field.setAttribute("aria-invalid", Boolean(message));
  }
}

function validateFullName() {
  const value = fields.fullName.value.trim();
  setError("fullName", value ? "" : "Vui lòng nhập họ và tên.");
  return Boolean(value);
}

function validatePhone() {
  const value = fields.phone.value.trim();
  if (!value) {
    setError("phone", "Vui lòng nhập số điện thoại.");
    return false;
  }

  const phonePattern = /^[0-9+\s()-]{8,15}$/;
  if (!phonePattern.test(value)) {
    setError("phone", "Số điện thoại không hợp lệ.");
    return false;
  }

  setError("phone", "");
  return true;
}

function validateEmail() {
  const value = fields.email.value.trim();
  const emailPattern = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

  if (!value) {
    setError("email", "Vui lòng nhập email.");
    return false;
  }

  if (!emailPattern.test(value)) {
    setError("email", "Email không đúng định dạng.");
    return false;
  }

  setError("email", "");
  return true;
}

function validatePassword() {
  const value = fields.password.value;

  if (!value) {
    setError("password", "Vui lòng nhập mật khẩu.");
    return false;
  }

  if (value.length < 8) {
    setError("password", "Mật khẩu phải có ít nhất 8 ký tự.");
    return false;
  }

  setError("password", "");
  return true;
}

function validateConfirmPassword() {
  const value = fields.confirmPassword.value;

  if (!value) {
    setError("confirmPassword", "Vui lòng xác nhận mật khẩu.");
    return false;
  }

  if (value !== fields.password.value) {
    setError("confirmPassword", "Mật khẩu xác nhận không khớp.");
    return false;
  }

  setError("confirmPassword", "");
  return true;
}

function validateTerms() {
  const accepted = fields.terms.checked;
  setError("terms", accepted ? "" : "Vui lòng đồng ý với điều khoản và chính sách.");
  return accepted;
}

function updatePasswordStrength() {
  const password = fields.password.value;
  const bars = document.querySelectorAll(".strength-bars span");
  const strengthText = document.getElementById("strengthText");

  let strength = 0;
  if (password.length >= 8) strength++;
  if (/[a-z]/.test(password) && /[A-Z]/.test(password)) strength++;
  if (/\d/.test(password)) strength++;
  if (/[^A-Za-z0-9]/.test(password)) strength++;

  bars.forEach((bar, index) => {
    bar.classList.toggle("active", index < strength);
  });

  if (!password) {
    strengthText.textContent = "Mật khẩu mạnh";
  } else if (strength <= 1) {
    strengthText.textContent = "Mật khẩu yếu";
  } else if (strength === 2) {
    strengthText.textContent = "Mật khẩu trung bình";
  } else {
    strengthText.textContent = "Mật khẩu mạnh";
  }
}

document.querySelectorAll(".toggle-password").forEach((button) => {
  button.addEventListener("click", () => {
    const target = document.getElementById(button.dataset.target);
    const showing = target.type === "text";

    target.type = showing ? "password" : "text";
    button.setAttribute("aria-pressed", String(!showing));
    button.setAttribute("aria-label", showing ? "Hiện mật khẩu" : "Ẩn mật khẩu");
  });
});

fields.fullName.addEventListener("blur", validateFullName);
fields.phone.addEventListener("blur", validatePhone);
fields.email.addEventListener("blur", validateEmail);
fields.password.addEventListener("input", () => {
  updatePasswordStrength();
  if (fields.password.value) validatePassword();
  if (fields.confirmPassword.value) validateConfirmPassword();
});
fields.confirmPassword.addEventListener("input", validateConfirmPassword);
fields.terms.addEventListener("change", validateTerms);

form.addEventListener("submit", (event) => {
  event.preventDefault();

  const valid = [
    validateFullName(),
    validatePhone(),
    validateEmail(),
    validatePassword(),
    validateConfirmPassword(),
    validateTerms()
  ].every(Boolean);

  if (!valid) {
    const firstInvalid = form.querySelector(".invalid, input[type='checkbox']:not(:checked)");
    if (firstInvalid) firstInvalid.focus();
    return;
  }

  const submitButton = form.querySelector(".submit-button");
  submitButton.textContent = "Đăng ký thành công!";
  submitButton.classList.add("success");

  setTimeout(() => {
    submitButton.textContent = "Đăng ký ngay";
    submitButton.classList.remove("success");
  }, 2500);
});

updatePasswordStrength();
