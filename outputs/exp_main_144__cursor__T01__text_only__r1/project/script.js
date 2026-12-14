(function () {
  var form = document.getElementById("login-form");
  var header = document.getElementById("card-header");
  var emailInput = document.getElementById("email");
  var passwordInput = document.getElementById("password");
  var emailError = document.getElementById("email-error");
  var passwordError = document.getElementById("password-error");
  var toggleBtn = document.getElementById("toggle-password");
  var iconShow = toggleBtn.querySelector(".icon-show");
  var iconHide = toggleBtn.querySelector(".icon-hide");
  var forgotLink = document.getElementById("forgot-link");
  var forgotNote = document.getElementById("quen-mat-khau");
  var success = document.getElementById("success");
  var successEmail = document.getElementById("success-email");
  var successTitle = document.getElementById("success-title");
  var resetBtn = document.getElementById("reset-login");

  var emailPattern = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;

  function setError(input, errorEl, message) {
    if (message) {
      errorEl.textContent = message;
      errorEl.hidden = false;
      input.setAttribute("aria-invalid", "true");
      return;
    }
    errorEl.textContent = "";
    errorEl.hidden = true;
    input.setAttribute("aria-invalid", "false");
  }

  function validateEmail() {
    var value = emailInput.value.trim();
    if (!value) {
      setError(emailInput, emailError, "Vui lòng nhập email.");
      return false;
    }
    if (!emailPattern.test(value)) {
      setError(emailInput, emailError, "Email không đúng định dạng.");
      return false;
    }
    setError(emailInput, emailError, "");
    return true;
  }

  function validatePassword() {
    var value = passwordInput.value;
    if (!value.trim()) {
      setError(passwordInput, passwordError, "Vui lòng nhập mật khẩu.");
      return false;
    }
    if (value.length < 6) {
      setError(passwordInput, passwordError, "Mật khẩu phải có tối thiểu 6 ký tự.");
      return false;
    }
    setError(passwordInput, passwordError, "");
    return true;
  }

  toggleBtn.addEventListener("click", function () {
    var willShow = passwordInput.type === "password";
    passwordInput.type = willShow ? "text" : "password";
    toggleBtn.setAttribute("aria-pressed", willShow ? "true" : "false");
    toggleBtn.setAttribute("aria-label", willShow ? "Ẩn mật khẩu" : "Hiện mật khẩu");
    iconShow.hidden = willShow;
    iconHide.hidden = !willShow;
  });

  emailInput.addEventListener("input", function () {
    if (emailInput.getAttribute("aria-invalid") === "true") {
      validateEmail();
    }
  });

  passwordInput.addEventListener("input", function () {
    if (passwordInput.getAttribute("aria-invalid") === "true") {
      validatePassword();
    }
  });

  forgotLink.addEventListener("click", function (event) {
    event.preventDefault();
    forgotNote.hidden = false;
    forgotNote.focus();
  });

  form.addEventListener("submit", function (event) {
    event.preventDefault();
    var emailOk = validateEmail();
    var passwordOk = validatePassword();

    if (!emailOk || !passwordOk) {
      if (!emailOk) {
        emailInput.focus();
      } else {
        passwordInput.focus();
      }
      return;
    }

    successEmail.textContent = emailInput.value.trim();
    form.hidden = true;
    header.hidden = true;
    success.hidden = false;
    successTitle.focus();
  });

  resetBtn.addEventListener("click", function () {
    form.reset();
    passwordInput.type = "password";
    toggleBtn.setAttribute("aria-pressed", "false");
    toggleBtn.setAttribute("aria-label", "Hiện mật khẩu");
    iconShow.hidden = false;
    iconHide.hidden = true;
    setError(emailInput, emailError, "");
    setError(passwordInput, passwordError, "");
    forgotNote.hidden = true;
    success.hidden = true;
    header.hidden = false;
    form.hidden = false;
    emailInput.focus();
  });
})();
