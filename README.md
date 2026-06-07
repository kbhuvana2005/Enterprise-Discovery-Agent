# Enterprise Discovery Agent

## Overview

Enterprise Discovery Agent is an AI-powered system that discovers enterprise applications from unstructured documents, identifies integration gaps, and generates production-ready connector packages.

The solution is built in three progressive levels:

### Level 1 – Systems Discovery

* Extract systems from documents
* Identify existing integrations
* Generate structured system inventory

### Level 2 – Use Case Mapping & Gap Analysis

* Map automation goals to enterprise systems
* Identify missing integrations
* Estimate effort and business priority
* Generate dependency mapping

### Level 3 – Integration & Agent Code Generation

* Generate connector modules
* Generate agent definitions (YAML)
* Generate unit tests
* Generate README and requirements files
* Save generated packages to disk

## Tech Stack

* Python
* Streamlit
* Groq LLM
* OCR (Tesseract)
* Pandas

## How to Run

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Architecture

Document Upload
→ Discovery
→ Gap Analysis
→ Code Generation

## Screenshots

(Add screenshots of Level 1, Level 2, and Level 3)

## Future Improvements

* Confidence scoring
* ZIP package export
* Multi-document dependency graphs
* Real connector templates
