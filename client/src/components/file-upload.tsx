import { useState, useCallback } from "react";
import { Card, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Upload, CloudUpload, FileText, FileCode, X } from "lucide-react";

interface FileUploadProps {
  title: string;
  description: string;
  acceptedTypes: string[];
  file: File | null;
  onFileChange: (file: File | null) => void;
  accept: string;
}

export function FileUpload({ title, description, acceptedTypes = [], file, onFileChange, accept }: FileUploadProps) {
  const [dragOver, setDragOver] = useState(false);

  const handleDragOver = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    setDragOver(true);
  }, []);

  const handleDragLeave = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    setDragOver(false);
  }, []);

  const handleDrop = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    setDragOver(false);
    
    const files = e.dataTransfer.files;
    if (files.length > 0) {
      onFileChange(files[0]);
    }
  }, [onFileChange]);

  const handleFileSelect = useCallback((e: React.ChangeEvent<HTMLInputElement>) => {
    const files = e.target.files;
    if (files && files.length > 0) {
      onFileChange(files[0]);
    }
  }, [onFileChange]);

  const handleClick = () => {
    const input = document.createElement('input');
    input.type = 'file';
    input.accept = accept;
    input.onchange = handleFileSelect;
    input.click();
  };

  const formatFileSize = (bytes: number) => {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
  };

  const getFileIcon = (fileName: string) => {
    if (fileName.toLowerCase().endsWith('.pdf')) return <FileText className="text-red-600" />;
    if (fileName.toLowerCase().endsWith('.docx')) return <FileText className="text-blue-600" />;
    if (fileName.toLowerCase().endsWith('.json')) return <FileCode className="text-green-600" />;
    return <FileText className="text-gray-600" />;
  };

  return (
    <Card className="bg-white shadow-lg border border-slate-200">
      <CardContent className="p-6">
        <h2 className="text-lg font-semibold text-slate-900 mb-4 flex items-center">
          <Upload className="text-primary mr-2" />
          {title}
        </h2>
        
        {!file ? (
          <div
            className={`upload-zone border-2 border-dashed rounded-lg p-8 text-center cursor-pointer transition-all duration-300 ${
              dragOver 
                ? 'border-primary bg-blue-50' 
                : 'border-slate-300 bg-slate-50 hover:bg-slate-100'
            }`}
            onDragOver={handleDragOver}
            onDragLeave={handleDragLeave}
            onDrop={handleDrop}
            onClick={handleClick}
          >
            <div className="flex flex-col items-center space-y-4">
              <CloudUpload className="text-4xl text-slate-400" />
              <div>
                <p className="text-lg font-medium text-slate-700">{description}</p>
                <p className="text-sm text-slate-500 mt-1">or click to browse</p>
              </div>
              <div className="flex flex-wrap justify-center gap-2 mt-4">
                {acceptedTypes.map((type) => (
                  <span
                    key={type}
                    className={`px-3 py-1 rounded-full text-xs font-medium ${
                      type === 'PDF' || type === 'DOCX' 
                        ? 'bg-blue-100 text-blue-800' 
                        : 'bg-green-100 text-green-800'
                    }`}
                  >
                    {type}
                  </span>
                ))}
              </div>
            </div>
          </div>
        ) : (
          <div className="mt-4">
            <div className="flex items-center justify-between p-3 bg-emerald-50 border border-emerald-200 rounded-lg">
              <div className="flex items-center space-x-3">
                {getFileIcon(file.name)}
                <div>
                  <p className="text-sm font-medium text-slate-900">{file.name}</p>
                  <p className="text-xs text-slate-500">{formatFileSize(file.size)}</p>
                </div>
              </div>
              <Button
                variant="ghost"
                size="sm"
                onClick={() => onFileChange(null)}
                className="text-slate-400 hover:text-slate-600 transition-colors"
                title="Remove"
              >
                <X className="h-4 w-4" />
              </Button>
            </div>
          </div>
        )}
      </CardContent>
    </Card>
  );
}
