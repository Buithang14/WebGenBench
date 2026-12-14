const tabs = document.querySelectorAll('.tab');
const panels = document.querySelectorAll('.tab-panel');
const profileForm = document.getElementById('profileForm');
const cancelBtn = document.getElementById('cancelBtn');
const avatarInput = document.getElementById('avatarInput');
const avatarPreview = document.getElementById('avatarPreview');
const avatarInitials = document.getElementById('avatarInitials');
const fullName = document.getElementById('fullName');
const jobTitle = document.getElementById('jobTitle');
const headerName = document.getElementById('headerName');
const headerTitle = document.getElementById('headerTitle');
const toast = document.getElementById('toast');

let toastTimer;

function showToast() {
  clearTimeout(toastTimer);
  toast.classList.add('show');
  toastTimer = setTimeout(() => toast.classList.remove('show'), 3000);
}

function snapshotForm(form) {
  const values = {};
  new FormData(form).forEach((value, key) => {
    values[key] = value;
  });
  return values;
}

function restoreForm(form, values) {
  Object.entries(values).forEach(([key, value]) => {
    const field = form.elements[key];
    if (field) field.value = value;
  });
}

const initialProfile = snapshotForm(profileForm);


tabs.forEach((tab) => {
  tab.addEventListener('click', () => {
    tabs.forEach((item) => item.classList.remove('active'));
    panels.forEach((panel) => panel.classList.remove('active'));
    tab.classList.add('active');
    document.querySelector(`[data-panel="${tab.dataset.tab}"]`).classList.add('active');
  });
});

avatarInput.addEventListener('change', (event) => {
  const file = event.target.files[0];
  if (!file) return;

  const reader = new FileReader();
  reader.onload = () => {
    avatarPreview.src = reader.result;
    avatarPreview.hidden = false;
    avatarInitials.hidden = true;
  };
  reader.readAsDataURL(file);
});

fullName.addEventListener('input', () => {
  headerName.textContent = fullName.value.trim() || 'Johnathan Doe';
});

jobTitle.addEventListener('input', () => {
  headerTitle.textContent = jobTitle.value.trim() || 'Senior AI Engineer & Benchmark Lead';
});

cancelBtn.addEventListener('click', () => {
  restoreForm(profileForm, initialProfile);
  headerName.textContent = initialProfile.fullName;
  headerTitle.textContent = initialProfile.jobTitle;
});

profileForm.addEventListener('submit', (event) => {
  event.preventEvent?.();
  event.preventDefault();
  showToast();
});

document.querySelectorAll('.tab-panel:not([data-panel="profile"])').forEach((form) => {
  form.addEventListener('submit', (event) => {
    event.preventDefault();
    showToast();
  });
});
