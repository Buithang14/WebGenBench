(function () {
  "use strict";

  const form = document.getElementById("login-form");
  const emailInput = document.getElementById("email");
  const passwordInput = document.getElementById("password");
  const emailError = document.getElementById("email-error");
  const passwordError = document.getElementById("password-error");
  const successMessage = document.getElementById("success-message");
  const submitBtn = document.getElementById("submit-btn");
  const togglePassword = document.getElementById("toggle-password");
  const btnText = submitBtn.querySelector(".btn-text");
  const btnLoading = submitBtn.querySelector(".btn-loading");
  const iconEye = togglePassword.querySelector(".icon-eye");
  const iconEyeOff = togglePassword.querySelector(".icon-eye-off");

  const EMAIL_REGEX = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
  const MIN_PASSWORD_LENGTH = 6;

  function setError(input, errorEl, message) {
    input.classList.add("input-error");
    input.setAttribute("aria-invalid", "true");
    errorEl.textContent = message;
    errorEl.hidden = false;
  }

  function clearError(input, errorEl) {
    input.classList.remove("input-error");
    input.removeAttribute("aria-invalid");
    errorEl.textContent = "";
    errorEl.hidden = true;
  }

  function validateEmail() {
    const value = emailInput.value.trim();
    if (!value) {
      setError(emailInput, emailError, "Vui lòng nhập email của bạn.");
      return false;
    }
    if (!EMAIL_REGEX.test(value)) {
      setError(emailInput, emailError, "Email không đúng định dạng.");
      return false;
    }
    clearError(emailInput, emailError);
    return true;
  }

  function validatePassword() {
    const value = passwordInput.value;
    if (!value) {
      setError(passwordInput, passwordError, "Vui lòng nhập mật khẩu của bạn.");
      return false;
    }
    if (value.length < MIN_PASSWORD_LENGTH) {
      setError(
        passwordInput,
        passwordError,
        `Mật khẩu phải có ít nhất ${MIN_PASSWORD_LENGTH} ký tự.`
      );
      return false;
    }
    clearError(passwordInput, passwordError);
    return true;
  }

  function validateForm() {
    const emailValid = validateEmail();
    const passwordValid = validatePassword();
    return emailValid && passwordValid;
  }

  emailInput.addEventListener("input", function () {
    if (emailInput.classList.contains("input-error")) {
      validateEmail();
    }
  });

  passwordInput.addEventListener("input", function () {
    if (passwordInput.classList.contains("input-error")) {
      validatePassword();
    }
  });

  togglePassword.addEventListener("click", function () {
    const isPassword = passwordInput.type === "password";
    passwordInput.type = isPassword ? "text" : "password";
    togglePassword.setAttribute("aria-pressed", String(isPassword));
    togglePassword.setAttribute(
      "aria-label",
      isPassword ? "Ẩn mật khẩu" : "Hiện mật khẩu"
    );
    iconEye.style.display = isPassword ? "none" : "block";
    iconEyeOff.style.display = isPassword ? "block" : "none";
    passwordInput.focus();
  });

  form.addEventListener("submit", function (event) {
    event.preventDefault();

    if (!validateForm()) {
      const firstError = form.querySelector(".input-error");
      if (firstError) firstError.focus();
      return;
    }

    submitBtn.disabled = true;
    btnText.hidden = true;
    btnLoading.hidden = false;
    successMessage.hidden = true;

    setTimeout(function () {
      const email = emailInput.value.trim();
      const remember = document.getElementById("remember").checked;

      successMessage.textContent = remember
        ? `Đăng nhập thành công! Chào mừng ${email}.`
        : "Đăng nhập thành công! Chào mừng bạn.";
      successMessage.hidden = false;
      form.reset();
      clearError(emailInput, emailError);
      clearError(passwordInput, passwordError);

      submitBtn.disabled = false;
      btnText.hidden = false;
      btnLoading.hidden = true;
    }, 900);
  });
})();
