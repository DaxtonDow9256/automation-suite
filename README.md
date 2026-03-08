> ⚠️ This repository is source-available but NOT open source.
> All rights reserved. Contact dowdaxton@gmail.com for licensing.
> 
# Automation Script Suite

A collection of production-ready Python scripts for file management, web scraping, and report generation.

**Author:** Daxton Dow  
**GitHub:** [DaxtonDow9256](https://github.com/DaxtonDow9256)  
**Contact:** dowdaxton@gmail.com

---

## Scripts

| Script | Description |
|---|---|
| `file_manager.py` | Organize and bulk-rename files in any directory |
| `scraper.py` | Scrape headlines, links, images, or custom selectors from websites |
| `report_generator.py` | Generate text or HTML reports from CSV/JSON data |

---

## Setup

```bash
pip install requests beautifulsoup4 pandas
```

---

## Usage

### 1. File Manager

```bash
# Organize a folder by file type (dry run first)
python file_manager.py /path/to/folder --organize --dry-run
python file_manager.py /path/to/folder --organize

# Bulk rename with prefix and sequential numbering
python file_manager.py /path/to/folder --rename --prefix "project_" --sequential

# Undo last rename
python file_manager.py /path/to/folder --undo
```

### 2. Web Scraper

```bash
# Scrape headlines from a page
python scraper.py https://example.com --mode headlines

# Scrape links from multiple pages, export CSV
python scraper.py https://site1.com https://site2.com --mode links --format csv

# Extract elements by CSS selector
python scraper.py https://example.com --mode selector --selector "div.article p"
```

### 3. Report Generator

```bash
# Generate both text and HTML report from CSV
python report_generator.py data.csv --title "Sales Report" --format both

# HTML only with custom output name
python report_generator.py data.json --title "Q1 Analysis" --format html --output q1_report
```

---

## Features

- **Dry-run mode** — preview changes before applying them  
- **Undo support** — reverse bulk renames with a single flag  
- **Polite scraping** — randomized delays, retry logic, proper headers  
- **Flexible export** — JSON, CSV, plain text, or HTML  
- **Full docstrings** — every function documented and type-hinted  

---

*Built for real-world use. Clean, documented, and ready to deploy.*
