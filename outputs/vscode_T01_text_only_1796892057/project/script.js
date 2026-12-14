const form = document.getElementById("login-form");
const emailInput = document.getElementById("email");
const passwordInput = document.getElementById("password");
const emailError = document.getElementById("email-error");
const passwordError = document.getElementById("password-error");
const successMessage = document.getElementById("success-message");
const passwordToggle = document.querySelector(".password-toggle");

const emailPattern = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

function setFieldError(input, errorElement, message) {
  errorElement.textContent = message;
  input.classList.toggle("input-error", Boolean(message));
  input.setAttribute("aria-invalid", Boolean(message).toString());
}

function validateEmail() {
  const value = emailInput.value.trim();

  if (!value) {
    setFieldError(emailInput, emailError, "Vui lòng nhập email.");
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
  if (emailInput.classList.contains("input-error")) validateEmail();
  successMessage.textContent = "";
});

passwordInput.addEventListener("input", () => {
  if (passwordInput.classList.contains("input-error")) validatePassword();
  successMessage.textContent = "";
});

passwordToggle.addEventListener("click", () => {
  const isHidden = passwordInput.type === "password";
  passwordInput.type = isHidden ? "text" : "password";
  passwordToggle.setAttribute("aria-pressed", isHidden.toString());
  passwordToggle.setAttribute("aria-label", isHidden ? "Ẩn mật khẩu" : "Hiện mật khẩu");
});

form.addEventListener("submit", (event) => {
  event.preventDefault();
  successMessage.textContent = "";

  const emailIsValid = validateEmail();
  const passwordIsValid = validatePassword();

  if (!emailIsValid || !passwordIsValid) {
    const firstInvalid = !emailIsValid ? emailInput : passwordInput;
    firstInvalid.focus();
    return;
  }

  successMessage.textContent = "Đăng nhập thành công!";
});

document.getElementById("forgot-password").addEventListener("click", (event) => {
  event.preventDefault();
});
