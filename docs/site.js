// The comparison and the copy buttons. The pages still make sense without either.

document.documentElement.classList.add('js');

for (const frames of document.querySelectorAll('.frames')) {
  const range = frames.querySelector('input');
  let start, dragging;

  // Put the line at `percent` of the width. The range input follows, so arrow keys and screen readers work too.
  const show = percent => {
    range.value = percent;
    range.setAttribute('aria-valuetext', `${range.value}% camera`);
    frames.style.setProperty('--at', `${Math.min(100, Math.max(0, percent))}%`);
  };
  const follow = event => {
    const box = frames.getBoundingClientRect();
    show(100 * (event.clientX - box.left) / box.width);
  };

  range.addEventListener('input', () => show(range.value));

  // Drag anywhere on the photo, or tap it. A finger that scrolls past must not move the line.
  frames.addEventListener('pointerdown', event => {
    if (event.button) return;
    start = event;
    dragging = event.pointerType === 'mouse';
    frames.setPointerCapture(event.pointerId);
    if (dragging) follow(event);
  });
  frames.addEventListener('pointermove', event => {
    if (!frames.hasPointerCapture(event.pointerId)) return;
    dragging ||= Math.abs(event.clientX - start.clientX) > Math.abs(event.clientY - start.clientY);
    if (dragging) follow(event);
  });
  frames.addEventListener('click', follow);
  frames.addEventListener('dragstart', event => event.preventDefault());

  show(range.value);
}

for (const button of document.querySelectorAll('.copy')) {
  button.addEventListener('click', async () => {
    const command = button.previousElementSibling;
    try {
      await navigator.clipboard.writeText(command.textContent);
      button.textContent = 'Copied';
      setTimeout(() => { button.textContent = 'Copy'; }, 2000);
    } catch {
      getSelection().selectAllChildren(command);
    }
  });
}
