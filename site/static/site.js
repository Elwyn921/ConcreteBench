// Copy buttons, and the title of a particle in the cut face. The pages work without this file.
for (const button of document.querySelectorAll('.copy')) {
  const label = button.textContent;
  button.addEventListener('click', async () => {
    await navigator.clipboard.writeText(button.dataset.copy);
    button.textContent = button.dataset.done;
    setTimeout(() => { button.textContent = label; }, 1600);
  });
}

const tip = document.createElement('div');
tip.className = 'tip';
tip.hidden = true;
document.body.append(tip);
for (const face of document.querySelectorAll('.face')) {
  face.addEventListener('pointermove', (event) => {
    const particle = event.target.closest('a[data-tip]');
    tip.hidden = !particle;
    if (!particle) return;
    const [title, detail] = particle.dataset.tip.split('|');
    const strong = document.createElement('b');
    strong.textContent = title;
    tip.replaceChildren(strong, detail);
    const x = Math.min(event.clientX + 14, window.innerWidth - tip.offsetWidth - 12);
    const below = event.clientY + 18;
    tip.style.left = `${Math.max(8, x)}px`;
    tip.style.top = `${below + tip.offsetHeight > window.innerHeight ? event.clientY - tip.offsetHeight - 12 : below}px`;
  });
  face.addEventListener('pointerleave', () => { tip.hidden = true; });
}
