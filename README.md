# OrgLens AI — Kazakhtelecom Organizational Analysis MVP

[![Python tests](https://github.com/GawanjiAIeng/OrgLens-AI/actions/workflows/tests.yml/badge.svg)](https://github.com/GawanjiAIeng/OrgLens-AI/actions/workflows/tests.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

A locally runnable **Track 11** demonstration of organizational-document comparison with traceable references. This is an independent hackathon prototype, **not** affiliated with or endorsed by Kazakhtelecom. All provided sample documents are fictional.

## Quick start on Windows

1. Extract ZIP. Open the **inner folder containing `server.py`**, not just the outer extracted folder.
2. Double-click `START_WINDOWS.bat`, or open CMD inside that folder and run:
   ```bat
   py -3 server.py
   ```
3. Open **http://127.0.0.1:8000** in Chrome or Edge.
4. Select **Start an analysis → Load demo documents → Analyze restructure**.

> **Important:** If Windows reports `can't open file server.py`, run `dir /s /b server.py` to locate it, then `cd` into that folder. You do not need to create a Python virtual environment for the TXT demonstration.

## PDF and Word support (optional)

To analyze `.pdf` and `.docx` files, install:
```bat
py -3 -m pip install -r requirements.txt
```
The default TXT/MD demonstration uses only the Python standard library (Python 3.10+). PDF parsing requires selectable text; **OCR is not included**. DOCX tables are flattened, so double-check duty attribution.

## Features

- Upload two organizational policies (before / after) as TXT, MD, PDF, or DOCX.
- Extract department headings and bullet / sentence responsibilities.
- Match responsibilities via transparent lexical / synonym-aware comparison.
- Highlight five change categories: **possible duplicate**, **potentially removed**, **transferred**, **changed wording**, **new or unmatched**.
- Show a line-linked source excerpt and file name for every finding.
- Illustrative review-priority indicator and filterable findings.
- Export structured JSON and self-contained printable HTML evidence report.
- Local-only backend with no cloud request or database storage; optional local Ollama calls stay on localhost.
- Fictional sample before/after policies included.

## Optional real AI (Ollama)

Install Ollama separately, then in another CMD window run:

```bat
ollama pull qwen2.5:1.5b
```

Start this app as usual and tick **Enhance explanations with local Ollama AI** before analysis. The model must be available at `http://127.0.0.1:11434`; the app automatically falls back to baseline if it is unavailable or takes longer than 12 seconds. LLM questions are auxiliary, not guaranteed correct and not verified independently.

## Model honesty and evidence

The default engine is a **heuristic NLP baseline**. An **optional real local LLM** (Ollama) can add reviewer questions to existing evidence-linked findings; it cannot create or remove findings or citations. The LLM feature is disabled by default. The algorithm can misclassify paraphrases, miss implicit responsibilities and incorrectly flag legitimate shared ownership. Similarity indicators are **not calibrated probabilities**. Report findings are suggested for expert review; never treat them as proof of a company's organizational structure. The illustrative risk index is not validated against real restructuring outcomes.

The uploaded file contents remain in local server memory for request processing and are not saved or transmitted to third-party APIs by this application. TXT line numbers refer to file lines. DOCX/PDF line numbers refer to the extracted text sequence and may differ from visually displayed lines.

## Files

```
server.py                  Local Python HTTP server and JSON APIs
index.html                Frontend shell
static/styles.css         Responsive user interface
static/app.js             Upload, analysis UI, filtering, evidence, exports
core/analyzer.py          Responsibility extractor and comparison algorithm
core/readers.py           TXT / DOCX / PDF extraction
samples/BEFORE_restructure.txt   Fictional source document
samples/AFTER_restructure.txt    Fictional revised document
tests/test_analysis.py    Automated tests
requirements.txt          Optional PDF/DOCX dependencies
START_WINDOWS.bat         One-click Windows starter
RUN_TESTS.bat             One-click test runner
```

## Test

```bat
py -3 -m unittest discover -s tests -v
```

The same standard-library test suite runs automatically on pushes and pull requests for Python 3.10 and 3.14.

## Architecture

Browser file upload → local `/api/analyze` → text extraction → department/duty parsing → lexical matching → change detection → evidence-linked JSON → UI + HTML / JSON export.

### API

- `GET /api/health`
- `GET /api/samples`
- `POST /api/analyze` using `{before:{name,base64},after:{name,base64}}`

## Future expansion

Add user accounts, version history, PDF page anchors, embeddings-based Kazakh/Russian/English semantic matching, an optional grounded LLM to explain already-cited excerpts, explainable audit controls, and human review state.

## Security and deployment

This is **local demonstration software only**, bound to `127.0.0.1`. It has no user authentication, encrypted storage, rate limits, or production document governance. Do not expose it publicly or upload confidential documents without security review.

## License

This project is distributed under the MIT License. See [LICENSE](LICENSE).
