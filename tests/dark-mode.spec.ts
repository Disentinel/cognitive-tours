import { test, expect } from '@playwright/test';

// The app is light-only (app/globals.css): a browser in dark mode must
// still get dark text on a white page, not the Next.js starter's
// near-white text on the app's white panels. Read-only: creates nothing.

test.use({ colorScheme: 'dark' });

test('stays light in a dark-mode browser', async ({ page }) => {
  await page.addInitScript(() => {
    try {
      window.localStorage.setItem('cognitive-tours:start-here-seen', '1');
    } catch {}
  });
  await page.goto('/');
  const colours = await page.evaluate(() => {
    const s = getComputedStyle(document.body);
    return { color: s.color, background: s.backgroundColor, scheme: getComputedStyle(document.documentElement).colorScheme };
  });
  expect(colours.color).toBe('rgb(23, 23, 23)');
  expect(colours.background).toBe('rgb(255, 255, 255)');
  expect(colours.scheme).toBe('light');
});
