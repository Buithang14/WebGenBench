const form = document.getElementById("login-form");
const emailInput = document.getElementById("email");
const passwordInput = document.getElementById("password");
const emailError = document.getElementById("email-error");
const passwordError = document.getElementById("password-error");
const successMessage = document.getElementById("success-message");
const passwordToggle = document.getElementById("password-toggle");
const forgotPassword = document.getElementById("forgot-password");

const emailPattern = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

function setFieldError(input, errorElement, message) {
  errorElement.textContent = message;
  input.setAttribute("aria-invalid", message ? "true" : "false");
}

function validateEmail() {
  const value = emailInput.value.trim();

  if (!value) {
    setFieldError(emailInput, emailError, "Vui lòng nhập địa chỉ email.");
    return false;
  }

  if (!emailPattern.test(value)) {
    setFieldError(emailInput, emailError, "Email không đúng định dạng.");
    return false;
  }

  setFieldError(emailInput, emailError, "");
  return true;
}

function validatePassword() {
  const value = passwordInput.value;

  if (!value) {
    setFieldError(passwordInput, passwordError, "Vui lòng nhập mật khẩu.");
    return false;
  }

  if (value.length < 6) {
    setFieldError(passwordInput, passwordError, "Mật khẩu phải có ít nhất 6 ký tự.");
    return false;
  }

  setFieldError(passwordInput, passwordError, "");
  return true;
}

emailInput.addEventListener("blur", validateEmail);
passwordInput.addEventListener("blur", validatePassword);

emailInput.addEventListener("input", () => {
  if (emailInput.getAttribute("aria-invalid") === "true") {
    validateEmail();
  }
  successMessage.textContent = "";
});

passwordInput.addEventListener("input", () => {
  if (passwordInput.getAttribute("aria-invalid") === "true") {
    validatePassword();
  }
  successMessage.textContent = "";
});

passwordToggle.addEventListener("click", () => {
  const isHidden = passwordInput.type === "password";
  passwordInput.type = isHidden ? "text" : "password";
  passwordToggle.setAttribute("aria-pressed", String(isHidden));
  passwordToggle.setAttribute("aria-label", isHidden ? "Ẩn mật khẩu" : "Hiện mật khẩu");
  passwordInput.focus();
});

forgotPassword.addEventListener("click", (event) => {
  event.preventDefault();
});

form.addEventListener("submit", (event) => {
  event.preventDefault();

  const emailIsValid = validateEmail();
  const passwordIsValid = validatePassword();

  successMessage.textContent = "";

  if (!emailIsValid || !passwordIsValid) {
    const firstInvalid = !emailIsValid ? emailInput : passwordInput;
    firstInvalid.focus();
    return;
  }

  successMessage.textContent = "Đăng nhập thành công!";
});
