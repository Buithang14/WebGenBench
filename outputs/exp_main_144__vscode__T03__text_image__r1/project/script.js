const sidebar = document.getElementById('sidebar');
const menuButton = document.getElementById('menuButton');
const sidebarOverlay = document.getElementById('sidebarOverlay');
const searchInput = document.getElementById('searchInput');
const tableRows = [...document.querySelectorAll('#transactionTable tr')];
const emptyState = document.getElementById('emptyState');

function setMenu(open) {
  sidebar.classList.toggle('open', open);
  sidebarOverlay.classList.toggle('show', open);
  menuButton.setAttribute('aria-expanded', String(open));
}

menuButton.addEventListener('click', () => setMenu(!sidebar.classList.contains('open')));
sidebarOverlay.addEventListener('click', () => setMenu(false));

document.querySelectorAll('.nav-item').forEach(item => {
  item.addEventListener('click', event => {
    event.preventDefault();
    document.querySelectorAll('.nav-item').forEach(link => link.classList.remove('active'));
    item.classList.add('active');
    if (window.innerWidth <= 760) setMenu(false);
  });
});

searchInput.addEventListener('input', event => {
  const term = event.target.value.trim().toLowerCase();
  let visible = 0;

  tableRows.forEach(row => {
    const matches = row.textContent.toLowerCase().includes(term);
    row.style.display = matches ? '' : 'none';
    if (matches) visible++;
  });

  emptyState.style.display = visible ? 'none' : 'block';
});

window.addEventListener('resize', () => {
  if (window.innerWidth > 760) setMenu(false);
});
