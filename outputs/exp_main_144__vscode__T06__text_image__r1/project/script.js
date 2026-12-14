const tabs = document.querySelectorAll('.tab');
const panels = document.querySelectorAll('.tab-panel');

const originalValues = {
  fullName: document.getElementById('fullName').value,
  email: document.getElementById('email').value,
  jobTitle: document.getElementById('jobTitle').value,
  timezone: document.getElementById('timezone').value,
  bio: document.getElementById('bio').value
};

tabs.forEach((tab) => {
  tab.addEventListener('click', () => {
    tabs.forEach((item) => item.classList.remove('active'));
    panels.forEach((panel) => panel.classList.remove('active'));
    tab.classList.add('active');
    document.getElementById(`${tab.dataset.tab}-panel`).classList.add('active');
  });
});

const avatarInput = document.getElementById('avatarInput');
const avatarPreview = document.getElementById('avatarPreview');
const changeAvatar = document.getElementById('changeAvatar');

changeAvatar.addEventListener('click', () => avatarInput.click());

avatarInput.addEventListener('change', (event) => {
  const file = event.target.files[0];
  if (!file) return;

  const reader = new FileReader();
  reader.addEventListener('load', () => {
    avatarPreview.style.backgroundImage = `url('${reader.result}')`;
    avatarPreview.textContent = '';
  });
  reader.readAsDataURL(file);
});

const form = document.getElementById('profileForm');
const toast = document.getElementById('toast');
let toastTimer;

form.addEventListener('submit', (event) => {
  event.preventDefault();

  toast.classList.add('show');
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => toast.classList.remove('show'), 3200);

  const headingName = document.querySelector('.profile-heading h1');
  const headingTitle = document.querySelector('.profile-heading p');
  headingName.textContent = document.getElementById('fullName').value.trim() || 'Johnathan Doe';
  headingTitle.textContent = document.getElementById('jobTitle').value.trim() || 'Chưa cập nhật tiêu đề công việc';
});

document.getElementById('cancelButton').addEventListener('click', () => {
  Object.entries(originalValues).forEach(([id, value]) => {
    document.getElementById(id).value = value;
  });
});

document.querySelectorAll('.toggle').forEach((toggle) => {
  toggle.addEventListener('click', () => toggle.classList.toggle('active'));
});
