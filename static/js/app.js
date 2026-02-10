class DocumentProcessor {
    constructor() {
        this.uploadedFiles = [];
        this.currentFileIndex = 0;
        this.documentPreviews = {};
        this.conversionOptions = {};
        this.convertedFiles = [];
        
        this.initializeEventListeners();
    }

    initializeEventListeners() {
        const uploadZone = document.getElementById('uploadZone');
        const fileInput = document.getElementById('fileInput');

        // Upload zone events
        uploadZone.addEventListener('click', () => fileInput.click());
        
        uploadZone.addEventListener('dragover', (e) => {
            e.preventDefault();
            uploadZone.classList.add('dragover');
        });

        uploadZone.addEventListener('dragleave', () => {
            uploadZone.classList.remove('dragover');
        });

        uploadZone.addEventListener('drop', (e) => {
            e.preventDefault();
            uploadZone.classList.remove('dragover');
            this.handleFiles(e.dataTransfer.files);
        });

        fileInput.addEventListener('change', (e) => {
            this.handleFiles(e.target.files);
        });

        // Page navigation
        document.getElementById('prevPage').addEventListener('click', () => this.navigatePage(-1));
        document.getElementById('nextPage').addEventListener('click', () => this.navigatePage(1));

        // Convert button
        document.getElementById('convertBtn').addEventListener('click', () => this.convertDocuments());

        // Reset button
        document.getElementById('resetBtn').addEventListener('click', () => this.resetApplication());

        // Download all button
        document.getElementById('downloadAllBtn').addEventListener('click', () => this.downloadAllFiles());
    }

    async handleFiles(files) {
        const validFiles = Array.from(files).filter(file => this.validateFile(file));
        
        if (validFiles.length > 0) {
            this.uploadedFiles = [...this.uploadedFiles, ...validFiles];
            this.updateFileList();
            
            // Generate preview for each file
            for (let i = 0; i < validFiles.length; i++) {
                await this.generatePreview(validFiles[i], this.uploadedFiles.length - validFiles.length + i);
            }
            
            this.updateConversionStats();
            this.showProcessingOptions();
        }
    }

    validateFile(file) {
        const validTypes = ['.docx', '.doc'];
        const maxSize = 10 * 1024 * 1024; // 10MB
        
        if (!validTypes.some(type => file.name.toLowerCase().endsWith(type))) {
            this.showNotification('Invalid file type', `${file.name} is not a valid Word document`, 'error');
            return false;
        }
        
        if (file.size > maxSize) {
            this.showNotification('File too large', `${file.name} exceeds the 10MB size limit`, 'error');
            return false;
        }
        
        return true;
    }

    updateFileList() {
        const fileList = document.getElementById('fileList');
        
        if (this.uploadedFiles.length === 0) {
            fileList.innerHTML = '';
            return;
        }
        
        fileList.innerHTML = this.uploadedFiles.map((file, index) => `
            <div class="file-item" data-index="${index}">
                <div class="file-info">
                    <div class="file-icon">📄</div>
                    <div class="file-details">
                        <div class="file-name">${file.name}</div>
                        <div class="file-meta">${this.formatFileSize(file.size)}</div>
                    </div>
                </div>
                <button class="btn btn-ghost" onclick="documentProcessor.removeFile(${index})">
                    Remove
                </button>
            </div>
        `).join('');
    }

    async generatePreview(file, index) {
        try {
            const formData = new FormData();
            formData.append('file', file);
            
            // Save file temporarily
            const response = await fetch('/upload-temp', {
                method: 'POST',
                body: formData
            });
            
            if (response.ok) {
                const { temp_path } = await response.json();
                
                // Get preview data
                const previewResponse = await fetch(`/preview/${encodeURIComponent(file.name)}`);
                const previewData = await previewResponse.json();
                
                if (previewData.success) {
                    this.documentPreviews[index] = previewData.metadata;
                    
                    if (index === this.currentFileIndex) {
                        this.displayPreview(index);
                    }
                }
            }
        } catch (error) {
            console.error('Error generating preview:', error);
        }
    }

    displayPreview(fileIndex) {
        const preview = this.documentPreviews[fileIndex];
        if (!preview) return;
        
        const previewPanel = document.getElementById('previewPanel');
        const previewContent = document.getElementById('previewContent');
        
        previewPanel.style.display = 'block';
        
        // Build preview HTML
        let previewHTML = '<div class="preview-sections">';
        
        // Add sections
        if (preview.sections && preview.sections.length > 0) {
            preview.sections.forEach((section, i) => {
                previewHTML += `
                    <div class="content-section">
                        <div class="section-title">${section.title}</div>
                        <div class="content-paragraphs">
                            ${section.paragraphs.slice(0, 3).map(p => 
                                `<p class="text-sm text-secondary">${p.text}</p>`
                            ).join('')}
                            ${section.paragraphs.length > 3 ? 
                                `<p class="text-xs text-tertiary">... and ${section.paragraphs.length - 3} more paragraphs</p>` : ''}
                        </div>
                    </div>
                `;
            });
        } else {
            // Show paragraphs if no sections
            const paragraphs = preview.paragraphs.slice(0, 5);
            previewHTML += paragraphs.map(p => 
                `<div class="content-section">
                    <p class="text-sm text-secondary">${p.text}</p>
                </div>`
            ).join('');
        }
        
        // Add tables
        if (preview.tables_data && preview.tables_data.length > 0) {
            previewHTML += '<div class="content-section">';
            previewHTML += '<div class="section-title">Detected Tables</div>';
            
            preview.tables_data.forEach((table, i) => {
                previewHTML += `
                    <div class="table-preview">
                        <table>
                            <thead>
                                <tr>
                                    ${table.data[0]?.map((header, j) => 
                                        `<th>Column ${j + 1}</th>`
                                    ).join('') || '<th>Column 1</th>'}
                                </tr>
                            </thead>
                            <tbody>
                                ${table.data.slice(0, 3).map(row => 
                                    `<tr>
                                        ${row.map(cell => 
                                            `<td class="text-xs">${cell || '—'}</td>`
                                        ).join('')}
                                    </tr>`
                                ).join('')}
                                ${table.rows > 3 ? 
                                    `<tr><td colspan="${table.cols || 1}" class="text-xs text-tertiary text-center">
                                        ... and ${table.rows - 3} more rows
                                    </td></tr>` : ''}
                            </tbody>
                        </table>
                    </div>
                `;
            });
            
            previewHTML += '</div>';
        }
        
        previewHTML += '</div>';
        previewContent.innerHTML = previewHTML;
        
        // Update page indicator
        document.getElementById('pageIndicator').textContent = 
            `Document ${fileIndex + 1} of ${this.uploadedFiles.length}`;
    }

    navigatePage(direction) {
        const newIndex = this.currentFileIndex + direction;
        
        if (newIndex >= 0 && newIndex < this.uploadedFiles.length) {
            this.currentFileIndex = newIndex;
            this.displayPreview(newIndex);
        }
    }

    updateConversionStats() {
        const statsContainer = document.getElementById('conversionStats');
        
        if (this.uploadedFiles.length === 0) {
            statsContainer.innerHTML = '';
            return;
        }
        
        // Calculate totals
        let totalParagraphs = 0;
        let totalTables = 0;
        let totalWords = 0;
        let estimatedTime = 0;
        
        Object.values(this.documentPreviews).forEach(preview => {
            totalParagraphs += preview.total_paragraphs || 0;
            totalTables += preview.total_tables || 0;
            totalWords += preview.document_stats?.word_count || 0;
            estimatedTime += preview.document_stats?.estimated_conversion_time || 0;
        });
        
        statsContainer.innerHTML = `
            <div class="stat-card">
                <div class="stat-value">${this.uploadedFiles.length}</div>
                <div class="stat-label">Documents</div>
            </div>
            <div class="stat-card">
                <div class="stat-value">${totalTables}</div>
                <div class="stat-label">Tables</div>
            </div>
            <div class="stat-card">
                <div class="stat-value">${Math.round(totalWords / 1000)}k</div>
                <div class="stat-label">Words</div>
            </div>
            <div class="stat-card">
                <div class="stat-value">${Math.round(estimatedTime)}s</div>
                <div class="stat-label">Est. Time</div>
            </div>
        `;
    }

    showProcessingOptions() {
        if (this.uploadedFiles.length > 0) {
            document.getElementById('processingOptions').style.display = 'block';
        }
    }

    async convertDocuments() {
        if (this.uploadedFiles.length === 0) return;
        
        // Collect conversion options
        this.conversionOptions = {
            format: document.querySelector('input[name="format"]:checked').value,
            tableDetection: document.querySelector('input[name="tableDetection"]:checked').value,
            csvDelimiter: document.getElementById('csvDelimiter').value,
            textEncoding: document.getElementById('textEncoding').value,
            mergeDocuments: document.getElementById('mergeDocuments').checked,
            splitSections: document.getElementById('splitSections').checked,
            includeTables: document.getElementById('includeTables').checked
        };
        
        // Show progress
        this.showProgress();
        
        try {
            const formData = new FormData();
            
            // Add files
            this.uploadedFiles.forEach(file => {
                formData.append('files', file);
            });
            
            // Add options
            Object.keys(this.conversionOptions).forEach(key => {
                formData.append(key, this.conversionOptions[key]);
            });
            
            const response = await fetch('/convert', {
                method: 'POST',
                body: formData
            });
            
            const result = await response.json();
            
            if (result.success) {
                this.convertedFiles = result.files;
                this.showResults();
                this.updateProgress(100, 'Conversion complete!');
                this.showNotification('Success', `Converted ${result.files.length} files successfully`, 'success');
            } else {
                throw new Error(result.error || 'Conversion failed');
            }
            
        } catch (error) {
            this.hideProgress();
            this.showNotification('Error', error.message, 'error');
        }
    }

    showProgress() {
        document.getElementById('progressContainer').style.display = 'block';
        this.updateProgress(0, 'Starting conversion...');
    }

    updateProgress(percent, text) {
        document.getElementById('progressFill').style.width = `${percent}%`;
        document.getElementById('progressText').textContent = text;
    }

    hideProgress() {
        document.getElementById('progressContainer').style.display = 'none';
    }

    showResults() {
        document.getElementById('resultsPanel').style.display = 'block';
        document.getElementById('downloadAllBtn').style.display = 'block';
        
        const downloadList = document.getElementById('downloadList');
        
        downloadList.innerHTML = this.convertedFiles.map(file => `
            <div class="download-item">
                <div class="download-info">
                    <div class="file-icon">📊</div>
                    <div>
                        <div class="font-semibold">${file.original_name}</div>
                        <div class="text-xs text-secondary">→ ${file.converted_name}</div>
                    </div>
                </div>
                <a href="${file.download_url}" class="btn btn-primary" download>
                    Download
                </a>
            </div>
        `).join('');
    }

    downloadAllFiles() {
        if (this.convertedFiles.length === 0) return;
        
        // Download first file (implement zip download if needed)
        window.open(this.convertedFiles[0].download_url, '_blank');
    }

    removeFile(index) {
        this.uploadedFiles.splice(index, 1);
        delete this.documentPreviews[index];
        
        // Adjust indices
        const newPreviews = {};
        Object.keys(this.documentPreviews).forEach(key => {
            const newKey = parseInt(key) > index ? parseInt(key) - 1 : key;
            newPreviews[newKey] = this.documentPreviews[key];
        });
        this.documentPreviews = newPreviews;
        
        if (this.currentFileIndex >= this.uploadedFiles.length) {
            this.currentFileIndex = Math.max(0, this.uploadedFiles.length - 1);
        }
        
        this.updateFileList();
        this.updateConversionStats();
        
        if (this.uploadedFiles.length === 0) {
            document.getElementById('previewPanel').style.display = 'none';
            document.getElementById('processingOptions').style.display = 'none';
        } else {
            this.displayPreview(this.currentFileIndex);
        }
    }

    resetApplication() {
        this.uploadedFiles = [];
        this.currentFileIndex = 0;
        this.documentPreviews = {};
        this.convertedFiles = [];
        
        document.getElementById('fileInput').value = '';
        document.getElementById('fileList').innerHTML = '';
        document.getElementById('previewPanel').style.display = 'none';
        document.getElementById('processingOptions').style.display = 'none';
        document.getElementById('resultsPanel').style.display = 'none';
        document.getElementById('downloadAllBtn').style.display = 'none';
        document.getElementById('conversionStats').innerHTML = '';
        this.hideProgress();
    }

    formatFileSize(bytes) {
        if (bytes === 0) return '0 Bytes';
        const k = 1024;
        const sizes = ['Bytes', 'KB', 'MB', 'GB'];
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        return Math.round(bytes / Math.pow(k, i) * 100) / 100 + ' ' + sizes[i];
    }

    showNotification(title, message, type = 'success') {
        const notification = document.getElementById('notification');
        const notificationTitle = document.getElementById('notificationTitle');
        const notificationMessage = document.getElementById('notificationMessage');
        
        notification.className = `notification ${type}`;
        notificationTitle.textContent = title;
        notificationMessage.textContent = message;
        
        notification.classList.add('show');
        
        setTimeout(() => {
            notification.classList.remove('show');
        }, 5000);
    }
}

// Initialize application
const documentProcessor = new DocumentProcessor();

// Global functions
function hideNotification() {
    document.getElementById('notification').classList.remove('show');
}