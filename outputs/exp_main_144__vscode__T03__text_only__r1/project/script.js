const sidebar = document.getElementById('sidebar');
const overlay = document.getElementById('overlay');
const menuToggle = document.getElementById('menuToggle');
const searchInput = document.getElementById('searchInput');
const pageTitle = document.getElementById('pageTitle');
const navItems = document.querySelectorAll('.nav-item');

function setSidebar(open) {
  sidebar.classList.toggle('open', open);
  overlay.classList.toggle('show', open);
  menuToggle.setAttribute('aria-expanded', String(open));
}

menuToggle.addEventListener('click', () => {
  setSidebar(!sidebar.classList.contains('open'));
});

overlay.addEventListener('click', () => setSidebar(false));

navItems.forEach((item) => {
  item.addEventListener('click', (event) => {
    navItems.forEach((nav) => nav.classList.remove('active'));
    item.classList.add('active');
    pageTitle.textContent = item.dataset.title || 'Tổng quan';
    setSidebar(false);
  });
});

searchInput.addEventListener('input', (event) => {
  const query = event.target.value.trim().toLowerCase();
  const rows = document.querySelectorAll('tbody tr');

  rows.forEach((row) => {
    row.style.display = row.textContent.toLowerCase().includes(query) ? '' : 'none';
  });
});

document.addEventListener('keydown', (event) => {
  if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === 'k') {
    event.preventDefault();
    searchInput.focus();
  }
  if (event.key === 'Escape') {
    searchInput.blur();
    setSidebar(false);
  }
});

window.addEventListener('resize', () => {
  if (window.innerWidth > 760) setSidebar(false);
});
