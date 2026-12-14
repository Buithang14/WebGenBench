const menuButton = document.getElementById('menuButton');
const sidebar = document.getElementById('sidebar');
const overlay = document.getElementById('overlay');

function closeMenu() {
  sidebar.classList.remove('open');
  overlay.classList.remove('show');
  menuButton.setAttribute('aria-expanded', 'false');
}

menuButton.addEventListener('click', () => {
  const isOpen = sidebar.classList.toggle('open');
  overlay.classList.toggle('show', isOpen);
  menuButton.setAttribute('aria-expanded', String(isOpen));
});

overlay.addEventListener('click', closeMenu);

const searchInput = document.getElementById('searchInput');
const rows = Array.from(document.querySelectorAll('#transactionBody tr'));
const noResults = document.getElementById('noResults');
const transactionCount = document.getElementById('transactionCount');

searchInput.addEventListener('input', (event) => {
  const query = event.target.value.trim().toLowerCase();
  let visible = 0;

  rows.forEach((row) => {
    const matches = row.textContent.toLowerCase().includes(query);
    row.style.display = matches ? '' : 'none';
    if (matches) visible += 1;
  });

  noResults.style.display = visible ? 'none' : 'block';
  transactionCount.textContent = query
    ? `${visible} giao dịch phù hợp`
    : 'Các giao dịch mới cập nhật';
});

document.querySelectorAll('.nav-item').forEach((item) => {
  item.addEventListener('click', (event) => {
    event.preventDefault();
    document.querySelectorAll('.nav-item').forEach((link) => link.classList.remove('active'));
    item.classList.add('active');
    if (window.innerWidth <= 760) closeMenu();
  });
});
