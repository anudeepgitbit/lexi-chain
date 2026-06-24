import { useCallback } from 'react';
import { useDropzone } from 'react-dropzone';
import { HiOutlineCloudUpload, HiOutlineDocumentText, HiOutlineX } from 'react-icons/hi';

export default function FileUploader({ onFilesSelected, maxFiles = 3, disabled = false }) {
  const onDrop = useCallback(
    (acceptedFiles) => {
      if (acceptedFiles.length > 0) {
        onFilesSelected(acceptedFiles.slice(0, maxFiles));
      }
    },
    [onFilesSelected, maxFiles]
  );

  const { getRootProps, getInputProps, isDragActive, acceptedFiles } = useDropzone({
    onDrop,
    accept: { 'application/pdf': ['.pdf'] },
    maxFiles,
    maxSize: 20 * 1024 * 1024,
    disabled,
  });

  return (
    <div>
      <div
        {...getRootProps()}
        className={`relative border-2 border-dashed rounded-apple-lg p-12 text-center cursor-pointer transition-all duration-300
          ${isDragActive
            ? 'border-[#0071e3] bg-[#0071e3]/5 scale-[1.01]'
            : 'border-[#d2d2d7] hover:border-[#0071e3]/40 hover:bg-[#f5f5f7]'
          }
          ${disabled ? 'opacity-40 cursor-not-allowed' : ''}
        `}
      >
        <input {...getInputProps()} />
        <div className="w-14 h-14 mx-auto rounded-2xl bg-[#0071e3]/8 flex items-center justify-center mb-4">
          <HiOutlineCloudUpload className={`w-7 h-7 transition-colors ${isDragActive ? 'text-[#0071e3]' : 'text-[#86868b]'}`} />
        </div>
        {isDragActive ? (
          <p className="text-sm font-medium text-[#0071e3]">Drop files here</p>
        ) : (
          <>
            <p className="text-sm font-medium text-[#1d1d1f]">Drag & drop PDF files here</p>
            <p className="text-xs text-[#86868b] mt-1">
              or click to browse · max {maxFiles} files · 20 MB each
            </p>
          </>
        )}
      </div>

      {acceptedFiles.length > 0 && (
        <div className="mt-4 space-y-2">
          {acceptedFiles.map((file) => (
            <div key={file.path} className="flex items-center gap-3 text-sm bg-[#f5f5f7] p-3 rounded-apple">
              <div className="w-8 h-8 rounded-[8px] bg-[#ff3b30]/8 flex items-center justify-center shrink-0">
                <HiOutlineDocumentText className="w-4 h-4 text-[#ff3b30]" />
              </div>
              <div className="flex-1 min-w-0">
                <p className="text-xs font-medium text-[#1d1d1f] truncate">{file.name}</p>
                <p className="text-[10px] text-[#86868b]">{(file.size / 1024 / 1024).toFixed(2)} MB</p>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
