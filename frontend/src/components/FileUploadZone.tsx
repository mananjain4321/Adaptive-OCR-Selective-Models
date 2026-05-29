import React, { useState, useRef } from 'react';
import { motion } from 'framer-motion';
import { FileUploadAnimation, CardAnimation } from '../animations';
import { uploadFile } from '../services/api';
import { useAppStore } from '../store/appStore';
import toast from 'react-hot-toast';

export const FileUploadZone: React.FC = () => {
  const [isDragging, setIsDragging] = useState(false);
  const [isUploading, setIsUploading] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const addJob = useAppStore((state) => state.addJob);

  const handleDragOver = (e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(true);
  };

  const handleDragLeave = () => {
    setIsDragging(false);
  };

  const handleDrop = async (e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(false);
    
    const files = e.dataTransfer.files;
    if (files.length > 0) {
      await handleFileUpload(files[0]);
    }
  };

  const handleFileUpload = async (file: File) => {
    try {
      setIsUploading(true);
      const response = await uploadFile(file);
      
      if (response.status === 'success') {
        addJob({
          id: response.job_id,
          fileName: response.file_name,
          fileSize: Number(response.file_size || 0),
          fileUrl: String(response.file_url || ''),
          totalPages: Number(response.total_pages || 0),
          uploadedAt: response.upload_time,
          language: response.language || 'en',
          selectedEngine: null,
          extractionStatus: 'idle',
          extractionProgress: 0,
          extractedText: '',
          confidence: 0,
        });
        toast.success('File uploaded successfully');
      }
    } catch (error) {
      console.error('Upload failed:', error);
      toast.error('Upload failed');
    } finally {
      setIsUploading(false);
    }
  };

  return (
    <CardAnimation>
      <motion.div
        className={`relative p-12 rounded-lg border-2 border-dashed transition-colors ${
          isDragging
            ? 'border-sky-400 bg-slate-900/80'
            : 'border-slate-700 bg-slate-900/60 hover:border-slate-500'
        }`}
        onDragOver={handleDragOver}
        onDragLeave={handleDragLeave}
        onDrop={handleDrop}
      >
        <input
          ref={fileInputRef}
          type="file"
          accept=".pdf,.png,.jpg,.jpeg,.tiff,.bmp,.webp"
          onChange={(e) => e.target.files && handleFileUpload(e.target.files[0])}
          className="hidden"
        />

        <div className="text-center">
          {isUploading ? (
            <FileUploadAnimation />
          ) : (
            <svg
              className="w-16 h-16 mx-auto text-slate-500 mb-4"
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"
              />
            </svg>
          )}

          <h3 className="text-lg font-semibold text-slate-100 mb-2">
            Drag and drop your PDF or image here
          </h3>
          <p className="text-sm text-slate-400 mb-4">
            or click to browse from your computer
          </p>

          <button
            onClick={() => fileInputRef.current?.click()}
            disabled={isUploading}
            className="px-6 py-2 bg-sky-500 text-slate-950 rounded-lg hover:bg-sky-400 disabled:opacity-50"
          >
            {isUploading ? 'Uploading...' : 'Select File'}
          </button>

          <p className="text-xs text-slate-500 mt-4">
            Supported: PDF, PNG, JPG, JPEG, TIFF, BMP, WEBP (Max 500MB)
          </p>
        </div>
      </motion.div>
    </CardAnimation>
  );
};
