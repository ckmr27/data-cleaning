import csv
import io
import json
import os
import re
import sqlite3
from datetime import datetime
from flask import Flask, jsonify, request, send_file

app = Flask(__name__, static_folder='.', static_url_path='')
DB_PATH = 'data_cleaning.db'

CREATE_RAW_TABLE = '''
CREATE TABLE IF NOT EXISTS raw_records (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    dataset_name TEXT,
    row_index INTEGER,
    raw_json TEXT
);
'''

CREATE_CLEANED_TABLE = '''
CREATE TABLE IF NOT EXISTS cleaned_records (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    dataset_name TEXT,
    row_index INTEGER,
    cleaned_json TEXT
);
'''

FIELD_DELIMITER = ','


def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def initialize_database():
    conn = get_db_connection()
    conn.executescript(CREATE_RAW_TABLE + CREATE_CLEANED_TABLE)
    conn.commit()
    conn.close()


def parse_csv(text):
    reader = csv.reader(io.StringIO(text), skipinitialspace=True)
    rows = [row for row in reader if any(cell.strip() for cell in row)]
    if not rows:
        return [], []
    headers = [header.strip() for header in rows[0]]
    records = []
    for line_index, row in enumerate(rows[1:], start=1):
        record = {headers[i]: (row[i].strip() if i < len(row) else '') for i in range(len(headers))}
        records.append(record)
    return headers, records


def normalize_value(value):
    return str(value or '').strip().lower()


def remove_duplicates(records, headers):
    seen = set()
    result = []
    for record in records:
        signature = tuple(normalize_value(record.get(header, '')) for header in headers)
        if signature not in seen:
            seen.add(signature)
            result.append(record)
    return result


def fill_missing_values(records, headers):
    filled = []
    for record in records:
        copy = {k: v for k, v in record.items()}
        for field in headers:
            if not copy.get(field) or copy[field].strip() == '':
                lower = field.lower()
                if 'email' in lower:
                    copy[field] = 'unknown@example.com'
                elif 'date' in lower:
                    copy[field] = '1970-01-01'
                elif 'id' in lower:
                    copy[field] = '0'
                elif 'age' in lower:
                    copy[field] = '25'
                else:
                    copy[field] = 'Unknown'
        filled.append(copy)
    return filled


def validate_and_standardize(records, headers):
    validated = []
    for record in records:
        copy = {k: v for k, v in record.items()}
        for field in headers:
            value = copy.get(field, '')
            lower = field.lower()
            if 'email' in lower:
                copy[field] = standardize_email(value)
            elif 'date' in lower:
                copy[field] = standardize_date(value) or '1970-01-01'
            elif 'age' in lower:
                copy[field] = standardize_age(value)
            elif 'name' in lower:
                copy[field] = standardize_name(value)
        validated.append(copy)
    return validated


def standardize_email(value):
    email = str(value or '').strip().lower()
    if not email or '@' not in email or re.search(r'\s', email):
        return 'unknown@example.com'
    if email.endswith('@'):
        return email[:-1] + 'example.com'
    if not re.match(r'^[^@\s]+@[^@\s]+\.[^@\s]+$', email):
        parts = email.split('@')
        if len(parts) == 2 and parts[0]:
            return parts[0] + '@example.com'
        return 'unknown@example.com'
    return email


def standardize_date(value):
    text = str(value or '').strip()
    if not text:
        return None
    normalized = text.replace('.', '-').replace('/', '-').replace(',', '')
    for fmt in ['%Y-%m-%d', '%d-%m-%Y', '%m-%d-%Y', '%m-%d-%y', '%d %b %Y', '%d %B %Y', '%b %d %Y', '%B %d %Y']:
        try:
            parsed = datetime.strptime(normalized, fmt)
            return parsed.strftime('%Y-%m-%d')
        except ValueError:
            continue
    try:
        parsed = datetime.fromisoformat(normalized)
        return parsed.strftime('%Y-%m-%d')
    except ValueError:
        pass
    parts = normalized.split('-')
    if len(parts) == 3:
        try:
            year, month, day = parts
            if len(year) == 2:
                year = '20' + year
            candidate = datetime(int(year), int(month), int(day))
            return candidate.strftime('%Y-%m-%d')
        except ValueError:
            pass
    return None


def standardize_age(value):
    try:
        age = int(float(str(value).strip()))
    except ValueError:
        return '25'
    if age < 0 or age > 120:
        return '25'
    return str(age)


def standardize_name(value):
    text = str(value or '').strip()
    return ' '.join(word.capitalize() for word in text.split()) if text else 'Unknown'


def profile_quality(records, headers):
    missing_counts = {field: 0 for field in headers}
    seen = set()
    duplicate_count = 0
    for record in records:
        for field in headers:
            if not record.get(field) or str(record[field]).strip() == '':
                missing_counts[field] += 1
        signature = tuple(normalize_value(record.get(field, '')) for field in headers)
        if signature in seen:
            duplicate_count += 1
        else:
            seen.add(signature)
    return {
        'totalRecords': len(records),
        'missingByField': missing_counts,
        'duplicates': duplicate_count,
        'headers': headers,
    }


def count_issues(records, headers):
    issues = 0
    for record in records:
        for field in headers:
            value = str(record.get(field, '')).lower()
            if 'unknown' in value or value == '1970-01-01':
                issues += 1
                break
    return issues


def save_dataset(dataset_name, raw_records, cleaned_records, headers):
    conn = get_db_connection()
    conn.execute('DELETE FROM raw_records WHERE dataset_name = ?', (dataset_name,))
    conn.execute('DELETE FROM cleaned_records WHERE dataset_name = ?', (dataset_name,))
    for index, row in enumerate(raw_records, start=1):
        conn.execute('INSERT INTO raw_records (dataset_name, row_index, raw_json) VALUES (?, ?, ?)',
                     (dataset_name, index, json.dumps(row)))
    for index, row in enumerate(cleaned_records, start=1):
        conn.execute('INSERT INTO cleaned_records (dataset_name, row_index, cleaned_json) VALUES (?, ?, ?)',
                     (dataset_name, index, json.dumps(row)))
    conn.commit()
    conn.close()


def load_cleaned_records(dataset_name):
    conn = get_db_connection()
    rows = conn.execute(
        'SELECT cleaned_json FROM cleaned_records WHERE dataset_name = ? ORDER BY row_index',
        (dataset_name,)
    ).fetchall()
    conn.close()
    return [json.loads(row['cleaned_json']) for row in rows]


def build_csv_string(headers, rows):
    output = io.StringIO()
    writer = csv.writer(output, quoting=csv.QUOTE_MINIMAL)
    writer.writerow(headers)
    for row in rows:
        writer.writerow([row.get(field, '') for field in headers])
    return output.getvalue()


@app.route('/')
def ui_index():
    return app.send_static_file('index.html')


@app.route('/api/upload', methods=['POST'])
def api_upload():
    if 'file' not in request.files:
        return jsonify({'error': 'No file uploaded'}), 400
    upload = request.files['file']
    text = upload.stream.read().decode('utf-8', errors='replace')
    headers, records = parse_csv(text)
    if not headers:
        return jsonify({'error': 'Uploaded file is empty or invalid'}), 400
    dataset_name = upload.filename or 'default_dataset'
    profile = profile_quality(records, headers)
    deduped = remove_duplicates(records, headers)
    filled = fill_missing_values(deduped, headers)
    cleaned = validate_and_standardize(filled, headers)
    save_dataset(dataset_name, records, cleaned, headers)
    response = {
        'datasetName': dataset_name,
        'headers': headers,
        'sampleRows': cleaned[:20],
        'metrics': {
            'totalRecords': profile['totalRecords'],
            'duplicateCount': profile['duplicates'],
            'missingCount': sum(profile['missingByField'].values()),
            'issueCount': count_issues(cleaned, headers)
        }
    }
    return jsonify(response)


@app.route('/api/download', methods=['GET'])
def api_download():
    dataset_name = request.args.get('dataset', 'default_dataset')
    cleaned = load_cleaned_records(dataset_name)
    if not cleaned:
        return jsonify({'error': 'No cleaned data found for this dataset'}), 404
    headers = list(cleaned[0].keys())
    csv_text = build_csv_string(headers, cleaned)
    return send_file(
        io.BytesIO(csv_text.encode('utf-8')),
        mimetype='text/csv',
        as_attachment=True,
        download_name='cleaned_data.csv'
    )


if __name__ == '__main__':
    initialize_database()
    app.run(debug=True)
