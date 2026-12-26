let lockCount = 0;
let previousOverflow = '';

export function lockPageScroll() {
  if (typeof document === 'undefined') return;
  if (lockCount === 0) {
    previousOverflow = document.documentElement.style.overflow;
    document.documentElement.style.overflow = 'hidden';
    document.documentElement.classList.add('dialog-open');
  }
  lockCount += 1;
}

export function unlockPageScroll() {
  if (typeof document === 'undefined') return;
  if (lockCount <= 0) return;
  lockCount -= 1;
  if (lockCount === 0) {
    document.documentElement.style.overflow = previousOverflow || '';
    document.documentElement.classList.remove('dialog-open');
  }
}
