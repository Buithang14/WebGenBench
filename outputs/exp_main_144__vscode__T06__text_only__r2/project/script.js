const form = document.getElementById('profile-form');
const avatarInput = document.getElementById('avatar-input');
const avatarPreview = document.getElementById('avatar-preview');
const bio = document.getElementById('bio');
const bioCount = document.getElementById('bio-count');
const cancelButton = document.getElementById('cancel-button');
const toast = document.getElementById('toast');
const navItems = document.querySelectorAll('.nav-item');
const panels = {
  profile: document.getElementById('profile-panel'),
  security: document.getElementById('security-panel'),
  notifications: document.getElementById('notifications-panel')
};

const originalValues = {
  fullName: document.getElementById('full-name').value,
  email: document.getElementById('email').value,
  jobTitle: document.getElementById('job-title').value,
  bio: bio.value,
  avatar: avatarPreview.src
};

function updateBioCount() {
  bioCount.textContent = bio.value.length;
}

bio.addEventListener('input', updateBioCount);
updateBioCount();

avatarInput.addEventListener('change', (event) => {
  const file = event.target.files[0];
  if (!file) return;

  if (file.size > 5 * 1024 * 1024) {
    avatarInput.value = '';
    alert('Ảnh đại diện không được vượt quá 5 MB.');
    return;
  }

  if (!file.type.startsWith('image/')) {
    avatarInput.value = '';
    alert('Vui lòng chọn một tệp hình ảnh.');
    return;
  }

  const reader = new FileReader();
  reader.onload = () => {
    avatarPreview.src = reader.result;
  };
  reader.readAsDataURL(file);
});

cancelButton.addEventListener('click', () => {
  document.getElementById('full-name').value = originalValues.fullName;
  document.getElementById('email').value = originalValues.email;
  document.getElementById('job-title').value = originalValues.jobTitle;
  bio.value = originalValues.bio;
  avatarPreview.src = originalValues.avatar;
  avatarInput.value = '';
  updateBioCount();
});

form.addEventListener('submit', (event) => {
  event.preventDefault();
  toast.classList.add('show');

  window.clearTimeout(form.toastTimer);
  form.toastTimer = window.setTimeout(() => {
    toast.classList.remove('show');
  }, 3000);
});

navItems.forEach((item) => {
  item.addEventListener('click', () => {
    const selectedTab = item.dataset.tab;

    navItems.forEach((nav) => nav.classList.toggle('active', nav === item));
    Object.entries(panels).forEach(([name, panel]) => {
      panel.hidden = name !== selectedTab;
    });

    const heading = selectedTab === 'profile'
      ? 'Hồ sơ cá nhân'
      : selectedTab === 'security'
        ? 'Bảo mật tài khoản'
        : 'Cài đặt thông báo';
    document.querySelector('.page-header h1').textContent = heading;
  });
});
