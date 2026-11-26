/**
 * SocioSolve GSAP Animation Engine
 * Editorial motion system respecting prefers-reduced-motion
 */

export function initAnimations(gsap, ScrollTrigger) {
  // Respect prefers-reduced-motion
  const prefersReducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (prefersReducedMotion) {
    document.querySelectorAll(".stat-counter").forEach((counter) => {
      counter.textContent = counter.getAttribute("data-target") || counter.textContent;
    });
    return;
  }

  // 1. Hero Entrance Timeline
  const heroTl = gsap.timeline({ defaults: { ease: "power3.out" } });

  // Navbar subtle entrance
  heroTl.from("#site-header", {
    y: -20,
    opacity: 0,
    duration: 0.8,
  });

  // Hero Headline Reveal
  const headline = document.querySelector("#hero-headline");
  if (headline) {
    heroTl.from(
      headline,
      {
        y: 35,
        opacity: 0,
        duration: 1.0,
      },
      "-=0.4"
    );
  }

  // Hero Supporting Text Reveal
  const subtext = document.querySelector("#hero-subtext");
  if (subtext) {
    heroTl.from(
      subtext,
      {
        y: 20,
        opacity: 0,
        duration: 0.8,
      },
      "-=0.6"
    );
  }

  // Hero CTA entrance
  const cta = document.querySelector("#hero-cta");
  if (cta) {
    heroTl.from(
      cta,
      {
        y: 15,
        opacity: 0,
        duration: 0.7,
      },
      "-=0.5"
    );
  }

  // Hero Image Clip-Path & Subtle Scale Entrance
  const heroImageWrap = document.querySelector("#hero-image-wrap");
  const heroImage = document.querySelector("#hero-image");
  if (heroImageWrap) {
    heroTl.fromTo(
      heroImageWrap,
      {
        clipPath: "polygon(0 0, 100% 0, 100% 0, 0 0)",
        opacity: 0.7,
      },
      {
        clipPath: "polygon(0 0, 100% 0, 100% 100%, 0 100%)",
        opacity: 1,
        duration: 1.2,
        ease: "power2.inOut",
      },
      "-=0.9"
    );
  }

  if (heroImage) {
    heroTl.from(
      heroImage,
      {
        scale: 1.12,
        duration: 1.6,
        ease: "power2.out",
      },
      "-=1.1"
    );
  }

  // 2. Section Heading Reveals with ScrollTrigger
  const sectionHeadings = document.querySelectorAll("section h2");
  sectionHeadings.forEach((heading) => {
    gsap.from(heading, {
      scrollTrigger: {
        trigger: heading,
        start: "top 88%",
        toggleActions: "play none none none",
      },
      y: 30,
      opacity: 0,
      duration: 0.8,
      ease: "power3.out",
    });
  });

  // 3. Challenge Cards Staggered Scroll Animation
  const challengeGrid = document.querySelector("#challenges-grid") || document.querySelector("#challenges .grid");
  const challengeCards = document.querySelectorAll(".challenge-card");
  if (challengeGrid && challengeCards.length > 0) {
    gsap.fromTo(
      challengeCards,
      { opacity: 0, y: 25 },
      {
        opacity: 1,
        y: 0,
        duration: 0.6,
        stagger: 0.08,
        ease: "power2.out",
        scrollTrigger: {
          trigger: "#challenges",
          start: "top 95%",
          toggleActions: "play none none none",
          onEnter: () => {
            challengeCards.forEach((c) => {
              c.style.opacity = "1";
              c.style.transform = "none";
            });
          },
        },
        onComplete: () => {
          challengeCards.forEach((c) => {
            c.style.opacity = "1";
            c.style.transform = "none";
          });
        },
      }
    );

    // Guaranteed visibility safety: ensure cards are visible if scroll trigger was bypassed
    setTimeout(() => {
      challengeCards.forEach((c) => {
        if (c.style.display !== "none") {
          c.style.opacity = "1";
          c.style.transform = "none";
        }
      });
    }, 350);
  }

  // 4. Stakeholder Tripartite Cards Reveal
  const stakeholderCards = document.querySelectorAll(".stakeholder-card");
  if (stakeholderCards.length > 0) {
    gsap.from(stakeholderCards, {
      scrollTrigger: {
        trigger: "#collaboration .grid",
        start: "top 82%",
        toggleActions: "play none none none",
      },
      y: 35,
      opacity: 0,
      duration: 0.85,
      stagger: 0.18,
      ease: "power3.out",
    });
  }

  // 5. Impact Metrics Counters
  const counters = document.querySelectorAll(".stat-counter");
  counters.forEach((counter) => {
    const targetVal = parseInt(counter.getAttribute("data-target"), 10) || 0;
    const counterObj = { current: 0 };

    gsap.to(counterObj, {
      current: targetVal,
      duration: 2.2,
      ease: "power2.out",
      scrollTrigger: {
        trigger: counter,
        start: "top 92%",
        toggleActions: "play none none none",
      },
      onUpdate: () => {
        counter.textContent = Math.floor(counterObj.current);
      },
    });
  });

  // 6. Header Scroll Background Transition
  const header = document.querySelector("#site-header");
  if (header) {
    ScrollTrigger.create({
      start: "top -50",
      end: 99999,
      toggleClass: {
        className: "shadow-sm",
        targets: header,
      },
    });
  }
}
