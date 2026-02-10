# Word to Excel/CSV Converter

A web application that converts Word documents (.docx, .doc) to Excel (.xlsx) or CSV format with a user-friendly interface.

## Features

- **Web UI**: Drag-and-drop interface for uploading Word documents
- **Multiple Formats**: Convert to Excel (.xlsx) or CSV (.csv)
- **Batch Processing**: Convert multiple files at once
- **Table Support**: Extract tables into separate Excel sheets
- **File Validation**: Checks file types and size limits
- **Download Options**: Individual file downloads or zip archive

## Installation

1. Install Python dependencies:
```bash
pip install -r requirements.txt
```

2. Run the web application:
```bash
python app.py
```

3. Open your browser and navigate to `http://localhost:5000`

## Usage

### Web Interface
1. Drag and drop Word documents or click to upload
2. Choose output format (Excel or CSV)
3. Select whether to include tables in separate sheets (Excel only)
4. Click "Convert Files"
5. Download converted files individually

### Command Line Interface
```bash
# Convert single file to Excel
python word_to_excel_converter.py input.docx -o output.xlsx

# Convert single file to CSV
python word_to_excel_converter.py input.docx -f csv -o output.csv

# Batch convert all Word files in directory
python word_to_excel_converter.py /path/to/word/files -b -f excel
```

## Supported File Types

- **Input**: .docx, .doc (note: .doc support requires conversion to .docx first)
- **Output**: .xlsx (Excel), .csv (Comma Separated Values)

## File Size Limits

- Maximum file size: 10MB per file
- Multiple files supported for batch processing

## Requirements

- Python 3.7+
- Flask 2.3.3+
- python-docx 0.8.11+
- pandas 2.1.4+
- openpyxl 3.1.2+

## Project Structure

```
├── app.py                          # Flask web application
├── word_to_excel_converter.py      # Core conversion logic
├── requirements.txt                # Python dependencies
├── templates/
│   └── index.html                  # Web UI template
└── README.md                       # This file
```

## Error Handling

The application includes comprehensive error handling for:
- Invalid file types
- File size limits
- Corrupted Word documents
- Conversion failures
- Network issues

## Security Features

- File type validation
- Secure filename handling
- Temporary file cleanup
- Input sanitization