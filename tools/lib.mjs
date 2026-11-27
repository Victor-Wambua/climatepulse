import { chromium } from 'playwright';
export const exe='/Users/<you>/Library/Caches/ms-playwright/chromium-1243/chrome-mac-arm64/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing';
export const launch=()=>chromium.launch({executablePath:exe});
export const BASE='http://localhost:4380/';
