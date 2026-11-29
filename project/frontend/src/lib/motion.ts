import type { Transition, Variants } from "framer-motion";

/** Single easing curve for every entrance — matches --ease-out-expo. */
export const EASE = [0.16, 1, 0.3, 1] as [number, number, number, number];

export const dur = {
  fast: 0.16,
  base: 0.24,
  slow: 0.38,
  slower: 0.6,
} as const;

export const spring: Transition = {
  type: "spring",
  stiffness: 420,
  damping: 34,
  mass: 0.7,
};

export const fadeIn: Variants = {
  hidden: { opacity: 0 },
  show: { opacity: 1, transition: { duration: dur.base, ease: EASE } },
};

export const fadeUp: Variants = {
  hidden: { opacity: 0, y: 10 },
  show: { opacity: 1, y: 0, transition: { duration: dur.slow, ease: EASE } },
};

export const fadeUpSm: Variants = {
  hidden: { opacity: 0, y: 6 },
  show: { opacity: 1, y: 0, transition: { duration: dur.base, ease: EASE } },
};

export const scaleIn: Variants = {
  hidden: { opacity: 0, scale: 0.97 },
  show: {
    opacity: 1,
    scale: 1,
    transition: { duration: dur.base, ease: EASE },
  },
};

/** Parent that staggers its children. Pair with fadeUp / fillWidth. */
export function stagger(staggerChildren = 0.05, delayChildren = 0): Variants {
  return {
    hidden: {},
    show: { transition: { staggerChildren, delayChildren } },
  };
}

export const fillWidth: Variants = {
  hidden: { scaleX: 0 },
  show: {
    scaleX: 1,
    transition: { duration: dur.slower, ease: EASE },
  },
};

/** Overlay surfaces (modal / drawer / dropdown). */
export const overlayMotion: Variants = {
  hidden: { opacity: 0 },
  show: { opacity: 1, transition: { duration: dur.fast } },
  exit: { opacity: 0, transition: { duration: dur.fast } },
};

export const panelMotion: Variants = {
  hidden: { opacity: 0, scale: 0.96, y: 8 },
  show: { opacity: 1, scale: 1, y: 0, transition: spring },
  exit: {
    opacity: 0,
    scale: 0.97,
    y: 4,
    transition: { duration: dur.fast },
  },
};

export const drawerMotion: Variants = {
  hidden: { x: "-100%" },
  show: { x: 0, transition: spring },
  exit: { x: "-100%", transition: { duration: dur.base, ease: EASE } },
};
