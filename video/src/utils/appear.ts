import {Easing, interpolate} from 'remotion';

export const ease = Easing.bezier(0.16, 1, 0.3, 1);

export const appear = (frame: number, start = 0, duration = 18) =>
  interpolate(frame, [start, start + duration], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: ease,
  });

export const drift = (frame: number, start = 0, amount = 30) =>
  interpolate(frame, [start, start + 20], [amount, 0], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: ease,
  });

export const fmt = (n: number | null | undefined, digits = 2) =>
  typeof n === 'number' && Number.isFinite(n) ? n.toFixed(digits) : '';

export const countUp = (frame: number, target: number, start = 0, duration = 24) => {
  const p = appear(frame, start, duration);
  return Math.round(target * p);
};
