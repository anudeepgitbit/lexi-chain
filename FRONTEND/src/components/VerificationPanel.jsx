import { useState } from 'react';
import { HiCheckCircle, HiXCircle, HiPencil } from 'react-icons/hi';
import toast from 'react-hot-toast';

export default function VerificationPanel({ message, onVerified }) {
  const [action, setAction] = useState(null); // null, 'approve', 'reject', 'modify'
  const [modifiedText, setModifiedText] = useState(message?.content || '');
  const [rating, setRating] = useState(0);
  const [notes, setNotes] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);

  const handleSubmit = async () => {
    if (!action) {
      toast.error('Please select an action');
      return;
    }

    if (rating === 0) {
      toast.error('Please provide a satisfaction rating');
      return;
    }

    setIsSubmitting(true);
    try {
      // TODO: Call API to submit verification
      // await verificationService.submitVerification({
      //   verification_id: message.verification_id,
      //   action,
      //   verified_response: action === 'modify' ? modifiedText : undefined,
      //   satisfaction_rating: rating,
      //   notes,
      // });

      onVerified({ action, rating, notes });
      toast.success('Verification submitted');
      
      // Reset
      setAction(null);
      setModifiedText(message?.content || '');
      setRating(0);
      setNotes('');
    } catch (err) {
      toast.error('Failed to submit verification');
    } finally {
      setIsSubmitting(false);
    }
  };

  if (!message?.verification_id) return null;

  return (
    <div className="border-t border-[#e8e8ed] pt-4 mt-4">
      <div className="bg-gradient-to-br from-[#f5f5f7] to-[#ffffff] rounded-lg p-4 space-y-4">
        <div>
          <p className="text-xs font-semibold text-[#86868b] uppercase tracking-widest mb-3">Review & Verify</p>
          
          {/* Action buttons */}
          <div className="flex gap-2 mb-4">
            {[
              { value: 'approve', label: 'Approve', icon: HiCheckCircle, color: '#34c759' },
              { value: 'reject', label: 'Reject', icon: HiXCircle, color: '#ff3b30' },
              { value: 'modify', label: 'Modify', icon: HiPencil, color: '#ff9500' },
            ].map(({ value, label, icon: Icon, color }) => (
              <button
                key={value}
                onClick={() => setAction(value)}
                className={`flex-1 flex items-center justify-center gap-2 px-3 py-2 rounded-lg text-xs font-medium transition-all ${
                  action === value
                    ? 'text-white'
                    : 'bg-white border border-[#d2d2d7] text-[#1d1d1f] hover:bg-[#f5f5f7]'
                }`}
                style={action === value ? { backgroundColor: color } : {}}
              >
                <Icon className="w-4 h-4" />
                {label}
              </button>
            ))}
          </div>

          {/* Modify text area */}
          {action === 'modify' && (
            <textarea
              value={modifiedText}
              onChange={(e) => setModifiedText(e.target.value)}
              placeholder="Provide corrected response..."
              rows={4}
              className="w-full px-3 py-2 rounded-lg bg-white border border-[#d2d2d7] text-sm text-[#1d1d1f] placeholder:text-[#86868b] resize-none focus:ring-2 focus:ring-[#ff9500]/20 outline-none mb-3"
            />
          )}

          {/* Satisfaction rating */}
          <div className="mb-3">
            <p className="text-xs font-medium text-[#1d1d1f] mb-2">How satisfied are you?</p>
            <div className="flex gap-2">
              {[1, 2, 3, 4, 5].map(star => (
                <button
                  key={star}
                  onClick={() => setRating(star)}
                  className={`text-2xl transition-all ${rating >= star ? 'scale-110' : 'opacity-30'}`}
                >
                  ⭐
                </button>
              ))}
            </div>
          </div>

          {/* Notes */}
          <textarea
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
            placeholder="Add optional notes..."
            rows={2}
            className="w-full px-3 py-2 rounded-lg bg-white border border-[#d2d2d7] text-sm text-[#1d1d1f] placeholder:text-[#86868b] resize-none focus:ring-2 focus:ring-[#0071e3]/20 outline-none mb-3"
          />

          {/* Submit button */}
          <button
            onClick={handleSubmit}
            disabled={isSubmitting || !action || rating === 0}
            className="w-full px-4 py-2 rounded-lg bg-[#0071e3] text-white text-sm font-medium hover:bg-[#0077ED] disabled:opacity-50 disabled:cursor-not-allowed transition-all active:scale-95"
          >
            {isSubmitting ? 'Submitting...' : 'Submit Verification'}
          </button>
        </div>
      </div>
    </div>
  );
}
