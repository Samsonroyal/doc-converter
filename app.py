from flask import Flask, render_template, request, send_file, jsonify, session
import os
import tempfile
from pathlib import Path
from werkzeug.utils import secure_filename
from word_to_excel_converter import WordToExcelConverter
import zipfile
from datetime import datetime
import uuid

app = Flask(__name__)
app.secret_key = 'your-secret-key-here-change-in-production'
app.config['MAX_CONTENT_LENGTH'] = 10 * 1024 * 1024  # 10MB max file size
app.config['UPLOAD_FOLDER'] = tempfile.mkdtemp()

# Global storage for converted files (in production, use a database or Redis)
converted_files_storage = {}

# Allowed file extensions
ALLOWED_EXTENSIONS = {'docx', 'doc'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/upload-temp', methods=['POST'])
def upload_temp_file():
    try:
        if 'file' not in request.files:
            return jsonify({'error': 'No file provided'}), 400
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400
        
        if not allowed_file(file.filename):
            return jsonify({'error': 'Invalid file type'}), 400
        
        # Create temporary directory for this session
        temp_dir = tempfile.mkdtemp()
        filename = secure_filename(file.filename)
        temp_path = os.path.join(temp_dir, filename)
        
        file.save(temp_path)
        
        return jsonify({
            'success': True,
            'temp_path': temp_path,
            'filename': filename
        })
        
    except Exception as e:
        return jsonify({'error': f'Upload error: {str(e)}'}), 500

@app.route('/preview/<filename>')
def preview_document(filename):
    try:
        # Find the uploaded file by filename in temp directories
        temp_dir = tempfile.gettempdir()
        file_path = None
        
        # Search in all temp directories
        for root, dirs, files in os.walk(temp_dir):
            if filename in files:
                file_path = os.path.join(root, filename)
                break
        
        if not file_path:
            return jsonify({'error': 'File not found'}), 404
        
        converter = WordToExcelConverter()
        metadata = converter.extract_document_metadata(file_path)
        
        return jsonify({
            'success': True,
            'metadata': metadata,
            'filename': filename
        })
        
    except Exception as e:
        return jsonify({'error': f'Preview error: {str(e)}'}), 500

@app.route('/convert', methods=['POST'])
def convert_files():
    try:
        if 'files' not in request.files:
            return jsonify({'error': 'No files provided'}), 400
        
        files = request.files.getlist('files')
        if not files or all(f.filename == '' for f in files):
            return jsonify({'error': 'No files selected'}), 400
        
        output_format = request.form.get('format', 'excel')
        include_tables = request.form.get('include_tables', 'true').lower() == 'true'
        csv_delimiter = request.form.get('csvDelimiter', ',')
        text_encoding = request.form.get('textEncoding', 'utf-8')
        merge_documents = request.form.get('mergeDocuments', 'false').lower() == 'true'
        split_sections = request.form.get('splitSections', 'false').lower() == 'true'
        table_detection = request.form.get('tableDetection', 'auto')
        
        converter = WordToExcelConverter()
        converted_files = []
        
        # Create a temporary directory for converted files
        temp_dir = tempfile.mkdtemp()
        
        for file in files:
            if file and allowed_file(file.filename):
                # Save uploaded file temporarily
                filename = secure_filename(file.filename)
                temp_input_path = os.path.join(temp_dir, filename)
                file.save(temp_input_path)
                
                # Convert the file
                try:
                    if merge_documents and len(files) > 1:
                        # Merge all documents into one file
                        if output_format == 'csv':
                            # For CSV, concatenate content
                            all_content = []
                            for temp_file in [os.path.join(temp_dir, secure_filename(f.filename)) for f in files]:
                                content = converter.read_word_document(temp_file)
                                all_content.extend(content)
                            
                            output_filename = 'merged_document.csv'
                            temp_output_path = os.path.join(temp_dir, output_filename)
                            df = pd.DataFrame({'Content': all_content})
                            df.to_csv(temp_output_path, index=False, sep=csv_delimiter, encoding=text_encoding)
                        else:
                            # For Excel, use merge function
                            temp_file_paths = [os.path.join(temp_dir, secure_filename(f.filename)) for f in files]
                            output_filename = 'merged_document.xlsx'
                            temp_output_path = os.path.join(temp_dir, output_filename)
                            converter.merge_documents_to_excel(temp_file_paths, temp_output_path)
                        
                        # Only add one file to results
                        converted_files.append({
                            'original_name': 'Multiple documents',
                            'converted_name': output_filename,
                            'file_path': temp_output_path,
                            'download_url': f'/download/{session_id}/{output_filename}'
                        })
                        break  # Exit after processing merge
                    else:
                        # Individual file conversion
                        if output_format == 'csv':
                            output_filename = Path(filename).stem + '.csv'
                            temp_output_path = os.path.join(temp_dir, output_filename)
                            converter.convert_to_csv(temp_input_path, temp_output_path, 
                                                   delimiter=csv_delimiter, encoding=text_encoding)
                        else:
                            output_filename = Path(filename).stem + '.xlsx'
                            temp_output_path = os.path.join(temp_dir, output_filename)
                            converter.convert_to_excel(temp_input_path, temp_output_path, include_tables,
                                                      split_sections=split_sections, table_detection=table_detection)
                    
                    converted_files.append({
                        'original_name': filename,
                        'converted_name': output_filename,
                        'file_path': temp_output_path,
                        'download_url': f'/download/{output_filename}'
                    })
                    
                except Exception as e:
                    print(f"Error converting {filename}: {str(e)}")
                    continue
            else:
                return jsonify({'error': f'Invalid file type: {file.filename}'}), 400
        
        if not converted_files:
            return jsonify({'error': 'No files were successfully converted'}), 400
        
        # Generate a unique session ID for this conversion
        session_id = str(uuid.uuid4())
        
        # Store converted files info for download
        converted_files_storage[session_id] = {
            'files': converted_files,
            'temp_dir': temp_dir,
            'created_time': datetime.now().timestamp()
        }
        
        # Update download URLs with session ID
        for file_info in converted_files:
            file_info['download_url'] = f'/download/{session_id}/{file_info["converted_name"]}'
        
        return jsonify({
            'success': True,
            'session_id': session_id,
            'files': converted_files
        })
        
    except Exception as e:
        return jsonify({'error': f'Server error: {str(e)}'}), 500

@app.route('/download/<session_id>/<filename>')
def download_file(session_id, filename):
    try:
        # Get the session data
        session_data = converted_files_storage.get(session_id)
        if not session_data:
            return jsonify({'error': 'Session expired or invalid'}), 404
        
        converted_files = session_data['files']
        
        # Find the file in our converted files list
        file_info = next((f for f in converted_files if f['converted_name'] == filename), None)
        
        if not file_info or not os.path.exists(file_info['file_path']):
            return jsonify({'error': 'File not found'}), 404
        
        return send_file(
            file_info['file_path'],
            as_attachment=True,
            download_name=filename,
            mimetype='application/octet-stream'
        )
        
    except Exception as e:
        return jsonify({'error': f'Download error: {str(e)}'}), 500

@app.route('/download-all/<session_id>')
def download_all(session_id):
    try:
        # Get the session data
        session_data = converted_files_storage.get(session_id)
        if not session_data:
            return jsonify({'error': 'Session expired or invalid'}), 404
        
        converted_files = session_data['files']
        temp_dir = session_data['temp_dir']
        
        if not converted_files:
            return jsonify({'error': 'No files to download'}), 404
        
        # Create a zip file containing all converted files
        zip_filename = f"converted_files_{datetime.now().strftime('%Y%m%d_%H%M%S')}.zip"
        zip_path = os.path.join(temp_dir, zip_filename)
        
        with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
            for file_info in converted_files:
                if os.path.exists(file_info['file_path']):
                    zipf.write(file_info['file_path'], file_info['converted_name'])
        
        return send_file(
            zip_path,
            as_attachment=True,
            download_name=zip_filename,
            mimetype='application/zip'
        )
        
    except Exception as e:
        return jsonify({'error': f'Zip creation error: {str(e)}'}), 500

@app.teardown_appcontext
def cleanup(exc):
    """Clean up old temporary files (keep files for 1 hour)"""
    try:
        import time
        current_time = time.time()
        
        # Clean up old sessions (older than 1 hour)
        expired_sessions = []
        for session_id, session_data in converted_files_storage.items():
            if current_time - session_data.get('created_time', current_time) > 3600:  # 1 hour
                expired_sessions.append(session_id)
                temp_dir = session_data.get('temp_dir')
                if temp_dir and os.path.exists(temp_dir):
                    import shutil
                    shutil.rmtree(temp_dir, ignore_errors=True)
        
        # Remove expired sessions
        for session_id in expired_sessions:
            converted_files_storage.pop(session_id, None)
            
    except:
        pass

if __name__ == '__main__':
    # Create templates directory if it doesn't exist
    os.makedirs('templates', exist_ok=True)
    
    # Run the app
    app.run(debug=True, host='0.0.0.0', port=5000)