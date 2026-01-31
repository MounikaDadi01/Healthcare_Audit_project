import { useState, useCallback } from 'react';
import { Upload, FileText, Loader2 } from 'lucide-react';

interface Props {
  onUpload: (file: File) => Promise<void>;
}

export default function FileUpload({ onUpload }: Props) {
  const [dragging, setDragging] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleFile = useCallback(async (file: File) => {
    if (!file.name.toLowerCase().endsWith('.pdf')) {
      setError('Please upload a PDF file');
      return;
    }
    setError(null);
    setUploading(true);
    try {
      await onUpload(file);
    } catch (e: any) {
      setError(e.message || 'Upload failed');
    } finally {
      setUploading(false);
    }
  }, [onUpload]);

  return (
    <div
      className={`border-2 border-dashed rounded-xl p-12 text-center transition-colors ${
        dragging ? 'border-indigo-500 bg-indigo-50' : 'border-gray-300 bg-white'
      }`}
      onDragOver={(e) => { e.preventDefault(); setDragging(true); }}
      onDragLeave={() => setDragging(false)}
      onDrop={(e) => {
        e.preventDefault();
        setDragging(false);
        const file = e.dataTransfer.files[0];
        if (file) handleFile(file);
      }}
    >
      {uploading ? (
        <div className="flex flex-col items-center gap-3">
          <Loader2 size={48} className="text-indigo-500 animate-spin" />
          <p className="text-gray-600">Parsing audit questions...</p>
        </div>
      ) : (
        <div className="flex flex-col items-center gap-3">
          <div className="w-16 h-16 bg-indigo-100 rounded-full flex items-center justify-center">
            <Upload size={28} className="text-indigo-600" />
          </div>
          <div>
            <p className="text-lg font-medium text-gray-800">
              Drop your audit questions PDF here
            </p>
            <p className="text-sm text-gray-500 mt-1">or click to browse</p>
          </div>
          <label className="mt-2 px-4 py-2 bg-indigo-600 text-white rounded-lg cursor-pointer hover:bg-indigo-700 transition-colors text-sm">
            <FileText size={16} className="inline mr-1" />
            Select PDF
            <input
              type="file"
              accept=".pdf"
              className="hidden"
              onChange={(e) => {
                const file = e.target.files?.[0];
                if (file) handleFile(file);
              }}
            />
          </label>
        </div>
      )}
      {error && <p className="mt-4 text-red-600 text-sm">{error}</p>}
    </div>
  );
}
