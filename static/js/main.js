/**
 * SocioSolve Main JavaScript Entry Point
 * Bundles GSAP, ScrollTrigger, and interactive UI behaviors
 */

import { gsap } from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";
import { initAnimations } from "./animations.js";

// Register ScrollTrigger plugin
gsap.registerPlugin(ScrollTrigger);

// Expose on window for debugging/inspection
window.gsap = gsap;
window.ScrollTrigger = ScrollTrigger;

// Initialize on DOM Ready
document.addEventListener("DOMContentLoaded", () => {
  // Mobile Navigation Drawer Toggle
  const mobileMenuBtn = document.getElementById("mobile-menu-btn");
  const mobileMenu = document.getElementById("mobile-menu");

  if (mobileMenuBtn && mobileMenu) {
    mobileMenuBtn.addEventListener("click", () => {
      mobileMenu.classList.toggle("hidden");
    });

    // Close menu when clicking any mobile link
    mobileMenu.querySelectorAll("a").forEach((link) => {
      link.addEventListener("click", () => {
        mobileMenu.classList.add("hidden");
      });
    });
  }

  // Initialize GSAP Animation Engine
  initAnimations(gsap, ScrollTrigger);

  // Interactive Category Tab Filtering on Homepage
  const categoryTabs = document.querySelectorAll(".category-tab-btn");
  const challengeCards = document.querySelectorAll(".challenge-card");
  const noChallengesNotice = document.getElementById("no-challenges-notice");

  if (categoryTabs.length > 0 && challengeCards.length > 0) {
    categoryTabs.forEach((tab) => {
      tab.addEventListener("click", () => {
        const selectedCategory = tab.getAttribute("data-category");

        // Update active button classes
        categoryTabs.forEach((t) => {
          t.classList.remove("bg-espresso", "text-ivory", "border-espresso", "active-tab");
          t.classList.add("bg-stone/20", "text-charcoal/80", "hover:bg-stone/50", "border-stone/50");
        });
        tab.classList.remove("bg-stone/20", "text-charcoal/80", "hover:bg-stone/50", "border-stone/50");
        tab.classList.add("bg-espresso", "text-ivory", "border-espresso", "active-tab");

        // Filter cards
        let visibleCount = 0;
        challengeCards.forEach((card) => {
          const cardCat = card.getAttribute("data-challenge-category");
          if (selectedCategory === "All Categories" || cardCat === selectedCategory) {
            card.style.display = "";
            card.style.opacity = "1";
            card.style.transform = "none";
            visibleCount++;
          } else {
            card.style.display = "none";
          }
        });

        // Toggle empty state notice
        if (noChallengesNotice) {
          if (visibleCount === 0) {
            noChallengesNotice.classList.remove("hidden");
          } else {
            noChallengesNotice.classList.add("hidden");
          }
        }

        // Refresh GSAP ScrollTrigger to prevent layout drift
        ScrollTrigger.refresh();
      });
    });
  }

  console.log("SocioSolve editorial platform initialized.");
});
