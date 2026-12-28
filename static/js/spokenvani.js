document.addEventListener('DOMContentLoaded', () => {
  // Mobile nav drawer
  const menuToggle = document.getElementById('menuToggle');
  const navLinks = document.getElementById('navLinks');
  if (menuToggle && navLinks) {
    menuToggle.addEventListener('click', () => {
      const isOpen = navLinks.classList.toggle('open');
      menuToggle.setAttribute('aria-expanded', isOpen ? 'true' : 'false');
    });
  }

  // Courses mega menu
  const megaBtn = document.getElementById('coursesMenuBtn');
  const megaMenu = document.getElementById('coursesMegaMenu');
  if (megaBtn && megaMenu) {
    megaBtn.addEventListener('click', (e) => {
      e.stopPropagation();
      const open = megaMenu.classList.toggle('open');
      megaBtn.setAttribute('aria-expanded', open ? 'true' : 'false');
    });
    document.addEventListener('click', (e) => {
      if (!megaMenu.contains(e.target) && e.target !== megaBtn) {
        megaMenu.classList.remove('open');
        megaBtn.setAttribute('aria-expanded', 'false');
      }
    });
    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape') {
        megaMenu.classList.remove('open');
        megaBtn.setAttribute('aria-expanded', 'false');
      }
    });
  }

  // ERP mobile sidebar toggle
  const erpToggle = document.getElementById('erpMobileToggle');
  const erpSidebar = document.getElementById('erpSidebar');
  if (erpToggle && erpSidebar) {
    erpToggle.addEventListener('click', () => {
      erpSidebar.classList.toggle('open');
    });
  }

  // Auto-changing 4-Card Hero Carousel
  const heroCarousel = document.getElementById('heroCarousel');
  if (heroCarousel) {
    const slides = [...heroCarousel.querySelectorAll('.hero-slide')];
    const dots = [...heroCarousel.querySelectorAll('#heroDots button')];
    const cardTitle = document.getElementById('heroCardTitle');
    const cardStatus = document.getElementById('heroCardStatus');
    let current = 0;
    let timer = null;

    const showSlide = (idx) => {
      current = (idx + slides.length) % slides.length;
      slides.forEach((s, i) => s.classList.toggle('active', i === current));
      dots.forEach((d, i) => d.classList.toggle('active', i === current));
      if (cardTitle) cardTitle.textContent = slides[current].dataset.title || '';
      if (cardStatus) cardStatus.innerHTML = `<span class="dot"></span> ${slides[current].dataset.status || 'LIVE'}`;
    };

    const startCycle = () => {
      clearInterval(timer);
      timer = setInterval(() => showSlide(current + 1), 3200);
    };

    dots.forEach((d, i) => {
      d.addEventListener('click', () => {
        showSlide(i);
        startCycle();
      });
    });

    heroCarousel.addEventListener('mouseenter', () => clearInterval(timer));
    heroCarousel.addEventListener('mouseleave', startCycle);
    showSlide(0);
    startCycle();
  }

  // Voice Wave Demo Toggle
  const voiceToggleBtn = document.getElementById('voiceWaveToggle');
  const voiceBars = document.getElementById('heroVoiceBars');
  if (voiceToggleBtn && voiceBars) {
    voiceToggleBtn.addEventListener('click', () => {
      const playing = voiceBars.classList.toggle('playing');
      voiceToggleBtn.textContent = playing ? 'Pause wave' : 'Preview wave';
    });
  }

  // Interactive Course/Level Recommender
  const finderBtn = document.getElementById('finderRecommendBtn');
  const finderResult = document.getElementById('finderResult');
  if (finderBtn && finderResult) {
    finderBtn.addEventListener('click', () => {
      const goal = document.getElementById('finderGoal')?.value || 'spoken-english';
      const level = document.getElementById('finderLevel')?.value || 'beginner';
      const mode = document.getElementById('finderMode')?.value || 'Live Online';

      const map = {
        'spoken-english': { title: 'Spoken English Fluency', slug: 'spoken-english' },
        'business-communication': { title: 'Business Communication', slug: 'business-communication' },
        'interview-preparation': { title: 'Interview Preparation', slug: 'interview-preparation' },
        'ielts-pte': { title: 'IELTS / PTE Mastery', slug: 'ielts-pte' },
        'kids-english-fluency': { title: 'Kids English Fluency', slug: 'kids-english-fluency' },
      };
      const rec = map[goal] || map['spoken-english'];
      finderResult.innerHTML = `
        <div class="alert alert-success" style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:12px;">
          <div>
            <strong>Recommended Path: ${rec.title}</strong>
            <div style="font-size:13px;color:var(--muted);">Level: ${level} · Preferred mode: ${mode}</div>
          </div>
          <a href="/courses/${rec.slug}/" class="btn btn-primary btn-sm">View Syllabus →</a>
        </div>
      `;
    });
  }

  // Split-Screen Book Free Demo Modal
  const modalBackdrop = document.getElementById('demoModalBackdrop');
  const modalCloseBtn = document.getElementById('demoModalClose');
  const openModalTriggers = document.querySelectorAll('[data-open-demo-modal]');
  if (modalBackdrop && openModalTriggers.length) {
    const openModal = (e) => {
      e.preventDefault();
      modalBackdrop.classList.add('open');
      document.body.style.overflow = 'hidden';
      const firstInput = document.getElementById('mFullName');
      if (firstInput) setTimeout(() => firstInput.focus(), 50);
    };
    const closeModal = () => {
      modalBackdrop.classList.remove('open');
      document.body.style.overflow = '';
    };
    openModalTriggers.forEach((el) => el.addEventListener('click', openModal));
    if (modalCloseBtn) modalCloseBtn.addEventListener('click', closeModal);
    modalBackdrop.addEventListener('click', (e) => {
      if (e.target === modalBackdrop) closeModal();
    });
    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape' && modalBackdrop.classList.contains('open')) closeModal();
    });
  }

  // Shared AJAX inquiry form handler (supports homepage form + popup modal form)
  function wireInquiryForm(formId, statusId, submitLabel) {
    const form = document.getElementById(formId);
    if (!form) return;
    const statusBox = document.getElementById(statusId);
    const submitBtn = form.querySelector('button[type="submit"]');

    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      if (statusBox) statusBox.innerHTML = '';
      if (submitBtn) {
        submitBtn.disabled = true;
        submitBtn.textContent = 'Submitting...';
      }

      const fd = new FormData(form);
      const consentField = form.querySelector('input[name="consent"]');
      const payload = {
        name: fd.get('name'),
        phone: fd.get('phone'),
        whatsapp_number: fd.get('whatsapp_number') || '',
        email: fd.get('email') || '',
        city: fd.get('city') || '',
        course: fd.get('course') || '',
        preferred_mode: fd.get('preferred_mode') || 'online',
        preferred_time: fd.get('preferred_time') || '',
        branch: fd.get('branch') || '',
        goal_question: fd.get('goal_question') || '',
        consent: consentField ? fd.get('consent') === 'on' : true,
        source: fd.get('source') || 'website_demo_form',
        landing_page: window.location.pathname,
      };

      try {
        const csrfMatch = document.cookie.match(/csrftoken=([^;]+)/);
        const headers = { 'Content-Type': 'application/json' };
        if (csrfMatch) headers['X-CSRFToken'] = csrfMatch[1];

        const res = await fetch('/api/v1/public/inquiries/', {
          method: 'POST',
          headers,
          body: JSON.stringify(payload),
        });
        const data = await res.json();
        if (res.ok && data.ok) {
          if (statusBox) statusBox.innerHTML = `<div class="alert alert-success">${data.message}</div>`;
          form.reset();
        } else {
          const errText = data.errors ? Object.values(data.errors).join(' ') : 'Please check your details and try again.';
          if (statusBox) statusBox.innerHTML = `<div class="alert alert-error">${errText}</div>`;
        }
      } catch (err) {
        if (statusBox) statusBox.innerHTML = `<div class="alert alert-error">Network error. Please call us at +91 76809 27772.</div>`;
      } finally {
        if (submitBtn) {
          submitBtn.disabled = false;
          submitBtn.textContent = submitLabel;
        }
      }
    });
  }

  wireInquiryForm('demoLeadForm', 'demoFormStatus', 'Book Free Demo Session →');
  wireInquiryForm('modalDemoForm', 'modalDemoStatus', 'Book My Free Demo →');
});
