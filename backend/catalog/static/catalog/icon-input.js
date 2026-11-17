document.addEventListener('DOMContentLoaded', () => {
  document.querySelectorAll('.category-icon-input').forEach((container) => {
    const input = container.querySelector('input');
    const button = container.querySelector('button');
    const preview = container.querySelector('.category-icon-preview');
    const image = preview.querySelector('img');
    const status = container.querySelector('.category-icon-status');
    const showPreview = (url) => {
      preview.hidden = !url;
      if (url) image.src = url;
      else image.removeAttribute('src');
    };
    showPreview(input.dataset.previewUrl);
    input.addEventListener('input', () => {
      showPreview('');
      status.textContent = '';
      delete status.dataset.error;
    });
    button.addEventListener('click', async () => {
      const name = input.value.trim();
      if (!name) {
        status.textContent = 'نام آیکون را وارد کنید؛ مانند spray-can.';
        status.dataset.error = '';
        input.focus();
        return;
      }
      button.disabled = true;
      status.textContent = 'در حال دریافت آیکون…';
      delete status.dataset.error;
      try {
        const response = await fetch(input.dataset.fetchUrl, {
          method: 'POST', credentials: 'same-origin',
          headers: { 'X-CSRFToken': document.querySelector('[name=csrfmiddlewaretoken]').value },
          body: new URLSearchParams({ name }),
        });
        if (response.redirected || !response.headers.get('content-type')?.includes('application/json')) {
          throw new Error('نشست مدیریت معتبر نیست؛ صفحه را دوباره باز کنید.');
        }
        const data = await response.json();
        if (!response.ok) throw new Error(data.error || 'دریافت آیکون ممکن نشد.');
        if (input.value.trim() !== name) return;
        input.value = data.name;
        showPreview(data.url);
        status.textContent = 'آیکون آماده است. برای ثبت انتخاب، دسته‌بندی را ذخیره کنید.';
      } catch (error) {
        if (input.value.trim() !== name) return;
        showPreview('');
        status.textContent = error.message || 'دریافت آیکون ممکن نشد؛ دوباره تلاش کنید.';
        status.dataset.error = '';
      } finally { button.disabled = false; }
    });
  });
});
