# Viyoo

**Viyoo** (view + yoo) extracts text, Markdown and structured tables from HTML.
It keeps the connection between a value and its source cell, and reports
where hidden or filtered content may have left out context.

Viyoo is an independently maintained fork of [Blood Browser](https://github.com/context-dot-dev/blood-browser)
by Context.dev and its contributors. The executable is still named `blood-browser`
so existing scripts can use it.

[How to scrape with Viyoo](docs/SCRAPING.md) covers public page access, static extraction, isolated JavaScript recovery and evidence checks.

[Viyoo v1.0.0 release notes](docs/VIYOO-V1.md) · [Compatibility policy](docs/COMPATIBILITY.md)

## Try Viyoo

Build from source on Linux or macOS. Run `doctor` first to check dependencies.
Allow about 20 GB of combined RAM and swap for compilation.

```sh
git clone https://github.com/rocktrees/viyoo.git
cd viyoo
./install.sh doctor
./install.sh build --prefix "$PWD/out"
out/bin/blood-browser render --no-js --clean-document --outputs markdown,text,grids \
  --html '<h2>Schedule</h2><table><tr><th>Mon<th>Tue<tr><td>03<td>03</table>'
```

Both `03` values keep their leading zero. In the JSON response, look at
`grids[0].cells`: each value has its own node and column. The column headers
tell you which one belongs to Monday.

| Task | Guide |
| --- | --- |
| Select one article or keep a whole page | [Article selection](docs/ARTICLE-ONLY.md) · [Clean documents](docs/CLEAN-DOCUMENT.md) |
| Get two views of the same snapshot | [Paired text and Markdown](docs/PAIRED-RENDER.md) |
| Inspect cells, row spans and headers | [Grids](docs/GRIDS.md) · [Section records](docs/SECTION-RECORDS.md) |
| Find skipped content without revealing its text | [Omission locations](docs/OMISSIONS.md) |
| Trace headings, scopes, gaps and table references | [Context index](docs/CONTEXT.md) |
| Inspect static article text inside a form | [Form prose](docs/FORM-PROSE.md) |
| Keep visible passages separate across gaps and articles | [Passage offsets and filter causes](docs/PASSAGES.md) |

When `fallback` is true, keep using your existing extractor. A warning's
location alone cannot tell you whether another section is complete.

[V1 scope and tests](docs/EXTRACTION-ROADMAP.md) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [MIT license](LICENSE)

**V2 in development:** [PDF contract and validation plan](docs/DOCUMENTS-V2.md)
· [Milestone](https://github.com/rocktrees/viyoo/milestone/1)

<details>
<summary>Original Blood Browser project and upstream installation options</summary>

The downloads, npm package and container images maintained by Context.dev
provide upstream Blood Browser. Use the source build above for Viyoo's
extraction options.

[![Blood Browser by Context.dev](docs/assets/banner.png)](https://link.context.dev/blood)

<p align="center">
  <b>A whole browser in one 26 MB file.</b><br>
  Built for scraping and automation. Written from scratch in <a href="https://blood-lang.org">Blood</a>. No Chromium inside.
</p>

<p align="center">
  <a href="LICENSE"><img alt="MIT License" src="https://shieldcn.dev/badge/license-MIT.svg?size=xs&amp;variant=secondary"></a>
  <a href="#quickstart"><img alt="Linux and macOS" src="https://shieldcn.dev/badge/platform-Linux_%26_macOS.svg?size=xs&amp;variant=secondary"></a>
  <a href="https://blood-lang.org"><img alt="Written in Blood" src="https://shieldcn.dev/badge/written_in-Blood.svg?size=xs&amp;variant=secondary"></a>
</p>

<p align="center">
  <a href="https://link.context.dev/linkedingh"><picture><source media="(max-width: 500px)" srcset="https://shieldcn.dev/badge/Follow_us_on_LinkedIn-0A66C2.svg?size=xs&amp;fontSize=9.25&amp;font=roboto&amp;padX=3&amp;iconSize=9&amp;gap=2&amp;logoColor=fff&amp;logo=ri:FaLinkedin"><img alt="Follow us on LinkedIn" src="https://shieldcn.dev/badge/Follow_us_on_LinkedIn-0A66C2.svg?size=xs&amp;logoColor=fff&amp;logo=ri:FaLinkedin"></picture></a>
  <a href="https://link.context.dev/xgh"><picture><source media="(max-width: 500px)" srcset="https://shieldcn.dev/badge/Follow_us_on_X-000000.svg?size=xs&amp;fontSize=9.25&amp;font=roboto&amp;padX=3&amp;iconSize=9&amp;gap=2&amp;logoColor=fff&amp;logo=x"><img alt="Follow us on X" src="https://shieldcn.dev/badge/Follow_us_on_X-000000.svg?size=xs&amp;logoColor=fff&amp;logo=x"></picture></a>
  <a href="https://link.context.dev/contextgh"><picture><source media="(max-width: 500px)" srcset="https://shieldcn.dev/badge/Visit_Context.dev-2563EB.svg?size=xs&amp;fontSize=9.25&amp;font=roboto&amp;padX=3&amp;iconSize=9&amp;gap=2&amp;logoColor=fff&amp;logo=data:image/svg%2Bxml;base64%2CPHN2ZyB2aWV3Qm94PSIwIDAgNzcyLjMyIDUzMS4yIj48cGF0aCBmaWxsLXJ1bGU9ImV2ZW5vZGQiIGQ9Ik0yODcuNTYsMEg3NDUuMjZBMjcuMDYsMjcuMDYsMCwwLDEsNzcyLjMyLDI3LjA2VjQ4NC43N0EyNy4wNiwyNy4wNiwwLDAsMSw3NDUuMjYsNTExLjgzSDI4NC41MUEyNC4wMSwyNC4wMSwwLDAsMSwyNjAuNSw0ODcuODJWMjcuMDZBMjcuMDYsMjcuMDYsMCwwLDEsMjg3LjU2LDBaTTI2MC41LDM1OC4yOGExNTMuNTUsMTUzLjU1LDAsMSwwLDMwNy4xLDBhMTUzLjU1LDE1My41NSwwLDEsMCwtMzA3LjEsMFoiLz48Y2lyY2xlIGN4PSIxNTMuNTUiIGN5PSIzNzcuNjQiIHI9IjE1My41NSIvPjwvc3ZnPg%3D%3D"><img alt="Visit Context.dev" src="https://shieldcn.dev/badge/Visit_Context.dev-2563EB.svg?size=xs&amp;logoColor=fff&amp;logo=data:image/svg%2Bxml;base64%2CPHN2ZyB2aWV3Qm94PSIwIDAgNzcyLjMyIDUzMS4yIj48cGF0aCBmaWxsLXJ1bGU9ImV2ZW5vZGQiIGQ9Ik0yODcuNTYsMEg3NDUuMjZBMjcuMDYsMjcuMDYsMCwwLDEsNzcyLjMyLDI3LjA2VjQ4NC43N0EyNy4wNiwyNy4wNiwwLDAsMSw3NDUuMjYsNTExLjgzSDI4NC41MUEyNC4wMSwyNC4wMSwwLDAsMSwyNjAuNSw0ODcuODJWMjcuMDZBMjcuMDYsMjcuMDYsMCwwLDEsMjg3LjU2LDBaTTI2MC41LDM1OC4yOGExNTMuNTUsMTUzLjU1LDAsMSwwLDMwNy4xLDBhMTUzLjU1LDE1My41NSwwLDEsMCwtMzA3LjEsMFoiLz48Y2lyY2xlIGN4PSIxNTMuNTUiIGN5PSIzNzcuNjQiIHI9IjE1My41NSIvPjwvc3ZnPg%3D%3D"></picture></a>
</p>

<p align="center">
  <a href="#quickstart">Quickstart</a> ·
  <a href="#what-its-for">What it's for</a> ·
  <a href="#benchmarks">Benchmarks</a> ·
  <a href="#commands">Commands</a> ·
  <a href="#use-it-with-your-tools">Playwright &amp; friends</a> ·
  <a href="#docs">Docs</a>
</p>

## Quickstart

**Windows x64** — Download and review [install.ps1](https://github.com/context-dot-dev/blood-browser/releases/latest/download/install.ps1) from the latest release, then run it from the download directory in x64 PowerShell.

```powershell
.\install.ps1 -AddToPath
blood-browser html example.com
```

The [Windows CLI](docs/WINDOWS.md) requires AVX2. To update, run the installer again.

**Linux and macOS**

```sh
curl -fsSL https://raw.githubusercontent.com/context-dot-dev/blood-browser/main/install.sh | sh
```

Open a new terminal. Grab a page's HTML, after its JavaScript has run:

```sh
blood-browser html example.com
```

Take a screenshot:

```sh
blood-browser screenshot example.com -o page.png
```

That's it. No Chrome to download, no drivers, nothing else to install. The shell installer works on Linux (x64 and Arm64, glibc 2.28 or newer: Ubuntu 20.04, Debian 10, RHEL 8, Amazon Linux 2023) and on Macs with Apple silicon.

With Node, there's nothing to install at all:

```sh
npx -y @context-dot-dev/blood-browser html example.com
```

</details>

## What it's for

- **Scraping.** Runs the page's JavaScript and hands you the finished HTML, text, links or JSON.
- **Browser automation.** Click, type, log in, check out. Keep your Playwright, Puppeteer or Selenium scripts.
- **Crawling at scale.** A 933-page crawl in 29 MB of memory. Headless Chromium took a whole gigabyte.
- **Screenshots and PDFs.** From launch to picture in 20 milliseconds on a small page.
- **AI agents.** An MCP server is built in, so Claude Code, Codex and Cursor can browse with it.

## Benchmarks

These are upstream Blood Browser benchmarks. For Viyoo's extraction checks,
see the [v1 validation report](https://github.com/rocktrees/blood-browser/pull/10#issuecomment-8111887925).

| | Blood Browser | Headless Chromium | |
| --- | ---: | ---: | --- |
| Memory to crawl 933 pages | 29 MB | 1,011 MB | **34x less** |
| Time to crawl 933 pages | 3.8 s | 14.5 s | **3.8x faster** |
| CPU time for that crawl | 1.3 s | 21.2 s | **16x less** |
| 100 runs of a Puppeteer script | 0.58 s | 4.4 s | **7.6x faster** |
| Launch to picture, small page | 20 ms | 144 ms | **7x faster** |
| HTML from 240 real pages | 8.6 pages/s | 4.7 pages/s | **1.8x faster** |
| Size on disk | 26 MB | 273 MB | **10x less** |

<sub>Headless Chromium is `chrome-headless-shell` 151. The crawl and the Puppeteer script are public scripts, used unchanged. The gap is biggest on light pages. On heavy sites it shrinks, and Chrome wins some. <a href="docs/BENCHMARKS.md">Every number, and how to run them yourself</a>.</sub>

## Commands

| Goal | Example |
| --- | --- |
| Get the HTML | `blood-browser html example.com` |
| Get clean Markdown | `blood-browser markdown example.com` |
| Choose an experimental extraction mode in this fork | [Articles, whole documents, paired output and table records](#choosing-an-extraction-mode-in-this-fork) |
| List the links | `blood-browser links example.com` |
| Pull out just the data you want | `blood-browser extract example.com --spec '{"about":"p"}'` |
| Run JavaScript on the page | `blood-browser eval example.com --script 'document.title'` |
| Take a full-page screenshot | `blood-browser screenshot example.com --full-page -o page.png` |
| Save a PDF | `blood-browser pdf example.com -o page.pdf` |
| Start a server for your scripts | `blood-browser serve` |

`blood-browser --help` lists everything.

### Choosing an extraction mode in this fork

Follow [Try Viyoo](#try-viyoo) and run `out/bin/blood-browser` with
one of the commands below. The upstream
release installer does not include these experimental options.

| When to use it | Command | What to check |
| --- | --- | --- |
| You need [one article](docs/ARTICLE-ONLY.md) and its adjacent tables. | `markdown --article-only example.com` | Empty output means the page may lack a unique article. Try a narrower `--selector` or another extractor. |
| The page has [multiple sections](docs/CLEAN-DOCUMENT.md) or no article landmark. | `markdown --clean-document example.com` | Verify which section each table belongs to. This mode returns Markdown alone. |
| You need [quotations and table relationships](docs/PAIRED-RENDER.md). | `render --outputs markdown,text --clean-document example.com` | If `fallback` is true, use your existing extractor. Otherwise verify the quotation and its context together in one view. |
| You need to [trace visible passages](docs/PASSAGES.md). | `render --outputs markdown,text,passages --clean-document example.com` | Inspect byte ranges and filter causes while preserving fallback. |
| You need to [locate omitted content](docs/OMISSIONS.md). | `render --outputs markdown,text,omissions --clean-document example.com` | A container locates a warning. Keep honoring the page's fallback decision. |
| You need [ordered rows from independent sections](docs/SECTION-RECORDS.md). | `render --outputs markdown,text,tables --clean-document example.com` | Inspect each table's warnings. A complete sibling can still have rows when the document requires fallback. |
| You need [physical cells, spans and header paths](docs/GRIDS.md). | `render --outputs grids --clean-document example.com` | Apply your own schema outside the browser. Add `markdown,text` to read the surrounding context in the same snapshot. |

In the [short-page comparison](docs/PAIRED-RENDER.md#selected-public-page-comparison),
14 of 39 pages passed the paired-output checks. Preserving all reference
matches required fallback on the other 25. Running both converters on those
pages increased total conversion time by 28%. The browser reports warnings;
the caller decides when to invoke another extractor.

## Use it with your tools

| Works with | Run |
| --- | --- |
| **Playwright** | `blood-browser serve --cdp` |
| **Puppeteer** | `blood-browser serve --cdp` |
| **Selenium** | `blood-browser serve --webdriver` |
| **MCP** (Claude Code, Codex, Cursor) | `blood-browser mcp` |
| **Command line** | `blood-browser html example.com` |
| **HTTP**, from any language | `blood-browser serve` |

Start it, then change one line in the script you already have.

**Playwright**

```js
const browser = await chromium.connectOverCDP('http://127.0.0.1:9222');
```

**Puppeteer**

```js
const browser = await puppeteer.connect({ browserURL: 'http://127.0.0.1:9222' });
```

**Selenium**

```python
browser = webdriver.Remote('http://127.0.0.1:9222', options=webdriver.ChromeOptions())
```

**MCP**, for Claude Code and Codex (they start it themselves)

```sh
claude mcp add blood-browser -- "$(command -v blood-browser)" mcp
codex mcp add blood-browser -- "$(command -v blood-browser)" mcp
```

In one click: [Cursor](https://cursor.com/en/install-mcp?name=blood-browser&config=eyJjb21tYW5kIjoibnB4IiwiYXJncyI6WyIteSIsIkBjb250ZXh0LWRvdC1kZXYvYmxvb2QtYnJvd3NlciIsIm1jcCJdfQ%3D%3D) or [VS Code](https://insiders.vscode.dev/redirect/mcp/install?name=blood-browser&config=%7B%22type%22%3A%22stdio%22%2C%22command%22%3A%22npx%22%2C%22args%22%3A%5B%22-y%22%2C%22%40context-dot-dev/blood-browser%22%2C%22mcp%22%5D%7D). In Claude Code: `/plugin install blood-browser --marketplace context-dot-dev/blood-browser`. These run it through npx, so there's nothing to install first.

**HTTP**

```sh
curl http://127.0.0.1:9222/v1/html -H 'Content-Type: application/json' -d '{"url":"https://example.com"}'
```

<details>
<summary><b>Full example scripts</b></summary>

### Playwright

Save it as `playwright.mjs`, then run `npm install playwright-core` and `node playwright.mjs`.

```js
import { chromium } from 'playwright-core';

const browser = await chromium.connectOverCDP('http://127.0.0.1:9222');
const page = await browser.newPage();
await page.goto('https://example.com');
console.log(await page.title());
await page.screenshot({ path: 'page.png' });
await browser.close();
```

### Puppeteer

Save it as `puppeteer.mjs`, then run `npm install puppeteer-core` and `node puppeteer.mjs`.

```js
import puppeteer from 'puppeteer-core';

const browser = await puppeteer.connect({ browserURL: 'http://127.0.0.1:9222' });
const page = await browser.newPage();
await page.goto('https://example.com');
console.log(await page.title());
await page.screenshot({ path: 'page.png' });
await browser.close();
```

### Selenium

Save it as `page.py`, then run `python3 -m venv venv`, `venv/bin/pip install selenium` and `venv/bin/python page.py`.

```python
from selenium import webdriver

browser = webdriver.Remote('http://127.0.0.1:9222', options=webdriver.ChromeOptions())
browser.get('https://example.com')
print(browser.title)
browser.save_screenshot('page.png')
browser.quit()
```

</details>

## Docker

These commands run the upstream image. [Build Viyoo from source](#try-viyoo)
for the additional outputs.

```sh
docker run --rm ghcr.io/context-dot-dev/blood-browser html example.com
docker run --rm -p 127.0.0.1:9222:9222 -e BLOOD_BROWSER_TOKEN=secret ghcr.io/context-dot-dev/blood-browser
```

Connect to `ws://127.0.0.1:9222/?token=secret`. Pick your own token, and never open that port to the internet.

## Good to know

It's early, and it's moving fast. Not there yet:

- **Audio and video** don't play.
- **Sites that block bots** will block this one too. It gives its own name and doesn't hide.
- **Very heavy web apps** can be slow.
- **Windows x64** has an experimental [native CLI build](#windows-x64). For the full CLI use WSL or Docker. Intel Macs can use Docker.
- **It hasn't had a security audit.** Don't open pages you don't trust on a machine with secrets.

[What works and what doesn't](docs/SUPPORT.md) · [How close it gets to Chrome](docs/CONFORMANCE.md)

## Docs

[Commands](apps/web/content/docs/cli.mdx) · [HTTP](apps/web/content/docs/http-api.mdx) · [Playwright](apps/web/content/docs/playwright.mdx) · [Puppeteer](apps/web/content/docs/puppeteer.mdx) · [Selenium](apps/web/content/docs/selenium.mdx) · [MCP](apps/web/content/docs/mcp.mdx) · [AI agent](apps/web/content/docs/agent.mdx) · [Scraping guide](apps/web/content/docs/guides/scraping.mdx) · [Servers](apps/web/content/docs/server.mdx) · [Troubleshooting](apps/web/content/docs/about/troubleshooting.mdx)

## Build from source

For Linux and macOS, follow [Try Viyoo](#try-viyoo). On Ubuntu 24.04,
install these prerequisites first:

```sh
sudo apt-get install clang-18 lld-18 curl git ca-certificates fonts-liberation
```

On other systems `doctor` lists the packages it needs. See the
[architecture guide](docs/ARCHITECTURE.md) for how the code is laid out.

### Windows x64

The release workflow cross-compiles the Windows executable on Linux with the pinned
Blood compiler, Clang, LLD and MinGW-w64, then tests it on Windows Server 2025.
See [build and test instructions](docs/WINDOWS.md#build-and-test).

The [Windows release](docs/WINDOWS.md) processes multiple URLs sequentially. The worker
pool, servers, MCP, agent and saved scripts still need Unix process support.

## License

[MIT](LICENSE). Fork it, change it, make it better. Fonts and other third-party files keep [their own terms](THIRD-PARTY.md).

Viyoo builds on the work of [Context.dev](https://github.com/context-dot-dev/blood-browser)
and the Blood Browser contributors. The original copyright and license are preserved.

See [guarded public acquisition and witnessed table rows](docs/GUARDED-ACQUISITION.md) for optional client tools.
