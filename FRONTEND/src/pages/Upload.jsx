import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useDocuments } from '../context/DocumentContext';
import Navbar from '../components/Navbar';
import FileUploader from '../components/FileUploader';
import Spinner from '../components/Spinner';
import toast from 'react-hot-toast';
import { HiOutlineCloudUpload, HiOutlineDocumentText, HiOutlineLightningBolt, HiOutlineShieldCheck, HiOutlineChatAlt2 } from 'react-icons/hi';

const steps = [
  { icon: HiOutlineDocumentText, label: 'Extract', desc: 'OCR & text extraction' },
  { icon: HiOutlineLightningBolt, label: 'Embed', desc: 'AI vector embeddings' },
  { icon: HiOutlineShieldCheck, label: 'Analyze', desc: 'Clause & risk detection' },
  { icon: HiOutlineChatAlt2, label: 'Ready', desc: 'Chat with your docs' },
];

export default function Upload() {
  const { uploadDocuments, isLoading } = useDocuments();
  const navigate = useNavigate();
  const [selectedFiles, setSelectedFiles] = useState([]);

  const handleUpload = async () => {
    if (selectedFiles.length === 0) {
      toast.error('Please select at least one PDF file');
      return;
    }
    try {
      await uploadDocuments(selectedFiles);
      toast.success(`${selectedFiles.length} document(s) uploaded!`);
      navigate('/dashboard');
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Upload failed');
    }
  };

  return (
    <div className="min-h-screen bg-[#f5f5f7]">
      <Navbar />

      <main className="max-w-2xl mx-auto px-6 py-10 animate-fade-in">
        <div className="text-center mb-8">
          <h1 className="text-[28px] font-semibold tracking-tight text-[#1d1d1f]">Upload Documents</h1>
          <p className="text-sm text-[#86868b] mt-1">Add up to 3 PDF legal documents for AI analysis</p>
        </div>

        <div className="card">
          <FileUploader onFilesSelected={setSelectedFiles} maxFiles={3} disabled={isLoading} />

          <div className="mt-6 flex justify-end">
            <button
              onClick={handleUpload}
              disabled={selectedFiles.length === 0 || isLoading}
              className="btn-primary flex items-center gap-2"
            >
              {isLoading ? (
                <><Spinner size="sm" /> Uploading...</>
              ) : (
                <><HiOutlineCloudUpload className="w-4 h-4" /> Upload & Process</>
              )}
            </button>
          </div>
        </div>

        {/* Pipeline steps */}
        <div className="mt-8 grid grid-cols-4 gap-3">
          {steps.map(({ icon: Icon, label, desc }, i) => (
            <div key={label} className="text-center animate-slide-up" style={{ animationDelay: `${i * 0.1}s` }}>
              <div className="w-10 h-10 mx-auto rounded-apple bg-white shadow-apple-sm flex items-center justify-center mb-2">
                <Icon className="w-5 h-5 text-[#0071e3]" />
              </div>
              <p className="text-xs font-semibold text-[#1d1d1f]">{label}</p>
              <p className="text-[10px] text-[#86868b] mt-0.5">{desc}</p>
            </div>
          ))}
        </div>
      </main>
    </div>
  );
}
