// Инициализация всех тултипов на странице
document.addEventListener('DOMContentLoaded', function () {
    const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });
});

// Для роута скачивания документов
// Если искомых документов нет, возвращаем сообщение о необходимости сгенерировать их
document.getElementById('download-btn').addEventListener('click', async (e) => {
  e.preventDefault();                       // приказывает остаться на той же странице

  const btn = e.currentTarget;
  const errBox = document.getElementById('download-error');
  errBox.classList.add('d-none');

  btn.disabled = true;
  try {
    const resp = await fetch(btn.href, { credentials: 'same-origin' });

    if (!resp.ok) {
      // 404/403/500 — показываем detail из JSON
      let msg = `Ошибка ${resp.status}`;
      try {
        const data = await resp.json();
        if (data.detail) msg = data.detail;
      } catch {}
      errBox.textContent = msg;
      errBox.classList.remove('d-none');
      return;                               // ← остаёмся на странице
    }

    // Успех — превращаем ответ в файл и запускаем скачивание
    const blob = await resp.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;

    // имя файла из Content-Disposition
    const cd = resp.headers.get('Content-Disposition') || '';
    const m = cd.match(/filename\*=UTF-8''([^;]+)/)
           || cd.match(/filename="?([^";]+)"?/);
    a.download = m ? decodeURIComponent(m[1]) : 'documents.zip';

    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  } catch (err) {
    errBox.textContent = 'Ошибка сети: ' + err.message;
    errBox.classList.remove('d-none');
  } finally {
    btn.disabled = false;
  }
});

document.addEventListener('click', async function (e) {
  var btn = e.target.closest('[data-copy-btn]');
  if (!btn) return;

  var container = btn.closest('.copy-snippet');
  var codeEl = container.querySelector('.copy-snippet__text');
  var text = codeEl.textContent.trim();

  try {
    await navigator.clipboard.writeText(text);
    showCopied(btn);
  } catch (err) {
    // запасной вариант для старых браузеров / HTTP
    var ta = document.createElement('textarea');
    ta.value = text;
    ta.style.position = 'fixed';
    ta.style.opacity = '0';
    document.body.appendChild(ta);
    ta.select();
    var ok = false;
    try { ok = document.execCommand('copy'); } catch (_) {}
    document.body.removeChild(ta);
    if (ok) showCopied(btn);
    else alert('Не удалось скопировать. Выделите ссылку вручную.');
  }
});

function showCopied(btn) {
  var originalHTML = btn.innerHTML;
  btn.innerHTML = '<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 16 16" fill="currentColor"><path d="M13.854 3.646a.5.5 0 0 1 0 .708l-7 7a.5.5 0 0 1-.708 0l-3.5-3.5a.5.5 0 1 1 .708-.708L6.5 10.293l6.646-6.647a.5.5 0 0 1 .708 0z"/></svg>';
  btn.classList.add('is-copied');
  btn.title = 'Скопировано!';
  setTimeout(function () {
    btn.innerHTML = originalHTML;
    btn.classList.remove('is-copied');
    btn.title = 'Скопировать';
  }, 1500);
}
