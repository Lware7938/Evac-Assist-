# Demo Video Generator

A generic framework for recording automated demo videos of any web application using Playwright.

## Quick Start

```bash
cd demo-video-generator
npm install
npm run install-browsers

# Record a demo
npm run record -- configs/ecoguard-demo.yaml

# Record in headed mode (see the browser)
npm run record -- configs/ecoguard-demo.yaml --headed

# Run a specific flow only
npm run record -- configs/ecoguard-demo.yaml --flow "Homepage Tour"

# Generate a starter config template
node src/cli.js init
```

## How It Works

1. **Define a config** (YAML or JSON) describing your app and the user flows to demo
2. **Run the recorder** — Playwright scripts the browser interactions and captures video
3. **Get your video** — `.webm` files are saved to the `output/` directory

## Config Structure

```yaml
app:
  name: "My App"
  url: "https://myapp.com"

settings:
  viewport: { width: 1280, height: 720 }
  headless: true          # false to see the browser
  slowMo: 50              # slow down actions (ms)
  stepDelay: 1500         # pause between steps (ms)
  initialWait: 2000       # wait after page load (ms)
  outputDir: "./output"

flows:
  - name: "Main Demo"
    description: "Walk through core features"
    steps:
      - action: navigate
        url: "https://myapp.com/dashboard"
        overlay: "Welcome to the Dashboard"
      - action: click
        selector: "#my-button"
      - action: type
        selector: "#email"
        text: "user@example.com"
```

## Available Actions

| Action | Parameters | Description |
|--------|-----------|-------------|
| `navigate` | `url` | Go to a URL |
| `click` | `selector` | Click an element |
| `type` | `selector`, `text`, `typeDelay?` | Type text into an input |
| `hover` | `selector` | Hover over an element |
| `scroll` | `pixels` | Scroll the page (positive = down, negative = up) |
| `scroll-to` | `selector` | Scroll an element into view |
| `select` | `selector`, `value` | Select a dropdown option |
| `wait` | `duration` | Pause for N milliseconds |
| `wait-for` | `selector`, `timeout?` | Wait for an element to appear |
| `screenshot` | `filename`, `fullPage?` | Take a screenshot |
| `keyboard` | `key` | Press a keyboard key |
| `evaluate` | `script` | Run custom JavaScript on the page |

## Step Options

Every step supports these optional fields:

- `description` — Logged to console during recording
- `overlay` — Shows a text banner at the bottom of the page (great for narration)
- `wait` — Override the pause after this step (ms)

## CLI Commands

```bash
demo-video record <config>   # Record a demo from a config file
demo-video list [dir]        # List available configs in a directory
demo-video init              # Print a starter config template
```

## Examples

See the `configs/` directory for ready-to-use examples:

- `ecoguard-demo.yaml` — EcoGuard platform demo
- `evac-assist-demo.yaml` — Evac-Assist evacuation software demo

## Converting to MP4

The recorder outputs `.webm` files. To convert to `.mp4`:

```bash
ffmpeg -i output/ecoguard-demo.webm -c:v libx264 -crf 23 output/ecoguard-demo.mp4
```
