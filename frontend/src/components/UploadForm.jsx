import { useRef, useState } from 'react';
import { Upload, FileText, X, Loader2, AlertCircle, CheckCircle2 } from 'lucide-react';

const ALLOWED_EXTENSIONS = ['.pdf', '.docx'];
const MAX_SIZE_BYTES = 5 * 1024 * 1024;

export default function UploadForm({ onAnalyze, isLoading, errorMessage }) {
  const [selectedFile, setSelectedFile] = useState(null);
  const [localError, setLocalError] = useState('');
  const [isDragging, setIsDragging] = useState(false);
  const inputRef = useRef(null);

  const validateFile = (file) => {
    const lowerName = file.name.toLowerCase();
    const validExt = ALLOWED_EXTENSIONS.some((ext) => lowerName.endsWith(ext));
    if (!validExt) {
      return 'Unsupported file type. Please select a PDF (.pdf) or Word (.docx) file.';
    }
    if (file.size === 0) {
      return 'The selected file is empty. Please choose a valid resume.';
    }
    if (file.size > MAX_SIZE_BYTES) {
      return 'File is too large. Maximum allowed upload size is 5 MB.';
    }
    return '';
  };

  const applyFile = (file) => {
    if (!file) return;
    const validationError = validateFile(file);
    if (validationError) {
      setLocalError(validationError);
      setSelectedFile(null);
      if (inputRef.current) inputRef.current.value = '';
      return;
    }
    setLocalError('');
    setSelectedFile(file);
  };

  const handleFileChange = (event) => {
    applyFile(event.target.files?.[0]);
  };

  const handleDrop = (event) => {
    event.preventDefault();
    setIsDragging(false);
    applyFile(event.dataTransfer?.files?.[0]);
  };

  const handleRemove = () => {
    setSelectedFile(null);
    setLocalError('');
    if (inputRef.current) inputRef.current.value = '';
  };

  const handleSubmit = (event) => {
    event.preventDefault();
    if (!selectedFile) {
      setLocalError('Please select a PDF or DOCX resume before analyzing.');
      return;
    }
    onAnalyze(selectedFile);
  };

  const displayError = localError || errorMessage;

  return (
    <form className="card upload-card" onSubmit={handleSubmit}>
      <h2>Upload Your Resume</h2>
      <p className="muted">
        Drag and drop or select a <strong>PDF (.pdf)</strong> or <strong>Word (.docx)</strong> resume (max 5 MB).
      </p>

      <label
        className={`dropzone ${isDragging ? 'dropzone-active' : ''}`}
        htmlFor="resume-file-input"
        onDragOver={(e) => {
          e.preventDefault();
          setIsDragging(true);
        }}
        onDragLeave={() => setIsDragging(false)}
        onDrop={handleDrop}
      >
        <span className="dropzone-icon">
          <Upload size={26} />
        </span>
        <span className="dropzone-title">
          {isDragging ? 'Drop your resume here' : 'Click to browse or drag & drop'}
        </span>
        <span className="muted small-paragraph">Text-based PDF or DOCX • Up to 5 MB</span>
        <input
          ref={inputRef}
          id="resume-file-input"
          type="file"
          accept=".pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
          onChange={handleFileChange}
          hidden
        />
      </label>

      {selectedFile && (
        <div className="file-pill">
          <div className="file-pill-info">
            <FileText size={18} className="brand-icon" />
            <span><strong>{selectedFile.name}</strong></span>
            <span className="muted">({(selectedFile.size / 1024).toFixed(1)} KB)</span>
            <span className="ready-tag"><CheckCircle2 size={13} /> Ready</span>
          </div>
          <button
            type="button"
            className="icon-btn"
            onClick={handleRemove}
            aria-label="Remove uploaded file"
          >
            <X size={18} />
          </button>
        </div>
      )}

      {displayError && (
        <div className="alert error-alert" role="alert">
          <AlertCircle size={18} />
          <span>{displayError}</span>
        </div>
      )}

      <div className="upload-actions">
        <button type="submit" className="primary-btn" disabled={!selectedFile || isLoading}>
          {isLoading ? (
            <>
              <Loader2 size={18} className="spin" />
              Analyzing Resume with RAG &amp; Gemini...
            </>
          ) : (
            'Analyze Resume'
          )}
        </button>
      </div>
    </form>
  );
}
