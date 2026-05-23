# Data Cleaning & Structural Validation System

## Project Overview
This project provides a polished frontend interface and a data cleaning pipeline for transforming raw datasets into analysis-ready, reliable output.

The system performs:
- Data upload and ingestion from CSV files
- Data profiling and quality reporting
- Duplicate detection and removal
- Missing value handling
- Structural validation of emails, dates, and numeric fields
- Standardization of formats for consistent output
- Export of cleaned results as CSV

## Core Components

### 1. Data Input Module
- `index.html` includes a user-friendly upload control
- `script.js` reads CSV content and converts it into records

### 2. Data Profiling Module
- Computes total records, duplicate count, missing value totals
- Produces a quick quality summary visible in the UI

### 3. Duplicate Removal Module
- Filters out repeated rows using normalized field signatures
- Keeps the first occurrence of each unique record

### 4. Missing Value Handling Module
- Replaces absent values with safe defaults:
  - unknown email placeholder
  - default date
  - fallback text values

### 5. Structural Validation Module
- Fixes malformed emails and date strings
- Validates age ranges and normalizes numeric fields

### 6. Data Standardization Module
- Converts dates into `YYYY-MM-DD`
- Normalizes names and email lowercase formatting
- Outputs consistent values for analytics

### 7. Output Module
- Displays a preview of cleaned results in a table
- Allows export with `export_csv()` style functionality

## Workflow
1. Upload raw CSV
2. Profile dataset quality
3. Deduplicate repeated rows
4. Handle missing values
5. Validate and repair structural issues
6. Standardize formats
7. Export clean CSV

## Run Instructions
1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
2. Start the backend server:
   ```bash
   python app.py
   ```
3. Open your browser to `http://127.0.0.1:5000`.
4. Upload a CSV file.
5. Review the summary metrics and preview.
6. Click `Export Clean CSV` to download cleaned data from the backend.

## Backend & Database
- `app.py` — Flask backend serving the frontend and API endpoints
- `data_cleaning.db` — SQLite database generated automatically when the app runs
- Stores raw and cleaned records for each uploaded dataset
- Supports `POST /api/upload` and `GET /api/download`

## Technologies Used
- HTML
- CSS
- JavaScript
- Python
- Flask
- SQLite

## Example Project Files
- `index.html` — UI structure and upload interface
- `styles.css` — modern UI/UX styling and responsive layout
- `script.js` — frontend integration with backend endpoints
- `app.py` — Python backend and database handler
- `requirements.txt` — Python dependencies
- `README.md` — project description and documentation
- `sample.csv` — example dataset for testing
