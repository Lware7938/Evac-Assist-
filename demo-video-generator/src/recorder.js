const { chromium } = require('playwright');
const path = require('path');
const fs = require('fs');

class DemoRecorder {
  constructor(config) {
    this.config = config;
    this.browser = null;
    this.context = null;
    this.page = null;
  }

  async start() {
    const { app, settings = {} } = this.config;
    const viewport = settings.viewport || { width: 1280, height: 720 };
    const outputDir = path.resolve(settings.outputDir || './output');

    if (!fs.existsSync(outputDir)) {
      fs.mkdirSync(outputDir, { recursive: true });
    }

    this.browser = await chromium.launch({
      headless: settings.headless !== false,
      slowMo: settings.slowMo || 50,
    });

    this.context = await this.browser.newContext({
      viewport,
      recordVideo: {
        dir: outputDir,
        size: viewport,
      },
    });

    this.page = await this.context.newPage();

    console.log(`Recording demo for: ${app.name}`);
    console.log(`Target URL: ${app.url}`);
    console.log(`Output: ${outputDir}`);

    await this.page.goto(app.url, { waitUntil: 'networkidle', timeout: 30000 });
    await this._pause(settings.initialWait || 2000);
  }

  async runSteps(steps) {
    for (let i = 0; i < steps.length; i++) {
      const step = steps[i];
      console.log(`  [${i + 1}/${steps.length}] ${step.description || step.action}`);

      if (step.overlay) {
        await this._showOverlay(step.overlay);
      }

      await this._executeAction(step);
      await this._pause(step.wait || this.config.settings?.stepDelay || 1500);
    }
  }

  async _executeAction(step) {
    switch (step.action) {
      case 'navigate':
        await this.page.goto(step.url, { waitUntil: 'networkidle', timeout: 30000 });
        break;

      case 'click':
        await this._scrollIntoView(step.selector);
        await this._highlightElement(step.selector);
        await this.page.click(step.selector, { timeout: 10000 });
        break;

      case 'type':
        await this._scrollIntoView(step.selector);
        await this._highlightElement(step.selector);
        await this.page.fill(step.selector, '');
        await this.page.type(step.selector, step.text, { delay: step.typeDelay || 80 });
        break;

      case 'hover':
        await this._scrollIntoView(step.selector);
        await this._highlightElement(step.selector);
        await this.page.hover(step.selector);
        break;

      case 'scroll':
        await this.page.evaluate((pixels) => window.scrollBy(0, pixels), step.pixels || 300);
        break;

      case 'scroll-to':
        await this._scrollIntoView(step.selector);
        break;

      case 'select':
        await this._scrollIntoView(step.selector);
        await this._highlightElement(step.selector);
        await this.page.selectOption(step.selector, step.value);
        break;

      case 'wait':
        await this._pause(step.duration || 2000);
        break;

      case 'wait-for':
        await this.page.waitForSelector(step.selector, { timeout: step.timeout || 10000 });
        break;

      case 'screenshot':
        const ssPath = path.resolve(this.config.settings?.outputDir || './output', step.filename || `step-screenshot.png`);
        await this.page.screenshot({ path: ssPath, fullPage: step.fullPage || false });
        break;

      case 'keyboard':
        await this.page.keyboard.press(step.key);
        break;

      case 'evaluate':
        await this.page.evaluate(step.script);
        break;

      default:
        console.warn(`  Unknown action: ${step.action}`);
    }
  }

  async _highlightElement(selector) {
    try {
      await this.page.evaluate((sel) => {
        const el = document.querySelector(sel);
        if (!el) return;
        const overlay = document.createElement('div');
        overlay.className = '__demo-highlight';
        const rect = el.getBoundingClientRect();
        Object.assign(overlay.style, {
          position: 'fixed',
          top: rect.top - 4 + 'px',
          left: rect.left - 4 + 'px',
          width: rect.width + 8 + 'px',
          height: rect.height + 8 + 'px',
          border: '3px solid #FF4444',
          borderRadius: '6px',
          boxShadow: '0 0 12px rgba(255,68,68,0.5)',
          zIndex: '99999',
          pointerEvents: 'none',
          transition: 'opacity 0.5s',
        });
        document.body.appendChild(overlay);
        setTimeout(() => {
          overlay.style.opacity = '0';
          setTimeout(() => overlay.remove(), 500);
        }, 1500);
      }, selector);
      await this._pause(300);
    } catch {
      // Element not found, skip highlight
    }
  }

  async _showOverlay(text) {
    await this.page.evaluate((label) => {
      const existing = document.querySelector('.__demo-overlay');
      if (existing) existing.remove();

      const overlay = document.createElement('div');
      overlay.className = '__demo-overlay';
      overlay.textContent = label;
      Object.assign(overlay.style, {
        position: 'fixed',
        bottom: '30px',
        left: '50%',
        transform: 'translateX(-50%)',
        background: 'rgba(0,0,0,0.85)',
        color: '#fff',
        padding: '14px 28px',
        borderRadius: '10px',
        fontSize: '18px',
        fontFamily: 'system-ui, sans-serif',
        fontWeight: '500',
        zIndex: '100000',
        boxShadow: '0 4px 20px rgba(0,0,0,0.4)',
        transition: 'opacity 0.5s',
      });
      document.body.appendChild(overlay);
      setTimeout(() => {
        overlay.style.opacity = '0';
        setTimeout(() => overlay.remove(), 500);
      }, 3500);
    }, text);
    await this._pause(500);
  }

  async _scrollIntoView(selector) {
    try {
      await this.page.evaluate((sel) => {
        const el = document.querySelector(sel);
        if (el) el.scrollIntoView({ behavior: 'smooth', block: 'center' });
      }, selector);
      await this._pause(500);
    } catch {
      // skip
    }
  }

  async _pause(ms) {
    return new Promise((resolve) => setTimeout(resolve, ms));
  }

  async stop() {
    if (this.page) await this.page.close();
    if (this.context) {
      const videoPath = await this.page?.video()?.path();
      await this.context.close();

      if (videoPath) {
        const finalName = `${this.config.app.name.replace(/\s+/g, '-').toLowerCase()}-demo.webm`;
        const finalPath = path.resolve(this.config.settings?.outputDir || './output', finalName);
        if (fs.existsSync(videoPath)) {
          fs.renameSync(videoPath, finalPath);
          console.log(`\nVideo saved: ${finalPath}`);
        }
      }
    }
    if (this.browser) await this.browser.close();
  }
}

module.exports = DemoRecorder;
