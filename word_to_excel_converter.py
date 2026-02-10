import argparse
import sys
import os
from pathlib import Path
from docx import Document
import pandas as pd


class WordToExcelConverter:
    def __init__(self):
        self.supported_formats = ['.docx', '.doc']
    
    def extract_document_metadata(self, file_path):
        """Extract metadata and content analysis from Word document"""
        try:
            doc = Document(file_path)
            
            content_analysis = {
                'total_paragraphs': len(doc.paragraphs),
                'total_tables': len(doc.tables),
                'total_pages': 0,  # Estimated
                'has_headers': False,
                'has_footers': False,
                'sections': [],
                'tables_data': [],
                'paragraphs': [],
                'document_stats': {
                    'character_count': 0,
                    'word_count': 0,
                    'estimated_conversion_time': 0,
                    'estimated_file_size': 0
                }
            }
            
            # Analyze paragraphs
            for i, paragraph in enumerate(doc.paragraphs):
                text = paragraph.text.strip()
                if text:
                    content_analysis['paragraphs'].append({
                        'index': i,
                        'text': text,
                        'style': paragraph.style.name if paragraph.style else 'Normal',
                        'is_heading': paragraph.style.name.startswith('Heading') if paragraph.style else False
                    })
                    content_analysis['document_stats']['character_count'] += len(text)
                    content_analysis['document_stats']['word_count'] += len(text.split())
            
            # Analyze tables
            for i, table in enumerate(doc.tables):
                table_data = {
                    'index': i,
                    'rows': len(table.rows),
                    'cols': len(table.columns) if len(table.rows) > 0 else 0,
                    'data': []
                }
                
                for row in table.rows:
                    row_data = []
                    for cell in row.cells:
                        row_data.append(cell.text.strip())
                    table_data['data'].append(row_data)
                
                content_analysis['tables_data'].append(table_data)
            
            # Estimate pages (rough calculation based on content)
            avg_words_per_page = 250
            content_analysis['total_pages'] = max(1, content_analysis['document_stats']['word_count'] // avg_words_per_page + 1)
            
            # Estimate conversion time (based on complexity)
            base_time = 2  # seconds
            time_per_paragraph = 0.01
            time_per_table_row = 0.02
            
            content_analysis['document_stats']['estimated_conversion_time'] = (
                base_time + 
                (content_analysis['total_paragraphs'] * time_per_paragraph) +
                sum(t['rows'] for t in content_analysis['tables_data']) * time_per_table_row
            )
            
            # Estimate output file size
            content_chars = sum(len(p['text']) for p in content_analysis['paragraphs'])
            table_chars = sum(len(cell) for table in content_analysis['tables_data'] for row in table['data'] for cell in row)
            
            content_analysis['document_stats']['estimated_file_size'] = {
                'csv_kb': round((content_chars + table_chars) * 0.001, 1),
                'excel_kb': round((content_chars + table_chars) * 0.002, 1)
            }
            
            # Detect sections (headings create natural sections)
            current_section = None
            for para in content_analysis['paragraphs']:
                if para['is_heading']:
                    if current_section:
                        content_analysis['sections'].append(current_section)
                    current_section = {
                        'title': para['text'],
                        'start_index': para['index'],
                        'paragraphs': [],
                        'tables': []
                    }
                elif current_section:
                    current_section['paragraphs'].append(para)
            
            if current_section:
                content_analysis['sections'].append(current_section)
            
            return content_analysis
            
        except Exception as e:
            raise Exception(f"Error analyzing document: {str(e)}")
    
    def read_word_document(self, file_path):
        """Read content from Word document"""
        try:
            if file_path.endswith('.docx'):
                doc = Document(file_path)
                content = []
                
                for paragraph in doc.paragraphs:
                    if paragraph.text.strip():
                        content.append(paragraph.text.strip())
                
                for table in doc.tables:
                    table_data = []
                    for row in table.rows:
                        row_data = []
                        for cell in row.cells:
                            row_data.append(cell.text.strip())
                        table_data.append(row_data)
                    content.extend(table_data)
                
                return content
            else:
                raise ValueError("Old .doc format not supported in this version. Please convert to .docx first.")
                
        except Exception as e:
            raise Exception(f"Error reading Word document: {str(e)}")
    
    def convert_to_csv(self, word_file_path, output_csv_path=None, delimiter=',', encoding='utf-8'):
        """Convert Word document to CSV with custom options"""
        try:
            content = self.read_word_document(word_file_path)
            
            if not output_csv_path:
                output_csv_path = Path(word_file_path).stem + '.csv'
            
            df = pd.DataFrame({'Content': content})
            df.to_csv(output_csv_path, index=False, sep=delimiter, encoding=encoding)
            
            return output_csv_path
            
        except Exception as e:
            raise Exception(f"Error converting to CSV: {str(e)}")
    
    def convert_to_excel(self, word_file_path, output_excel_path=None, include_tables=True, 
                        split_sections=False, table_detection='auto'):
        """Convert Word document to Excel with advanced options"""
        try:
            if not output_excel_path:
                output_excel_path = Path(word_file_path).stem + '.xlsx'
            
            doc = Document(word_file_path)
            
            with pd.ExcelWriter(output_excel_path, engine='openpyxl') as writer:
                if split_sections:
                    # Split by sections
                    sections = self._detect_sections(doc)
                    for i, section in enumerate(sections):
                        sheet_name = f'Section_{i+1}'[:31]  # Excel sheet name limit
                        df_section = pd.DataFrame({'Content': section})
                        df_section.to_excel(writer, sheet_name=sheet_name, index=False)
                else:
                    # Regular content
                    content = self.read_word_document(word_file_path)
                    df_paragraphs = pd.DataFrame({'Content': content})
                    df_paragraphs.to_excel(writer, sheet_name='Content', index=False)
                
                # Handle tables
                if include_tables:
                    self._process_tables(doc, writer, table_detection)
            
            return output_excel_path
            
        except Exception as e:
            raise Exception(f"Error converting to Excel: {str(e)}")
    
    def _detect_sections(self, doc):
        """Detect sections in document based on headings"""
        sections = []
        current_section = []
        
        for paragraph in doc.paragraphs:
            text = paragraph.text.strip()
            if not text:
                continue
                
            is_heading = paragraph.style and paragraph.style.name.startswith('Heading')
            
            if is_heading and current_section:
                # Start new section
                sections.append(current_section)
                current_section = [text]
            else:
                current_section.append(text)
        
        # Add last section
        if current_section:
            sections.append(current_section)
        
        return sections if sections else [self.read_word_document(doc._part.package.filename)]
    
    def _process_tables(self, doc, writer, table_detection='auto'):
        """Process tables based on detection method"""
        table_count = 0
        
        if table_detection == 'auto':
            # Auto-detect tables (all tables in document)
            tables = doc.tables
        else:
            # Manual detection (user would specify which tables to include)
            # For now, include all tables
            tables = doc.tables
        
        for table in tables:
            table_count += 1
            table_data = []
            
            for row in table.rows:
                row_data = []
                for cell in row.cells:
                    row_data.append(cell.text.strip())
                table_data.append(row_data)
            
            if table_data:
                df_table = pd.DataFrame(table_data)
                sheet_name = f'Table_{table_count}' if table_count > 0 else 'Table'
                
                # Truncate sheet name if too long
                if len(sheet_name) > 31:
                    sheet_name = sheet_name[:28] + '...'
                
                df_table.to_excel(writer, sheet_name=sheet_name, index=False, header=False)
    
    def merge_documents_to_excel(self, word_file_paths, output_excel_path=None):
        """Merge multiple Word documents into a single Excel workbook"""
        try:
            if not output_excel_path:
                output_excel_path = 'merged_document.xlsx'
            
            with pd.ExcelWriter(output_excel_path, engine='openpyxl') as writer:
                for i, word_file_path in enumerate(word_file_paths):
                    file_name = Path(word_file_path).stem
                    content = self.read_word_document(word_file_path)
                    
                    # Sanitize sheet name
                    sheet_name = file_name.replace(' ', '_').replace('[', '(').replace(']', ')')
                    if len(sheet_name) > 31:
                        sheet_name = sheet_name[:28] + '...'
                    
                    df_content = pd.DataFrame({'Content': content})
                    df_content.to_excel(writer, sheet_name=sheet_name, index=False)
                    
                    # Add tables from this document
                    doc = Document(word_file_path)
                    for j, table in enumerate(doc.tables):
                        table_data = []
                        for row in table.rows:
                            row_data = []
                            for cell in row.cells:
                                row_data.append(cell.text.strip())
                            table_data.append(row_data)
                        
                        if table_data:
                            df_table = pd.DataFrame(table_data)
                            table_sheet_name = f'{sheet_name}_Table_{j+1}'[:31]
                            df_table.to_excel(writer, sheet_name=table_sheet_name, 
                                            index=False, header=False)
            
            return output_excel_path
            
        except Exception as e:
            raise Exception(f"Error merging documents: {str(e)}")
    
    def batch_convert(self, input_dir, output_dir=None, format='excel'):
        """Convert multiple Word files in a directory"""
        input_path = Path(input_dir)
        if not input_path.exists():
            raise ValueError(f"Input directory does not exist: {input_dir}")
        
        if not output_dir:
            output_dir = input_path
        
        output_path = Path(output_dir)
        output_path.mkdir(exist_ok=True)
        
        word_files = []
        for ext in self.supported_formats:
            word_files.extend(input_path.glob(f'*{ext}'))
        
        if not word_files:
            raise ValueError(f"No Word files found in {input_dir}")
        
        converted_files = []
        
        for word_file in word_files:
            try:
                if format.lower() == 'csv':
                    output_file = output_path / (word_file.stem + '.csv')
                    self.convert_to_csv(str(word_file), str(output_file))
                else:
                    output_file = output_path / (word_file.stem + '.xlsx')
                    self.convert_to_excel(str(word_file), str(output_file))
                
                converted_files.append(str(output_file))
                print(f"Converted: {word_file.name} -> {output_file.name}")
                
            except Exception as e:
                print(f"Failed to convert {word_file.name}: {str(e)}")
        
        return converted_files


def main():
    parser = argparse.ArgumentParser(description='Convert Word documents to CSV or Excel format')
    parser.add_argument('input', help='Input Word file or directory containing Word files')
    parser.add_argument('-o', '--output', help='Output file or directory')
    parser.add_argument('-f', '--format', choices=['csv', 'excel'], default='excel', 
                       help='Output format (default: excel)')
    parser.add_argument('-b', '--batch', action='store_true', 
                       help='Convert all Word files in input directory')
    parser.add_argument('--no-tables', action='store_true', 
                       help='Exclude tables when converting to Excel')
    
    args = parser.parse_args()
    
    converter = WordToExcelConverter()
    
    try:
        if args.batch:
            if not Path(args.input).is_dir():
                print("Error: Batch mode requires a directory as input")
                sys.exit(1)
            
            converted_files = converter.batch_convert(
                args.input, 
                args.output, 
                args.format
            )
            print(f"\nSuccessfully converted {len(converted_files)} files")
            
        else:
            if not Path(args.input).exists():
                print(f"Error: Input file does not exist: {args.input}")
                sys.exit(1)
            
            if args.format == 'csv':
                output_file = converter.convert_to_csv(args.input, args.output)
            else:
                output_file = converter.convert_to_excel(
                    args.input, 
                    args.output, 
                    not args.no_tables
                )
            
            print(f"Successfully converted to: {output_file}")
            
    except Exception as e:
        print(f"Error: {str(e)}")
        sys.exit(1)


if __name__ == "__main__":
    main()