// frontend/src/UploadZone.tsx
import React, { useState } from 'react';
import { Upload, Loader2 } from 'lucide-react';
import { contractApi } from './api';

const MAX_FILE_SIZE_BYTES = 10 * 1024 * 1024; // 10MB

interface UploadZoneProps {
  onUploadSuccess: () => void;
}

export const UploadZone: React.FC<UploadZoneProps> = ({ onUploadSuccess }) => {
  const [isDragging, setIsDragging] = useState(false);
  const [isUploading, setIsUploading] = useState(false);
  const [uploadMessage, setUploadMessage] = useState('');

  const handleDrag = (e: React.DragEvent) => {
    e.preventDefault();
    if (e.type === "dragenter" || e.type === "dragover") {
      setIsDragging(true);
    } else if (e.type === "dragleave") {
      setIsDragging(false);
    }
  };

  const processFile = async (file: File) => {
    if (!file || !file.name.toLowerCase().endsWith('.pdf')) {
      alert('Please upload a valid PDF document.');
      return;
    }
    if (file.size > MAX_FILE_SIZE_BYTES) {
      alert('File exceeds the 10MB size limit.');
      return;
    }

    try {
      setIsUploading(true);
      setUploadMessage('Uploading document securely...');
      await contractApi.uploadContract(file);
      setUploadMessage('Upload successful! Ingestion engine running...');
      setTimeout(() => {
        setUploadMessage('');
        setIsUploading(false);
        onUploadSuccess(); // Trigger list refresh on the parent screen
      }, 2000);
    } catch (error) {
      console.error(error);
      alert('Failed to upload contract.');
      setIsUploading(false);
      setUploadMessage('');
    }
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(false);
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      processFile(e.dataTransfer.files[0]);
    }
  };

  const handleFileInput = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      processFile(e.target.files[0]);
      e.target.value = '';
    }
  };

  return (
    <div 
      className={`border-2 border-dashed rounded-xl p-8 text-center transition-all duration-200 ${
        isDragging ? 'border-blue-500 bg-blue-50/50' : 'border-gray-300 bg-white hover:border-blue-400'
      }`}
      onDragEnter={handleDrag}
      onDragOver={handleDrag}
      onDragLeave={handleDrag}
      onDrop={handleDrop}
    >
      <input 
        type="file" 
        id="file-upload" 
        className="hidden" 
        accept=".pdf" 
        onChange={handleFileInput}
        disabled={isUploading}
      />
      
      <label htmlFor="file-upload" className="cursor-pointer flex flex-col items-center justify-center">
        {isUploading ? (
          <>
            <Loader2 className="h-12 w-12 text-blue-500 animate-spin mb-4" />
            <p className="text-sm font-medium text-gray-700">{uploadMessage}</p>
          </>
        ) : (
          <>
            <Upload className="h-12 w-12 text-gray-400 mb-4" />
            <p className="text-base font-semibold text-gray-700 mb-1">
              Drag & drop your contract PDF here, or <span className="text-blue-600 hover:underline">browse</span>
            </p>
            <p className="text-xs text-gray-500">Only PDF formats up to 10MB accepted</p>
          </>
        )}
      </label>
    </div>
  );
};