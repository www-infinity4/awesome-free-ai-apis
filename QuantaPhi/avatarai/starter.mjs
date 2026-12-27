import { mountAvatarAiCard } from '../avatar-ai-card.mjs';

const host = document.getElementById('avatar-starter');
if (host && !host.hasChildNodes()) {
  const card = mountAvatarAiCard(host);
  const link = document.querySelector('.guide-hero .hero-link');
  if (card && link) {
    link.href = '#avatar-starter';
    link.textContent = 'Choose a project ↓';
  }
}
