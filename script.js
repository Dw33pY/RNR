/* ==========================================================================
   RNR FORWARDING LTD — behaviour
   Everything here is progressive: with JS off, the pages still read and work.
   ========================================================================== */

/* ====== QUICK SETTINGS — edit these, don't touch below ====== */
const RNR = {
  headerSolidAfter: 40,      // px scrolled before the header turns solid
  revealThreshold: 0.15,     // how much of an element must show before it reveals
  mapDrawThreshold: 0.3,     // how much of the map must show before the route draws
  phone: '254722522707',     // WhatsApp number, international format, no plus
};
/* =========================================================== */

const prefersReduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

/* ---------------------------------------------------------- header state */
/* Transparent over the dark hero, solid paper once the page scrolls. */
(() => {
  const header = document.getElementById('header');
  if (!header) return;
  const sync = () => header.classList.toggle('is-solid', window.scrollY > RNR.headerSolidAfter);
  sync();
  window.addEventListener('scroll', sync, { passive: true });
})();

/* ------------------------------------------------------------ mobile nav */
/* Full-screen panel: locks the page behind it, restores focus on close. */
(() => {
  const toggle = document.getElementById('nav-toggle');
  const panel = document.getElementById('mobile-nav');
  if (!toggle || !panel) return;

  let lastFocus = null;

  const setOpen = (open) => {
    toggle.setAttribute('aria-expanded', String(open));
    toggle.setAttribute('aria-label', open ? 'Close menu' : 'Open menu');
    panel.classList.toggle('is-open', open);
    document.body.style.overflow = open ? 'hidden' : '';
    if (open) {
      lastFocus = document.activeElement;
      const first = panel.querySelector('a');
      if (first) setTimeout(() => first.focus(), 320);
    } else if (lastFocus) {
      lastFocus.focus();
    }
  };

  toggle.addEventListener('click', () => {
    setOpen(toggle.getAttribute('aria-expanded') !== 'true');
  });

  panel.querySelectorAll('a').forEach((a) => {
    a.addEventListener('click', () => setOpen(false));
  });

  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && toggle.getAttribute('aria-expanded') === 'true') setOpen(false);
  });

  // Keep the panel from getting stuck open when the layout grows
  window.matchMedia('(min-width: 48em)').addEventListener('change', (e) => {
    if (e.matches) setOpen(false);
  });
})();

/* --------------------------------------------------------- scroll reveals */
/* Elements with [data-reveal] fade up once, then stop being watched. */
(() => {
  const items = document.querySelectorAll('[data-reveal]');
  if (!items.length) return;

  // ?static renders every section revealed — used for screenshots and print
  if (location.search.includes('static')) {
    items.forEach((el) => el.classList.add('is-in'));
    return;
  }

  if (prefersReduced || !('IntersectionObserver' in window)) {
    items.forEach((el) => el.classList.add('is-in'));
    return;
  }

  const io = new IntersectionObserver((entries, obs) => {
    entries.forEach((entry) => {
      if (!entry.isIntersecting) return;
      entry.target.classList.add('is-in');
      obs.unobserve(entry.target);
    });
  }, { threshold: RNR.revealThreshold, rootMargin: '0px 0px -6% 0px' });

  items.forEach((el) => io.observe(el));
})();

/* --------------------------------------------------- corridor route draw */
/* Adds .is-in to the map plate so CSS can draw the route and fade the nodes. */
(() => {
  const plate = document.getElementById('corridor-plate');
  if (!plate) return;

  if (prefersReduced || !('IntersectionObserver' in window)) {
    plate.classList.add('is-in');
    return;
  }

  const io = new IntersectionObserver((entries, obs) => {
    entries.forEach((entry) => {
      if (!entry.isIntersecting) return;
      plate.classList.add('is-in');
      obs.disconnect();
    });
  }, { threshold: RNR.mapDrawThreshold });

  io.observe(plate);
})();

/* ------------------------------------------------- services sub-nav spy */
/* Highlights the sub-nav link for whichever service block is in the band. */
(() => {
  const links = [...document.querySelectorAll('.subnav a[href^="#"]')];
  if (!links.length || !('IntersectionObserver' in window)) return;

  const sections = links
    .map((a) => document.querySelector(a.getAttribute('href')))
    .filter(Boolean);

  const setCurrent = (id) => {
    links.forEach((a) => {
      if (a.getAttribute('href') === `#${id}`) a.setAttribute('aria-current', 'true');
      else a.removeAttribute('aria-current');
    });
  };

  const io = new IntersectionObserver((entries) => {
    entries.forEach((entry) => {
      if (entry.isIntersecting) setCurrent(entry.target.id);
    });
  }, { rootMargin: '-20% 0px -70% 0px' });

  sections.forEach((s) => io.observe(s));
})();

/* ------------------------------------------------------- enquiry → WhatsApp */
/* No backend: the form composes a WhatsApp message the visitor sends themselves.
   Swap this for a POST to your form endpoint when you have one. */
(() => {
  const form = document.getElementById('enquiry-form');
  if (!form) return;

  const status = document.getElementById('form-status');

  const say = (msg, isError = false) => {
    if (!status) return;
    status.textContent = msg;
    status.classList.toggle('is-error', isError);
  };

  form.addEventListener('submit', (e) => {
    e.preventDefault();

    // honeypot: a real person never fills this
    if (form.website.value.trim()) return;

    const name = form.name.value.trim();
    const service = form.service.value;
    const message = form.message.value.trim();

    if (!name || !message) {
      say('Please add your name and a line about the shipment.', true);
      const firstEmpty = !name ? form.name : form.message;
      firstEmpty.focus();
      return;
    }

    const lines = [
      `Hello RNR Forwarding, I'd like a quote.`,
      ``,
      `Name: ${name}`,
      form.company.value.trim() ? `Company: ${form.company.value.trim()}` : null,
      service ? `Service: ${service}` : null,
      form.reference.value.trim() ? `Reference: ${form.reference.value.trim()}` : null,
      ``,
      message,
    ].filter(Boolean);

    const url = `https://wa.me/${RNR.phone}?text=${encodeURIComponent(lines.join('\n'))}`;
    window.open(url, '_blank', 'noopener');
    say('Opening WhatsApp with your details filled in. Send the message and we’ll reply from the desk.');
  });
})();

/* -------------------------------------------------- tracking → WhatsApp */
/* Same no-backend pattern as the enquiry form: the message is composed
   here and sent by the visitor from their own WhatsApp. */
(() => {
  const form = document.getElementById('tracking-form');
  if (!form) return;

  const status = document.getElementById('tracking-status');

  const say = (msg, isError = false) => {
    if (!status) return;
    status.textContent = msg;
    status.classList.toggle('is-error', isError);
  };

  form.addEventListener('submit', (e) => {
    e.preventDefault();

    // honeypot: a real person never fills this
    if (form.website.value.trim()) return;

    const ref = form.ref.value.trim();
    const name = form.name.value.trim();
    const phone = form.phone.value.trim();
    const notes = form.notes.value.trim();

    if (!ref || !name) {
      say('Please add your name and the shipment reference.', true);
      (!ref ? form.ref : form.name).focus();
      return;
    }

    const lines = [
      `Hello RNR Forwarding, please send me a status update.`,
      ``,
      `Reference: ${ref}`,
      `Name: ${name}`,
      phone ? `Phone: ${phone}` : null,
      notes ? `Notes: ${notes}` : null,
    ];

    const url = `https://wa.me/${RNR.phone}?text=${encodeURIComponent(lines.filter((l) => l !== null).join('\n'))}`;
    window.open(url, '_blank', 'noopener');
    say('Opening WhatsApp with your reference filled in. Send the message and the desk will reply from there.');
  });
})();

/* ------------------------------------------------------------------ year */
(() => {
  const y = document.getElementById('year');
  if (y) y.textContent = new Date().getFullYear();
})();

/* ------------------------------------------------- 404 page: last path */
(() => {
  const slot = document.getElementById('missing-path');
  if (slot) slot.textContent = window.location.pathname;
})();
