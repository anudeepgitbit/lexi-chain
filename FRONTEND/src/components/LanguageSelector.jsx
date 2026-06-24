import { useState } from 'react';
import { HiTranslate, HiCheck } from 'react-icons/hi';

const SUPPORTED_LANGUAGES = [
  { code: 'en', name: 'English', flag: '🇬🇧' },
  { code: 'hi', name: 'Hindi', flag: '🇮🇳' },
  { code: 'te', name: 'Telugu', flag: '🇹🇪' },
  { code: 'ta', name: 'Tamil', flag: '🇹🇦' },
  { code: 'ka', name: 'Kannada', flag: '🇰🇦' },
  { code: 'ml', name: 'Malayalam', flag: '🇲🇱' },
  { code: 'mr', name: 'Marathi', flag: '🇮🇳' },
  { code: 'gu', name: 'Gujarati', flag: '🇮🇳' },
  { code: 'bn', name: 'Bengali', flag: '🇧🇩' },
  { code: 'pa', name: 'Punjabi', flag: '🇮🇳' },
];

export default function LanguageSelector({ selectedLanguages = ['en'], onLanguageChange }) {
  const [isOpen, setIsOpen] = useState(false);

  const toggleLanguage = (code) => {
    if (selectedLanguages.length === 1 && selectedLanguages[0] === code) return;
    onLanguageChange([code]);
    setIsOpen(false);
  };

  const getLanguageLabel = () => {
    if (selectedLanguages.length === 1) {
      return SUPPORTED_LANGUAGES.find(l => l.code === selectedLanguages[0])?.name || 'English';
    }
    return `${selectedLanguages.length} languages`;
  };

  return (
    <div className="relative">
      <button
        onClick={() => setIsOpen(!isOpen)}
        className="flex items-center gap-2 px-3 py-2 rounded-full bg-white border border-[#d2d2d7] text-xs font-medium text-[#1d1d1f] hover:bg-[#f5f5f7] transition-all active:scale-95"
      >
        <HiTranslate className="w-4 h-4" />
        {getLanguageLabel()}
      </button>

      {isOpen && (
        <div className="absolute left-0 mt-2 w-56 bg-white border border-[#d2d2d7] rounded-lg shadow-lg z-[100] p-3">
          <p className="text-[11px] font-semibold text-[#86868b] uppercase tracking-widest mb-2">Translate to</p>
          <div className="space-y-1 max-h-64 overflow-y-auto">
            {SUPPORTED_LANGUAGES.map(lang => (
              <button
                key={lang.code}
                onClick={() => toggleLanguage(lang.code)}
                className={`w-full flex items-center gap-2 px-3 py-2 rounded-lg text-sm transition-all text-left ${
                  selectedLanguages.includes(lang.code)
                    ? 'bg-[#0071e3] text-white'
                    : 'hover:bg-[#f5f5f7] text-[#1d1d1f]'
                }`}
              >
                <span>{lang.flag}</span>
                <span className="flex-1">{lang.name}</span>
                {selectedLanguages.includes(lang.code) && <HiCheck className="w-4 h-4" />}
              </button>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
