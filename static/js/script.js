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

const getCookie = name => {
  const match = document.cookie.match(new RegExp(`(^| )${name}=([^;]+)`));
  return match ? decodeURIComponent(match[2]) : '';
};

document.querySelectorAll('.subscribe-form, .footer-subscribe-form').forEach(form => {
  form.addEventListener('submit', async event => {
    event.preventDefault();
    const status = form.querySelector('.subscribe-status, .footer-form-status');
    const emailInput = form.querySelector('input[type="email"]');
    const email = emailInput ? emailInput.value.trim() : '';
    if (!email) return;
    status.textContent = 'Subscribing...';
    try {
      const response = await fetch('/subscribe/', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': getCookie('csrftoken'),
        },
        body: JSON.stringify({ email }),
      });
      const data = await response.json();
      status.textContent = data.message || 'Subscribed!';
      if (response.ok && data.ok && emailInput) emailInput.value = '';
    } catch (_) {
      status.textContent = 'Could not subscribe right now. Please try again.';
    }
  });
});

document.querySelectorAll('.contact-form').forEach(form => {
  form.addEventListener('submit', event => {
    event.preventDefault();
    form.querySelector('.contact-form-status').textContent =
      'This demo contact form is not connected. Your message has not been sent or saved.';
  });
});

document.querySelectorAll('.auth-form').forEach(form => {
  const status = form.querySelector('.auth-form-status');
  const passwordFields = form.querySelectorAll('input[type="password"]');
  const [password, confirmation] = passwordFields;

  if (confirmation) {
    [password, confirmation].forEach(field => field.addEventListener('input', () => {
      confirmation.setCustomValidity('');
      status.textContent = '';
    }));
  }

  form.addEventListener('submit', event => {
    event.preventDefault();
    if (form.dataset.authMode === 'signup' && password.value !== confirmation.value) {
      confirmation.setCustomValidity('Passwords must match.');
      confirmation.reportValidity();
      status.textContent = 'Passwords do not match.';
      return;
    }

    status.textContent = form.dataset.authMode === 'signup'
      ? 'Demo only: account creation is not enabled yet.'
      : 'Demo only: sign-in is not enabled yet.';
  });
});

const propertyFilters = document.querySelectorAll('.property-filters [data-filter]');
const propertyGrid = document.querySelector('.property-grid');
if (propertyFilters.length && propertyGrid) {
  const propertyCards = [...propertyGrid.querySelectorAll('.home-card')];
  const propertySearch = document.querySelector('#property-search');
  const visibleCount = document.querySelector('[data-visible-count]');
  const rangeStart = document.querySelector('[data-range-start]');
  const rangeEnd = document.querySelector('[data-range-end]');
  const homeLabel = document.querySelector('[data-home-label]');
  const emptyMessage = document.querySelector('.properties-empty');
  const pagination = document.querySelector('.property-pagination');
  const pageNumbers = pagination ? document.querySelector('.property-page-numbers') : null;
  const previousPage = pagination ? document.querySelector('.property-page-prev') : null;
  const nextPage = pagination ? document.querySelector('.property-page-next') : null;
  const pageSize = 4;
  let currentPage = 1;
  const updateProperties = () => {
    const filter = document.querySelector('.property-filters .active').dataset.filter;
    const query = propertySearch ? propertySearch.value.trim().toLowerCase() : '';
    const filteredCards = propertyCards.filter(card => {
      const matchesFilter = filter === 'all' || card.dataset.category === filter;
      return matchesFilter && card.textContent.toLowerCase().includes(query);
    });
    const pageCount = Math.max(1, Math.ceil(filteredCards.length / pageSize));
    currentPage = Math.min(currentPage, pageCount);
    const firstItem = filteredCards.length ? (currentPage - 1) * pageSize : 0;
    const lastItem = Math.min(firstItem + pageSize, filteredCards.length);
    propertyCards.forEach(card => {
      const filteredIndex = filteredCards.indexOf(card);
      card.hidden = filteredIndex < firstItem || filteredIndex >= lastItem;
    });
    visibleCount.textContent = String(filteredCards.length);
    rangeStart.textContent = String(filteredCards.length ? firstItem + 1 : 0);
    rangeEnd.textContent = String(lastItem);
    homeLabel.textContent = filteredCards.length === 1 ? 'home' : 'homes';
    emptyMessage.hidden = filteredCards.length !== 0;
    if (pagination) pagination.hidden = pageCount <= 1;
    if (previousPage) previousPage.disabled = currentPage === 1;
    if (nextPage) nextPage.disabled = currentPage === pageCount;
    if (!pageNumbers) return;
    pageNumbers.replaceChildren();
    for (let pageNumber = 1; pageNumber <= pageCount; pageNumber += 1) {
      const button = document.createElement('button');
      button.type = 'button';
      button.textContent = String(pageNumber);
      button.setAttribute('aria-label', `Page ${pageNumber}`);
      if (pageNumber === currentPage) {
        button.classList.add('active');
        button.setAttribute('aria-current', 'page');
      }
      button.addEventListener('click', () => {
        currentPage = pageNumber;
        updateProperties();
      });
      pageNumbers.append(button);
    }
  };
  propertyFilters.forEach(button => {
    button.addEventListener('click', () => {
      currentPage = 1;
      propertyFilters.forEach(filter => {
        const selected = filter === button;
        filter.classList.toggle('active', selected);
        filter.setAttribute('aria-pressed', String(selected));
      });
      updateProperties();
    });
  });
  propertySearch && propertySearch.addEventListener('input', () => {
    currentPage = 1;
    updateProperties();
  });
  previousPage && previousPage.addEventListener('click', () => {
    currentPage -= 1;
    updateProperties();
  });
  nextPage && nextPage.addEventListener('click', () => {
    currentPage += 1;
    updateProperties();
  });
  updateProperties();

  const saveButtons = propertyGrid.querySelectorAll('.property-save');
  const savedCount = document.querySelector('[data-saved-count]');
  saveButtons.forEach(button => {
    button.addEventListener('click', () => {
      const saved = button.getAttribute('aria-pressed') !== 'true';
      const propertyName = button.closest('.home-card').querySelector('.home-details h3').textContent.trim();
      button.setAttribute('aria-pressed', String(saved));
      button.setAttribute('aria-label', `${saved ? 'Remove' : 'Save'} ${propertyName}${saved ? ' from saved homes' : ''}`);
      button.querySelector('use').setAttribute('href', `icons.svg#heart${saved ? '-filled' : ''}`);
      savedCount.textContent = String(propertyGrid.querySelectorAll('.property-save[aria-pressed="true"]').length);
    });
  });
}

const blogGrid = document.querySelector('.blog-grid');
const blogPagination = document.querySelector('.blog-pagination');
if (blogGrid && blogPagination) {
  const blogCards = [...blogGrid.querySelectorAll('.blog-card')];
  const blogPageNumbers = blogPagination.querySelector('.blog-page-numbers');
  const previousBlogPage = blogPagination.querySelector('.property-page-prev');
  const nextBlogPage = blogPagination.querySelector('.property-page-next');
  const blogPageStatus = document.querySelector('.blog-page-status');
  const pageSize = 12;
  let currentPage = 1;

  const updateBlogPage = () => {
    const pageCount = Math.max(1, Math.ceil(blogCards.length / pageSize));
    currentPage = Math.min(currentPage, pageCount);
    const firstItem = (currentPage - 1) * pageSize;
    const lastItem = Math.min(firstItem + pageSize, blogCards.length);
    blogCards.forEach((card, index) => {
      card.hidden = index < firstItem || index >= lastItem;
    });
    blogPagination.hidden = pageCount <= 1;
    previousBlogPage.disabled = currentPage === 1;
    nextBlogPage.disabled = currentPage === pageCount;
    blogPageStatus.textContent = blogCards.length
      ? `Showing stories ${firstItem + 1}–${lastItem} of ${blogCards.length}`
      : 'No stories available.';
    blogPageNumbers.replaceChildren();

    for (let pageNumber = 1; pageNumber <= pageCount; pageNumber += 1) {
      const button = document.createElement('button');
      button.type = 'button';
      button.textContent = String(pageNumber);
      button.setAttribute('aria-label', `Page ${pageNumber}`);
      if (pageNumber === currentPage) {
        button.setAttribute('aria-current', 'page');
      }
      button.addEventListener('click', () => {
        currentPage = pageNumber;
        updateBlogPage();
      });
      blogPageNumbers.append(button);
    }
  };

  previousBlogPage.addEventListener('click', () => {
    currentPage -= 1;
    updateBlogPage();
  });
  nextBlogPage.addEventListener('click', () => {
    currentPage += 1;
    updateBlogPage();
  });
  updateBlogPage();
}

const backToTop = document.createElement('button');
backToTop.className = 'back-to-top';
backToTop.type = 'button';
backToTop.setAttribute('aria-label', 'Back to top');
backToTop.setAttribute('aria-hidden', 'true');
backToTop.tabIndex = -1;
backToTop.innerHTML = `
  <span class="back-to-top-icon" aria-hidden="true">
    <svg viewBox="0 0 48 48" focusable="false">
      <circle class="back-to-top-track" cx="24" cy="24" r="20"></circle>
      <circle class="back-to-top-progress" cx="24" cy="24" r="20"></circle>
      <path d="M24 32V16m-7 7 7-7 7 7"></path>
    </svg>
  </span>
  <span class="back-to-top-label">Back to top</span>
`;
document.body.append(backToTop);
const backToTopProgress = backToTop.querySelector('.back-to-top-progress');

let scrollUpdatePending = false;
const updateBackToTop = () => {
  const scrollableDistance = document.documentElement.scrollHeight - window.innerHeight;
  const progress = scrollableDistance > 0 ? window.scrollY / scrollableDistance : 0;
  const boundedProgress = Math.min(progress, 1);
  backToTopProgress.setAttribute('stroke-dashoffset', String(125.7 * (1 - boundedProgress)));
  backToTop.classList.toggle('is-visible', window.scrollY > 420);
  backToTop.setAttribute('aria-hidden', String(window.scrollY <= 420));
  backToTop.tabIndex = window.scrollY > 420 ? 0 : -1;
  scrollUpdatePending = false;
};

window.addEventListener('scroll', () => {
  if (scrollUpdatePending) return;
  scrollUpdatePending = true;
  requestAnimationFrame(updateBackToTop);
}, { passive: true });
window.addEventListener('resize', updateBackToTop);
updateBackToTop();

backToTop.addEventListener('click', () => {
  backToTop.blur();
  if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
    window.scrollTo(0, 0);
  } else {
    window.scrollTo({ top: 0, behavior: 'smooth' });
  }
});
