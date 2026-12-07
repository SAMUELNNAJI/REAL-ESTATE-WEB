window.addEventListener('DOMContentLoaded', () => {
  requestAnimationFrame(() => document.body.classList.add('site-loaded'));
});

const menuButton = document.querySelector('.chat');
const hero = document.querySelector('.hero');
menuButton.addEventListener('click', () => {
  const isOpen = hero.classList.toggle('menu-open');
  menuButton.setAttribute('aria-expanded', String(isOpen));
});
document.querySelectorAll('.mobile-menu a').forEach(link => link.addEventListener('click', () => {
  hero.classList.remove('menu-open');
  menuButton.setAttribute('aria-expanded', 'false');
}));

const lifestyle = document.querySelector('.lifestyle');
if (lifestyle && 'IntersectionObserver' in window) {
  new IntersectionObserver(([entry], observer) => {
    if (!entry.isIntersecting) return;
    lifestyle.classList.add('in-view');
    observer.unobserve(lifestyle);
  }, { threshold: .18 }).observe(lifestyle);
} else if (lifestyle) {
  lifestyle.classList.add('in-view');
}

const categoryList = document.querySelector('.category-list');
const categoryButtons = document.querySelectorAll('.category-controls button');
if (categoryList && categoryButtons.length === 2) {
  const [previousCategory, nextCategory] = categoryButtons;
  const updateCategoryControls = () => {
    const maxScroll = categoryList.scrollWidth - categoryList.clientWidth;
    previousCategory.disabled = categoryList.scrollLeft <= 1;
    nextCategory.disabled = categoryList.scrollLeft >= maxScroll - 1;
  };
  const scrollCategories = direction => {
    const firstCategory = categoryList.querySelector('.property-category');
    if (!firstCategory) return;
    const gap = parseFloat(getComputedStyle(categoryList).gap) || 0;
    categoryList.scrollBy({ left: direction * (firstCategory.getBoundingClientRect().width + gap), behavior: 'auto' });
  };
  previousCategory.addEventListener('click', () => scrollCategories(-1));
  nextCategory.addEventListener('click', () => scrollCategories(1));
  categoryList.addEventListener('scroll', updateCategoryControls, { passive: true });
  window.addEventListener('resize', updateCategoryControls);
  updateCategoryControls();
}

const listingGrid = document.querySelector('.listing-grid');
if (listingGrid && 'IntersectionObserver' in window) {
  listingGrid.classList.add('reveal-pending');
  new IntersectionObserver(([entry], observer) => {
    if (!entry.isIntersecting) return;
    listingGrid.classList.add('in-view');
    observer.unobserve(listingGrid);
  }, { threshold: .12 }).observe(listingGrid);
} else if (listingGrid) {
  listingGrid.classList.add('in-view');
}

const destinationGrid = document.querySelector('.destination-grid');
if (destinationGrid && 'IntersectionObserver' in window) {
  destinationGrid.classList.add('reveal-pending');
  new IntersectionObserver(([entry], observer) => {
    if (!entry.isIntersecting) return;
    destinationGrid.classList.add('in-view');
    observer.unobserve(destinationGrid);
  }, { threshold: .12 }).observe(destinationGrid);
} else if (destinationGrid) {
  destinationGrid.classList.add('in-view');
}

document.querySelectorAll('.rent-buy button').forEach(button => {
  button.addEventListener('click', () => {
    document.querySelectorAll('.rent-buy button').forEach(item => item.classList.remove('selected'));
    button.classList.add('selected');
    document.querySelector('.search-form label:nth-child(3) select option').textContent = button.textContent === 'RENT' ? 'Any rent' : 'Any price';
  });
});

const searchButton = document.querySelector('.search');
if (searchButton) {
  searchButton.addEventListener('click', event => {
    event.preventDefault();
    event.currentTarget.animate([{transform:'scale(1)'},{transform:'scale(.86)'},{transform:'scale(1)'}],{duration:260});
  });
}

const testimonialSlides = [...document.querySelectorAll('.testimonial-slide')];
const testimonialCount = document.querySelector('.testimonial-count');
if (testimonialSlides.length && testimonialCount) {
  let activeTestimonial = 0;
  const showTestimonial = offset => {
    activeTestimonial = (activeTestimonial + offset + testimonialSlides.length) % testimonialSlides.length;
    testimonialSlides.forEach((slide, index) => {
      slide.hidden = index !== activeTestimonial;
    });
    const current = String(activeTestimonial + 1).padStart(2, '0');
    testimonialCount.textContent = `${current} / ${String(testimonialSlides.length).padStart(2, '0')}`;
    testimonialCount.setAttribute('aria-label', `Testimonial ${activeTestimonial + 1} of ${testimonialSlides.length}`);
  };
  document.querySelector('.testimonial-prev').addEventListener('click', () => showTestimonial(-1));
  document.querySelector('.testimonial-next').addEventListener('click', () => showTestimonial(1));
}

document.querySelectorAll('.tour-options').forEach(group => {
  group.addEventListener('click', event => {
    const option = event.target.closest('button:not(:disabled)');
    if (!option) return;
    group.querySelectorAll('button').forEach(button => {
      const selected = button === option;
      button.classList.toggle('picked', selected);
      if (!button.disabled) button.setAttribute('aria-pressed', String(selected));
    });
  });
});

document.querySelectorAll('.subscribe-form, .footer-subscribe-form').forEach(form => {
  form.addEventListener('submit', event => {
    event.preventDefault();
    form.querySelector('.subscribe-status, .footer-form-status').textContent =
      'Email sign-ups are not connected yet. Your email has not been saved.';
  });
});

document.querySelectorAll('.contact-form').forEach(form => {
  form.addEventListener('submit', event => {
    event.preventDefault();
    form.querySelector('.contact-form-status').textContent =
      'This demo contact form is not connected. Your message has not been sent or saved.';
  });
});
