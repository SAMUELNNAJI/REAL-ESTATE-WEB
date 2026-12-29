window.addEventListener('DOMContentLoaded', () => {
  requestAnimationFrame(() => document.body.classList.add('site-loaded'));
});

const heroBackgrounds = document.querySelectorAll('.hero-background');
const heroListings = [...document.querySelectorAll('[data-hero-listing]')];
if (heroBackgrounds.length === 2 && !window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
  const heroImages = [
    'https://images.unsplash.com/photo-1600585154340-be6161a56a0c?auto=format&fit=crop&w=2200&q=90',
    'https://images.unsplash.com/photo-1600210492486-724fe5c67fb0?auto=format&fit=crop&w=2200&q=90',
    'https://images.unsplash.com/photo-1600607687939-ce8a6c25118c?auto=format&fit=crop&w=2200&q=90',
    'https://images.unsplash.com/photo-1600566753190-17f0baa2a6c3?auto=format&fit=crop&w=2200&q=90',
  ];
  let activeLayer = 0;
  let activeImage = 0;
  let activeListingIndex = 0;

  window.setInterval(() => {
    if (document.hidden) return;
    const nextLayer = 1 - activeLayer;
    activeImage = (activeImage + 1) % heroImages.length;
    heroBackgrounds[nextLayer].style.backgroundImage = `url("${heroImages[activeImage]}")`;
    heroBackgrounds[nextLayer].classList.add('is-active');
    heroBackgrounds[activeLayer].classList.remove('is-active');
    activeLayer = nextLayer;

    if (heroListings.length > 1) {
      const activeListing = heroListings[activeListingIndex];
      if (!activeListing.matches(':hover, :focus-within')) {
        activeListing.classList.remove('is-active');
        activeListing.setAttribute('aria-hidden', 'true');
        activeListing.setAttribute('tabindex', '-1');
        activeListingIndex = (activeListingIndex + 1) % heroListings.length;
        const nextListing = heroListings[activeListingIndex];
        nextListing.classList.add('is-active');
        nextListing.removeAttribute('aria-hidden');
        nextListing.removeAttribute('tabindex');
      }
    }
  }, 7000);
}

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

const categoryPreviewSection = document.querySelector('.lifestyle');
if (
  categoryList &&
  categoryPreviewSection &&
  'IntersectionObserver' in window &&
  !window.matchMedia('(prefers-reduced-motion: reduce)').matches
) {
  const previews = [
    {
      category: categoryList.querySelector('.category-house .category-image'),
      source: 'https://cdn.coverr.co/videos/coverr-villa-with-a-swimming-pool-6618/720p.mp4',
      title: 'House',
    },
    {
      category: categoryList.querySelector('.category-apartment .category-image'),
      source: 'https://cdn.coverr.co/videos/coverr-colorful-apartment-block-3665/720p.mp4',
      title: 'Apartment',
    },
    {
      category: categoryList.querySelector('.category-land .category-image'),
      source: 'https://cdn.coverr.co/videos/coverr-premium-grass-dune-7865/720p.mp4',
      title: 'Land',
      scrollIntoView: true,
    },
    {
      category: categoryList.querySelector('.category-commercial .category-image'),
      source: 'https://cdn.coverr.co/videos/coverr-office-building-1731/720p.mp4',
      title: 'Commercial',
      scrollIntoView: true,
    },
  ].filter(preview => preview.category);

  if (previews.length) {
    const startDelay = 5000;
    const previewDuration = 10000;
    let sectionInView = false;
    let interrupted = false;
    let previewIndex = 0;
    let startTimer = null;
    let playbackTimer = null;
    let activeVideo = null;

    const clearPreview = () => {
      window.clearTimeout(startTimer);
      window.clearTimeout(playbackTimer);
      startTimer = null;
      playbackTimer = null;

      previews.forEach(({ category }) => {
        const video = category.querySelector('video');
        if (!video) return;
        video.pause();
        video.remove();
        category.classList.remove('is-playing');
      });
      activeVideo = null;
      previewIndex = 0;
    };

    const playNextPreview = () => {
      if (!sectionInView || interrupted || previewIndex >= previews.length) return;
      const preview = previews[previewIndex];
      const video = document.createElement('video');
      video.className = 'category-preview-video';
      video.src = preview.source;
      video.muted = true;
      video.defaultMuted = true;
      video.loop = true;
      video.playsInline = true;
      video.preload = 'auto';
      video.setAttribute('muted', '');
      video.setAttribute('playsinline', '');
      video.setAttribute('aria-hidden', 'true');
      video.tabIndex = -1;
      preview.category.append(video);
      activeVideo = { category: preview.category, video };

      if (preview.scrollIntoView) {
        const listRect = categoryList.getBoundingClientRect();
        const categoryRect = preview.category.closest('.property-category').getBoundingClientRect();
        if (categoryRect.left < listRect.left || categoryRect.right > listRect.right) {
          categoryList.scrollTo({
            left: categoryList.scrollLeft + categoryRect.left - listRect.left,
            behavior: 'smooth',
          });
        }
      }

      video.play().then(() => {
        if (!sectionInView || interrupted || activeVideo?.video !== video) {
          video.pause();
          return;
        }
        preview.category.classList.add('is-playing');
        playbackTimer = window.setTimeout(() => {
          preview.category.classList.remove('is-playing');
          video.pause();
          video.remove();
          activeVideo = null;
          playbackTimer = null;
          previewIndex += 1;
          playNextPreview();
        }, previewDuration);
      }).catch(error => {
        if (activeVideo?.video !== video) return;
        console.warn(`Could not play the ${preview.title} category preview.`, error);
        preview.category.classList.remove('is-playing');
        video.remove();
        activeVideo = null;
        previewIndex += 1;
        playNextPreview();
      });
    };

    const schedulePreview = () => {
      if (!sectionInView || interrupted || startTimer !== null || activeVideo) return;
      startTimer = window.setTimeout(() => {
        startTimer = null;
        playNextPreview();
      }, startDelay);
    };

    const stopForManualInteraction = () => {
      interrupted = true;
      clearPreview();
    };

    categoryButtons.forEach(button => button.addEventListener('click', stopForManualInteraction));
    categoryList.addEventListener('keydown', stopForManualInteraction);

    document.addEventListener('visibilitychange', () => {
      if (document.hidden) {
        sectionInView = false;
        clearPreview();
      } else {
        const sectionRect = categoryPreviewSection.getBoundingClientRect();
        if (sectionRect.bottom <= 0 || sectionRect.top >= window.innerHeight) return;
        sectionInView = true;
        schedulePreview();
      }
    });

    new IntersectionObserver(([entry]) => {
      sectionInView = entry.isIntersecting;
      if (sectionInView) {
        schedulePreview();
      } else {
        interrupted = false;
        clearPreview();
      }
    }, { threshold: .1 }).observe(categoryPreviewSection);
  }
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
    const form = button.closest('.search-form');
    form.querySelectorAll('.rent-buy button').forEach(item => {
      const selected = item === button;
      item.classList.toggle('selected', selected);
      item.setAttribute('aria-pressed', String(selected));
    });
    form.querySelector('[name="listing_type"]').value = button.dataset.listingType;
    const maxPriceSlider = form.querySelector('[data-price-slider="max"]');
    maxPriceSlider.value = maxPriceSlider.max;
    const minPriceInput = form.querySelector('[data-price-input="min"]');
    const maxPriceInput = form.querySelector('[data-price-input="max"]');
    minPriceInput.value = '';
    minPriceInput.setCustomValidity('');
    maxPriceInput.value = '';
    maxPriceInput.setCustomValidity('');
    form.querySelector('[data-price-slider="min"]').value = '0';
    form.querySelector('[data-price-summary]').textContent = 'Any price';
  });
});

const searchForm = document.querySelector('.search-form');
if (searchForm) {
  const priceInputs = {
    min: searchForm.querySelector('[data-price-input="min"]'),
    max: searchForm.querySelector('[data-price-input="max"]'),
  };
  const priceSliders = {
    min: searchForm.querySelector('[data-price-slider="min"]'),
    max: searchForm.querySelector('[data-price-slider="max"]'),
  };
  const priceSummary = searchForm.querySelector('[data-price-summary]');
  const priceDetails = searchForm.querySelector('.price-filter');
  const pricePopover = searchForm.querySelector('.price-popover');
  const formatPrice = amount => `₦${new Intl.NumberFormat('en-NG', { maximumFractionDigits: 0 }).format(amount)}`;
  const formatPriceInput = (input, digitsBeforeCursor = null) => {
    const rawValue = input.value.replace(/,/g, '');
    if (!/^\d*$/.test(rawValue)) return;
    input.value = rawValue ? new Intl.NumberFormat('en-NG', { maximumFractionDigits: 0 }).format(Number(rawValue)) : '';
    if (digitsBeforeCursor === null || document.activeElement !== input) return;
    let cursor = 0;
    let digitsSeen = 0;
    while (cursor < input.value.length && digitsSeen < digitsBeforeCursor) {
      if (/\d/.test(input.value[cursor])) digitsSeen += 1;
      cursor += 1;
    }
    input.setSelectionRange(cursor, cursor);
  };
  const positionPricePopover = () => {
    if (window.innerWidth <= 570) {
      pricePopover.style.left = '';
      pricePopover.style.top = '';
      return;
    }
    const container = priceDetails.getBoundingClientRect();
    const trigger = priceDetails.querySelector('summary').getBoundingClientRect();
    const popover = pricePopover.getBoundingClientRect();
    const left = Math.max(16, Math.min(trigger.left, window.innerWidth - popover.width - 16));
    let top = trigger.top - popover.height - 12;
    if (top < 16) top = trigger.bottom + 12;
    if (top + popover.height > window.innerHeight - 16) {
      top = Math.max(16, window.innerHeight - popover.height - 16);
    }
    pricePopover.style.left = `${left - container.left}px`;
    pricePopover.style.top = `${top - container.top}px`;
  };
  const updatePriceSummary = () => {
    const min = priceInputs.min.value.replace(/,/g, '');
    const max = priceInputs.max.value.replace(/,/g, '');
    priceSummary.textContent = min && max
      ? `${formatPrice(min)} – ${formatPrice(max)}`
      : min
        ? `${formatPrice(min)}+`
        : max
          ? `Up to ${formatPrice(max)}`
          : 'Any price';
  };
  const syncPriceBound = bound => {
    const otherBound = bound === 'min' ? 'max' : 'min';
    const slider = priceSliders[bound];
    const otherSlider = priceSliders[otherBound];
    const input = priceInputs[bound];
    const rawValue = input.value.replace(/,/g, '').trim();
    if (rawValue && (!/^\d+$/.test(rawValue) || rawValue.length > 13)) {
      input.setCustomValidity('Enter a whole price with no more than 13 digits.');
      return false;
    }
    input.setCustomValidity('');
    let maximum = Number(slider.max);
    if (rawValue && Number(rawValue) > maximum) {
      maximum = Math.ceil(Number(rawValue) / 1000000000) * 1000000000;
      priceSliders.min.max = String(maximum);
      priceSliders.max.max = String(maximum);
    }
    let value = rawValue === '' ? (bound === 'min' ? 0 : maximum) : Number(rawValue);
    value = Math.max(0, Math.min(value, maximum));

    if (bound === 'min' && value > Number(otherSlider.value)) {
      otherSlider.value = String(value);
      priceInputs.max.value = String(value);
    } else if (bound === 'max' && value < Number(otherSlider.value)) {
      otherSlider.value = String(value);
      priceInputs.min.value = String(value);
    }

    slider.value = String(value);
    input.value = rawValue === '' && (bound === 'min' ? value === 0 : value === maximum)
      ? ''
      : String(value);
    updatePriceSummary();
    return true;
  };
  Object.keys(priceInputs).forEach(bound => {
    const otherBound = bound === 'min' ? 'max' : 'min';
    priceInputs[bound].addEventListener('input', () => {
      const selectionStart = priceInputs[bound].selectionStart ?? priceInputs[bound].value.length;
      const digitsBeforeCursor = priceInputs[bound].value.slice(0, selectionStart).replace(/\D/g, '').length;
      if (!syncPriceBound(bound)) return;
      formatPriceInput(priceInputs[bound], digitsBeforeCursor);
      formatPriceInput(priceInputs[otherBound]);
    });
    priceInputs[bound].addEventListener('blur', () => {
      formatPriceInput(priceInputs[bound]);
      updatePriceSummary();
    });
    priceSliders[bound].addEventListener('input', () => {
      priceInputs[bound].value = priceSliders[bound].value;
      if (syncPriceBound(bound)) {
        formatPriceInput(priceInputs[bound]);
        formatPriceInput(priceInputs[otherBound]);
      }
    });
  });
  priceDetails.addEventListener('toggle', () => {
    searchForm.closest('.hero-stage').classList.toggle('price-filter-open', priceDetails.open);
    if (priceDetails.open) requestAnimationFrame(positionPricePopover);
  });
  window.addEventListener('resize', () => {
    if (priceDetails.open) positionPricePopover();
  });
  window.addEventListener('scroll', () => {
    if (priceDetails.open) positionPricePopover();
  }, { passive: true });
  document.addEventListener('click', event => {
    if (!priceDetails.contains(event.target)) {
      priceDetails.open = false;
    }
  });
}

const searchButton = document.querySelector('.search');
if (searchButton) {
  searchButton.addEventListener('click', event => {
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

const viewingVideo = document.querySelector('.viewing-video');
const viewingPlaybackButton = document.querySelector('.tour-playback button');
if (viewingVideo && viewingPlaybackButton) {
  const viewingMotionPreference = window.matchMedia('(prefers-reduced-motion: reduce)');
  const playbackIcon = viewingPlaybackButton.querySelector('use');
  let shouldPlayViewingVideo = !viewingMotionPreference.matches;

  const updatePlaybackButton = () => {
    const isPlaying = !viewingVideo.paused;
    viewingPlaybackButton.setAttribute('aria-label', `${isPlaying ? 'Pause' : 'Play'} property video`);
    viewingPlaybackButton.setAttribute('aria-pressed', String(isPlaying));
    playbackIcon.setAttribute('href', `icons.svg#${isPlaying ? 'pause' : 'play'}`);
  };
  const syncViewingVideo = () => {
    if (!shouldPlayViewingVideo || viewingMotionPreference.matches || document.hidden) {
      viewingVideo.pause();
      return;
    }
    viewingVideo.classList.remove('is-unavailable');
    viewingVideo.play().catch(() => viewingVideo.classList.add('is-unavailable'));
  };

  viewingVideo.addEventListener('play', updatePlaybackButton);
  viewingVideo.addEventListener('pause', updatePlaybackButton);
  viewingVideo.addEventListener('error', () => viewingVideo.classList.add('is-unavailable'));
  viewingPlaybackButton.addEventListener('click', () => {
    shouldPlayViewingVideo = viewingVideo.paused;
    syncViewingVideo();
  });
  document.addEventListener('visibilitychange', syncViewingVideo);
  viewingMotionPreference.addEventListener('change', syncViewingVideo);
  syncViewingVideo();
  updatePlaybackButton();
}

const videoCarousel = document.querySelector('[data-video-carousel]');
if (videoCarousel) {
  const track = videoCarousel.querySelector('[data-video-track]');
  const slides = Array.from(videoCarousel.querySelectorAll('[data-video-slide]'));
  const dots = Array.from(videoCarousel.querySelectorAll('[data-video-dot]'));
  const prevBtn = document.querySelector('.video-prev');
  const nextBtn = document.querySelector('.video-next');
  const currentEl = document.querySelector('[data-video-current]');
  const motionPref = window.matchMedia('(prefers-reduced-motion: reduce)');
  let activeIndex = 0;
  let autoplayTimer = null;
  let isSoundOn = false;

  const stopSlideVideo = slide => {
    const frame = slide.querySelector('.video-player-frame');
    const video = slide.querySelector('.showcase-video');
    if (frame) frame.classList.remove('is-playing');
    if (video) {
      video.pause();
      try {
        video.currentTime = 0;
      } catch (_err) {}
    }
  };

  const syncVolumeUI = () => {
    slides.forEach(slide => {
      const video = slide.querySelector('.showcase-video');
      const volBtn = slide.querySelector('[data-video-volume]');
      if (video) video.muted = !isSoundOn;
      if (volBtn) {
        volBtn.classList.toggle('is-unmuted', isSoundOn);
        volBtn.setAttribute('aria-pressed', String(isSoundOn));
        volBtn.setAttribute('aria-label', isSoundOn ? 'Mute video' : 'Unmute video');
      }
    });
  };

  const startSlideWithDelay = slide => {
    if (!slide) return;
    if (autoplayTimer) {
      clearTimeout(autoplayTimer);
      autoplayTimer = null;
    }
    const frame = slide.querySelector('.video-player-frame');
    const video = slide.querySelector('.showcase-video');
    if (!frame || !video) return;
    frame.classList.remove('is-playing');
    video.muted = !isSoundOn;
    if (motionPref.matches || document.hidden) return;
    autoplayTimer = setTimeout(() => {
      if (!slide.classList.contains('is-active') || document.hidden) return;
      video.play().then(() => {
        frame.classList.add('is-playing');
      }).catch(() => {
        video.muted = true;
        isSoundOn = false;
        syncVolumeUI();
        video.play().then(() => frame.classList.add('is-playing')).catch(() => {});
      });
    }, 1500);
  };

  const goToSlide = index => {
    if (!slides.length) return;
    activeIndex = (index + slides.length) % slides.length;
    slides.forEach((slide, idx) => {
      const isCurrent = idx === activeIndex;
      slide.classList.toggle('is-active', isCurrent);
      if (!isCurrent) stopSlideVideo(slide);
    });
    dots.forEach((dot, idx) => dot.classList.toggle('is-active', idx === activeIndex));
    if (currentEl) currentEl.textContent = String(activeIndex + 1);
    startSlideWithDelay(slides[activeIndex]);
  };

  slides.forEach(slide => {
    const frame = slide.querySelector('.video-player-frame');
    const video = slide.querySelector('.showcase-video');
    const playBtn = slide.querySelector('[data-video-play]');
    const volBtn = slide.querySelector('[data-video-volume]');

    const togglePlay = () => {
      if (!frame || !video) return;
      if (autoplayTimer) {
        clearTimeout(autoplayTimer);
        autoplayTimer = null;
      }
      if (video.paused) {
        video.muted = !isSoundOn;
        video.play().then(() => frame.classList.add('is-playing')).catch(() => {});
      } else {
        video.pause();
        frame.classList.remove('is-playing');
      }
    };

    if (playBtn) playBtn.addEventListener('click', togglePlay);
    if (video) video.addEventListener('click', togglePlay);
    if (volBtn) {
      volBtn.addEventListener('click', event => {
        event.stopPropagation();
        isSoundOn = !isSoundOn;
        syncVolumeUI();
      });
    }
    const shareBtn = slide.querySelector('[data-video-share]');
    if (shareBtn) {
      shareBtn.addEventListener('click', async event => {
        event.stopPropagation();
        const videoId = shareBtn.dataset.videoShare || '';
        const videoTitle = shareBtn.dataset.videoTitle || 'House Video Tour';
        const shareUrl = `${window.location.origin}/?video=${encodeURIComponent(videoId)}#video-showcase`;
        const label = shareBtn.querySelector('span');
        const showCopied = () => {
          shareBtn.classList.add('is-copied');
          if (label) label.textContent = 'Link Copied!';
          setTimeout(() => {
            shareBtn.classList.remove('is-copied');
            if (label) label.textContent = 'Share';
          }, 2200);
        };
        if (navigator.share) {
          try {
            await navigator.share({
              title: `${videoTitle} — Spers Properties`,
              text: `Watch this house walkthrough: ${videoTitle}`,
              url: shareUrl,
            });
            return;
          } catch (err) {
            if (err && err.name === 'AbortError') return;
          }
        }
        try {
          await navigator.clipboard.writeText(shareUrl);
          showCopied();
        } catch (_err) {
          window.prompt('Copy this video link to share:', shareUrl);
        }
      });
    }
  });

  if (prevBtn) prevBtn.addEventListener('click', () => goToSlide(activeIndex - 1));
  if (nextBtn) nextBtn.addEventListener('click', () => goToSlide(activeIndex + 1));
  dots.forEach(dot => {
    dot.addEventListener('click', () => {
      const target = Number(dot.dataset.videoDot || 0);
      goToSlide(target);
    });
  });

  const sharedVideoId = new URLSearchParams(window.location.search).get('video');
  if (sharedVideoId) {
    const sharedIdx = slides.findIndex(slide => slide.dataset.videoId === sharedVideoId);
    if (sharedIdx >= 0) {
      goToSlide(sharedIdx);
      const section = document.getElementById('video-showcase');
      if (section) {
        setTimeout(() => section.scrollIntoView({ behavior: 'smooth', block: 'center' }), 120);
      }
    }
  }

  if ('IntersectionObserver' in window) {
    let hasPlayedOnView = false;
    const observer = new IntersectionObserver(entries => {
      entries.forEach(entry => {
        if (entry.isIntersecting && !hasPlayedOnView) {
          hasPlayedOnView = true;
          startSlideWithDelay(slides[activeIndex]);
        } else if (!entry.isIntersecting) {
          if (autoplayTimer) {
            clearTimeout(autoplayTimer);
            autoplayTimer = null;
          }
          stopSlideVideo(slides[activeIndex]);
          hasPlayedOnView = false;
        }
      });
    }, { threshold: 0.35 });
    observer.observe(videoCarousel);
  } else {
    startSlideWithDelay(slides[activeIndex]);
  }
  syncVolumeUI();
}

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
  form.addEventListener('submit', async event => {
    event.preventDefault();
    const status = form.querySelector('.contact-form-status');
    const nameInput = form.querySelector('input[name="name"]') || form.querySelector('input[type="text"]');
    const emailInput = form.querySelector('input[name="email"]') || form.querySelector('input[type="email"]');
    const topicSelect = form.querySelector('select[name="topic"]') || form.querySelector('select');
    const messageInput = form.querySelector('textarea[name="message"]') || form.querySelector('textarea');
    const csrfInput = form.querySelector('input[name="csrfmiddlewaretoken"]');

    status.textContent = 'Sending message...';
    try {
      const response = await fetch('/contact/', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': csrfInput ? csrfInput.value : getCookie('csrftoken'),
        },
        body: JSON.stringify({
          name: nameInput ? nameInput.value.trim() : '',
          email: emailInput ? emailInput.value.trim() : '',
          topic: topicSelect ? topicSelect.value : '',
          message: messageInput ? messageInput.value.trim() : '',
        }),
      });
      const data = await response.json();
      status.textContent = data.message || 'Message sent!';
      if (response.ok && data.ok) form.reset();
    } catch (_) {
      status.textContent = 'Could not send your message right now. Please try again.';
    }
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
      const categories = (card.dataset.category || '').split(/\s+/);
      const matchesFilter = filter === 'all' || categories.includes(filter);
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
    if (visibleCount) visibleCount.textContent = String(filteredCards.length);
    if (rangeStart) rangeStart.textContent = String(filteredCards.length ? firstItem + 1 : 0);
    if (rangeEnd) rangeEnd.textContent = String(lastItem);
    if (homeLabel) homeLabel.textContent = filteredCards.length === 1 ? 'home' : 'homes';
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

}

const propertySaveForms = document.querySelectorAll('.property-save-form');
const savedCount = document.querySelector('[data-saved-count]');
const authModal = document.querySelector('[data-auth-modal]');
let authModalReturnFocus = null;
const closeAuthModal = () => {
  if (!authModal || authModal.hidden) return;
  authModal.hidden = true;
  authModal.setAttribute('aria-hidden', 'true');
  document.body.classList.remove('auth-prompt-open');
  authModalReturnFocus && authModalReturnFocus.focus();
};
const openAuthModal = (action, targetUrl, propertyId = '') => {
  if (!authModal) return false;
  const nextUrl = new URL(targetUrl || window.location.href, window.location.href);
  if (nextUrl.origin !== window.location.origin) {
    nextUrl.href = window.location.href;
  }
  if (action === 'save' && propertyId) {
    nextUrl.searchParams.set('resume_save', propertyId);
  }
  const next = `${nextUrl.pathname}${nextUrl.search}${nextUrl.hash}`;
  [authModal.querySelector('[data-auth-signin]'), authModal.querySelector('[data-auth-signup]')].forEach(link => {
    const destination = new URL(
      link.hasAttribute('data-auth-signin') ? authModal.dataset.signinUrl : authModal.dataset.signupUrl,
      window.location.origin,
    );
    destination.searchParams.set('next', next);
    link.href = destination.toString();
  });

  const isTour = action === 'tour';
  authModal.querySelector('[data-auth-modal-title]').textContent = isTour
    ? 'Your private viewing starts here.'
    : 'Keep your favourite homes close.';
  authModal.querySelector('[data-auth-modal-description]').textContent = isTour
    ? 'Sign in or create a free account to chat with our team and arrange a private viewing.'
    : 'Sign in or create a free account to save properties, plan viewings and pick up right where you left off.';
  authModalReturnFocus = document.activeElement;
  authModal.hidden = false;
  authModal.setAttribute('aria-hidden', 'false');
  document.body.classList.add('auth-prompt-open');
  authModal.querySelector('[data-auth-close]').focus();
  return true;
};
if (authModal) {
  authModal.addEventListener('click', event => {
    if (event.target === authModal || event.target.closest('[data-auth-dismiss]')) {
      closeAuthModal();
    }
  });
  authModal.addEventListener('keydown', event => {
    if (event.key === 'Escape') {
      event.preventDefault();
      closeAuthModal();
      return;
    }
    if (event.key !== 'Tab') return;
    const focusable = [...authModal.querySelectorAll('a[href], button:not(:disabled):not([tabindex="-1"])')];
    const first = focusable[0];
    const last = focusable[focusable.length - 1];
    if (event.shiftKey && document.activeElement === first) {
      event.preventDefault();
      last.focus();
    } else if (!event.shiftKey && document.activeElement === last) {
      event.preventDefault();
      first.focus();
    }
  });
  authModal.querySelectorAll('[data-auth-dismiss]').forEach(button => {
    button.addEventListener('click', closeAuthModal);
  });
}
const isGuest = authModal && authModal.dataset.authenticated !== 'true';
const updateSavedCount = () => {
  if (savedCount) {
    savedCount.textContent = String(document.querySelectorAll('.property-save[aria-pressed="true"]').length);
  }
};
updateSavedCount();
propertySaveForms.forEach(form => {
  form.addEventListener('submit', async event => {
    event.preventDefault();
    const button = form.querySelector('.property-save');
    if (isGuest && openAuthModal('save', window.location.href, form.dataset.propertyId)) return;
    const saved = button.getAttribute('aria-pressed') !== 'true';
    const savedInput = form.querySelector('[name="saved"]');
    const propertyName = button.closest('.home-card').querySelector('.home-details h3').textContent.trim();
    savedInput.value = String(saved);
    button.disabled = true;

    try {
      const response = await fetch(form.action, {
        method: 'POST',
        headers: { 'X-Requested-With': 'XMLHttpRequest' },
        body: new FormData(form),
        credentials: 'same-origin',
      });
      const result = await response.json();
      if (response.status === 401 && result.login_url) {
        if (!openAuthModal('save', window.location.href, form.dataset.propertyId)) {
          window.location.assign(result.login_url);
        }
        return;
      }
      if (!response.ok || !result.ok) {
        throw new Error(result.error || 'Unable to update saved homes. Please try again.');
      }

      button.setAttribute('aria-pressed', String(result.saved));
      button.setAttribute(
        'aria-label',
        `${result.saved ? 'Remove' : 'Save'} ${propertyName}${result.saved ? ' from saved homes' : ''}`,
      );
      button.querySelector('use').setAttribute('href', `icons.svg#heart${result.saved ? '-filled' : ''}`);
      savedInput.value = String(!result.saved);
      updateSavedCount();

      const savedGrid = form.closest('.saved-homes-grid');
      if (savedGrid && !result.saved) {
        form.closest('.home-card').remove();
        if (!savedGrid.querySelector('.home-card')) {
          savedGrid.hidden = true;
          document.querySelector('.saved-homes-empty').hidden = false;
        }
      }
    } catch (error) {
      window.alert(error.message || 'Unable to update saved homes. Please try again.');
    } finally {
      button.disabled = false;
    }
  });
});
document.querySelectorAll('.book-tour-link').forEach(link => {
  link.addEventListener('click', event => {
    if (isGuest && openAuthModal('tour', link.href)) event.preventDefault();
  });
});
document.querySelectorAll('[data-book-tour]').forEach(button => {
  button.addEventListener('click', () => {
    if (isGuest && openAuthModal('tour', button.dataset.tourUrl)) return;
    window.location.assign(button.dataset.tourUrl);
  });
});
const resumeSaveId = new URLSearchParams(window.location.search).get('resume_save');
if (resumeSaveId && authModal?.dataset.authenticated === 'true') {
  const resumeSaveForm = [...propertySaveForms].find(form => form.dataset.propertyId === resumeSaveId);
  if (resumeSaveForm) {
    const pageUrl = new URL(window.location.href);
    pageUrl.searchParams.delete('resume_save');
    window.history.replaceState(window.history.state, '', pageUrl);
    if (resumeSaveForm.querySelector('[name="saved"]').value !== 'true') {
      resumeSaveForm.requestSubmit();
    }
  }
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
