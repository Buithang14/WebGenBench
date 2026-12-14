const form = document.getElementById("login-form");
const emailInput = document.getElementById("email");
const passwordInput = document.getElementById("password");
const emailError = document.getElementById("email-error");
const passwordError = document.getElementById("password-error");
const formStatus = document.getElementById("form-status");
const togglePassword = document.querySelector(".toggle-password");

const emailPattern = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

function setFieldError(input, errorElement, message) {
  errorElement.textContent = message;
  input.classList.toggle("invalid", Boolean(message));
  input.setAttribute("aria-invalid", message ? "true" : "false");
}

function validateEmail() {
  const value = emailInput.value.trim();

  if (!value) {
    setFieldError(emailInput, emailError, "Vui lòng nhập địa chỉ email.");
    return false;
  }

  if (!emailPattern.test(value)) {
    setFieldError(emailInput, emailError, "Địa chỉ email không đúng định dạng.");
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

togglePassword.addEventListener("click", () => {
  const isHidden = passwordInput.type === "password";
  passwordInput.type = isHidden ? "text" : "password";
  togglePassword.setAttribute("aria-pressed", String(isHidden));
  togglePassword.setAttribute("aria-label", isHidden ? "Ẩn mật khẩu" : "Hiện mật khẩu");
  passwordInput.focus();
});

emailInput.addEventListener("input", () => {
  if (emailInput.classList.contains("invalid")) validateEmail();
  formStatus.textContent = "";
  formStatus.classList.remove("error");
});

passwordInput.addEventListener("input", () => {
  if (passwordInput.classList.contains("invalid")) validatePassword();
  formStatus.textContent = "";
  formStatus.classList.remove("error");
});

form.addEventListener("submit", (event) => {
  event.preventDefault();

  const emailValid = validateEmail();
  const passwordValid = validatePassword();

  if (!emailValid || !passwordValid) {
    formStatus.textContent = "Vui lòng kiểm tra lại thông tin đăng nhập.";
    formStatus.classList.add("error");

    if (!emailValid) {
      emailInput.focus();
    } else {
      passwordInput.focus();
    }
    return;
  }

  formStatus.classList.remove("error");
  formStatus.textContent = "Đăng nhập thành công!";
});
