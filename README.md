# DevBlog

A responsive tech blog with six sample articles, instant JavaScript category filters, and a newsletter form backed by a small Python API. Its S3/CloudFront and EC2 deployment is documented as an optional reference, not a live deployment.

## Run locally

```sh
python3 server.py
```

Open <http://127.0.0.1:8000>. Choose Engineering, Cloud, or Testing to see two relevant posts; open an article with its **Read article** control. Sign up with a test address such as `reader@example.com`. No email is sent. The address is saved locally to `data/devblog.sqlite3`, which is ignored by Git. Submitting the same address twice keeps one row and returns the same message.

Python 3.10+ is sufficient to run; there are no required pip packages. The local server binds to loopback and is intended for demos, not internet-facing use.

## Verify it

```sh
python3 -m unittest discover -s tests -p "test_*.py" -v
node --test tests/articles.test.mjs
```

The Python suite starts the actual local server on an unused port and exercises HTTP asset delivery, health, request validation, and persistent duplicate handling through a temporary database. The Node 20+ suite checks article data and category selection.

An optional browser smoke test checks keyboard filtering, article disclosure, live signup, and layout overflow from 320 to 1440 pixels. If using a local Playwright installation:

```sh
npm install --no-save --package-lock=false playwright
npx playwright install chromium
node tests/browser-smoke.cjs
```

Set `CHROMIUM_PATH` if pointing Playwright at an existing compatible Chromium binary.

## Components

| Path | Responsibility |
| --- | --- |
| `public/` | Semantic HTML, responsive CSS, JavaScript article filtering and signup UI |
| `server.py` | Standard-library WSGI app, input validation, and SQLite persistence |
| `tests/` | HTTP integration tests and JavaScript assertions |
| [`deploy/`](deploy/README.md) | Private S3 origin template, narrow deploy permissions, upload script, and EC2 service example |

The website article text is original demo content, and the interface asks visitors not to submit real addresses. There is no mailing list provider or administration console. A production build needs authentication where appropriate, data retention and consent controls, rate controls, a patched WSGI deployment, and a deployment-specific review.

**Portfolio description:** Built a responsive JavaScript tech blog with category filtering and a Python newsletter signup API. Verified the API over HTTP using SQLite and documented how to serve the static frontend from private S3 behind CloudFront with an EC2 backend.
