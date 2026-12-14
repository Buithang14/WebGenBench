const sidebar = document.getElementById('sidebar');
const sidebarOverlay = document.getElementById('sidebarOverlay');
const menuButton = document.getElementById('menuButton');
const searchInput = document.getElementById('searchInput');
const transactionRows = Array.from(document.querySelectorAll('#transactionBody tr'));

function setSidebar(open) {
  sidebar.classList.toggle('open', open);
  sidebarOverlay.classList.toggle('open', open);
  menuButton.setAttribute('aria-expanded', String(open));
}

menuButton.addEventListener('click', () => {
  setSidebar(!sidebar.classList.contains('open'));
});

sidebarOverlay.addEventListener('click', () => setSidebar(false));

document.querySelectorAll('.nav-item[data-section]').forEach((item) => {
  item.addEventListener('click', (event) => {
    const target = event.currentTarget;
    document.querySelectorAll('.nav-item').forEach((nav) => nav.classList.remove('active'));
    target.classList.add('active');
    if (window.innerWidth <= 760) setSidebar(false);
  });
});

searchInput.addEventListener('input', (event) => {
  const query = event.target.value.trim().toLowerCase();
  let visibleCount = 0;

  transactionRows.forEach((row) => {
    const matches = row.dataset.search.includes(query);
    row.classList.toggle('hidden-row', !matches);
    if (matches) visibleCount += 1;
  });

  const tableCard = document.querySelector('.table-card');
  tableCard.setAttribute('data-results', String(visibleCount));
});

document.addEventListener('keydown', (event) => {
  if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === 'k') {
    event.preventDefault();
    searchInput.focus();
  }
});
