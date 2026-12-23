# Job Find India — Multi-Source Job Scraper & Aggregator

[![Job Find India CI](https://github.com/Ajayreddywadi/Job-Find-India/actions/workflows/ci.yml/badge.svg)](https://github.com/Ajayreddywadi/Job-Find-India/actions/workflows/ci.yml)
[![Docker](https://img.shields.io/badge/docker-%230db7ed.svg?style=flat&logo=docker&logoColor=white)](https://www.docker.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python Version](https://img.shields.io/badge/python-3.9%20%7C%203.10%20%7C%203.11%20%7C%203.12%20%7C%203.13-blue.svg)](https://www.python.org/)

Job Find India is a professional, high-performance web aggregator for tech jobs and internships in India. It aggregates results from **LinkedIn**, **Unstop**, **Himalayas**, **Jobicy**, **Remotive**, and **Arbeitnow** concurrently using a thread-safe connection pooling architecture.

---

## 🏗️ Architecture Design

```mermaid
graph TD
    UI["index.html (Vanilla Frontend)"] -- AJAX GET --> API["api.py (Flask REST API)"]
    API --> Aggregator["JobAggregator (services/search_service.py)"]
    Aggregator --> Pool["ThreadPoolExecutor (Concurrency Pool)"]
    
    subgraph Concrete Scrapers
        Pool --> scrapers.linkedin["LinkedInScraper"]
        Pool --> scrapers.unstop["UnstopScraper"]
        Pool --> scrapers.himalayas["HimalayasScraper"]
        Pool --> scrapers.jobicy["JobicyScraper"]
        Pool --> scrapers.remotive["RemotiveScraper"]
        Pool --> scrapers.arbeitnow["ArbeitnowScraper"]
    end
    
    scrapers.linkedin & scrapers.unstop & scrapers.himalayas & scrapers.jobicy & scrapers.remotive & scrapers.arbeitnow -- Yield --> Merger["Merge & Deduplicate"]
    Merger --> Validator["services/validator.py (Compliance check)"]
    Validator --> Sorter["Keyword Relevance & Location Priority Sorting"]
    Sorter --> Response["JSON Response Schema"]
    Response --> UI
```

---

## ⚡ Features

| Feature | Detail |
|---|---|
| 🔍 **Smart City Search** | Fuzzy city matching — "Mysore", "Mysor", "mysuru" all resolve to Mysuru |
| 🗺️ **City Alias Normalisation** | 115 city-name mappings (44 alternate aliases): Bangalore→Bengaluru, Bombay→Mumbai, Gurgaon→Gurugram, Vizag→Visakhapatnam, etc. |
| 📍 **City Dropdown** | Searchable autocomplete dropdown with 89 Indian cities (plus India and Remote options); keyboard navigation supported |
| 🌍 **Smart Fallback** | No results in Mysuru? Auto-falls back to Bengaluru → Karnataka → Remote → India with toast message |
| 🔄 **Parallel Scraping** | ThreadPoolExecutor fetches 6 sources simultaneously |
| 🧹 **Deduplication** | Removes duplicate job URLs across all sources |
| 📊 **Sidebar Filters** | Filter by job type, source, salary; sortable results |
| 📥 **Data Export** | Export results to CSV or JSON formats |
| 🚫 **German Filter** | Non-Indian-restricted jobs (Germany/US/UK-only) are filtered out for India searches |
| 💻 **UX Polish** | Dynamic pulsing skeleton loaders, localStorage recent search memory, and hotkey support (`/` to focus) |

---

## 🚀 Quick Start

### Option 1: Docker Compose (Recommended)
Launch the entire stack (Flask backend + Nginx frontend) with a single command:
```bash
# first time only: create a secret (.env is git-ignored)
echo "SECRET_KEY=$(python -c 'import secrets; print(secrets.token_hex(32))')" > .env
docker-compose up --build
```
* Frontend available at: `http://localhost:8000`
* Backend REST API available at: `http://localhost:5000`

### Option 2: Local Installation

1. **Install Dependencies:**
   ```bash
   pip install -r requirements.txt
   ```
2. **Start the API backend:**
   ```bash
   python api.py
   ```
3. **Serve the Frontend:**
   Use Nginx, Live Server, or Python HTTP Server:
   ```bash
   python -m http.server 8000
   ```
4. **Open your browser at:** `http://localhost:8000`

---

## 📜 API Documentation

### GET `/api/jobs`
Fetches and merges job postings concurrently.

**Parameters:**
* `keyword` (required): The search terms (e.g. `React Developer`).
* `location` (optional): Canonical location city (defaults to `India`).

**Example Response:**
```json
{
  "jobs": [
    {
      "title": "React Developer",
      "company": "Infosys",
      "location": "Bengaluru, Karnataka, India",
      "url": "https://www.linkedin.com/jobs/view/...",
      "source": "LinkedIn",
      "date_posted": "2026-08-01",
      "job_type": "Full-time",
      "tags": "LinkedIn, Careers",
      "description": "Apply directly on LinkedIn...",
      "salary": ""
    }
  ],
  "fallback_used": false,
  "fallback_message": "",
  "searched_location": "bengaluru",
  "count": 1
}
```

---

## 🔒 Security

The application includes the following security controls:

* **Authentication:** Session-cookie authentication with Werkzeug password hashing. Session cookies use `HttpOnly` and `SameSite=Lax`, and are marked `Secure` in production.
* **Secret management:** The Flask secret key is read from the environment; production refuses to start without it.
* **CSRF protection:** State-changing requests must include a valid CSRF token.
* **CORS allowlist:** Only configured frontend origins can call the API with credentials.
* **Login rate limiting:** Repeated failed login attempts are limited per IP and email.
* **Upload validation:** Resume uploads are size-capped and checked by file content, including a DOCX unpacked-size cap.
* **XSS and link safety:** Job data is escaped before rendering, inline event handlers are avoided, and job links are restricted to `http://` and `https://`.
* **Export safety:** Spreadsheet formula injection is neutralised in CSV/Excel exports.
* **Database and input handling:** Parameterised SQL queries and server-side input validation.

These controls are covered by **21 security regression tests** in [`tests/test_security.py`](tests/test_security.py). See [`SECURITY.md`](SECURITY.md) for the security review, Bandit/pip-audit/OWASP ZAP audit notes, and known remaining risks.

---

## 🧪 Testing

Execute the test suite using `pytest`:
```bash
python -m pytest
```

The suite currently contains **113 tests**, including 21 security regression tests.

---

## 🗺️ Roadmap & Future Scope
* **Cache Layer:** Integrate lightweight SQLite requests-caching to decrease API load times.
* **Email Alerts:** Schedule daily alerts for new jobs matching user search profiles.
* **Salary Analytics:** Include simple charts highlighting average salaries per technology node.
