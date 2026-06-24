# Language Translation - Frontend Integration Guide

## Quick Start

The API now returns responses in the **user's selected language** as the primary answer.

---

## What Changed

### Before ❌
```json
{
  "answer": "Payment is due within 30 days...",  // Always English
  "translations": {
    "hi": { "text": "भुगतान 30 दिनों के भीतर..." },
    "te": { "text": "చెల్లింపు 30 రోజుల్లో..." }
  }
}
```

### After ✅
```json
{
  "answer": "भुगतान 30 दिनों के भीतर...",  // In selected language!
  "detected_language": "hi",
  "translations": {
    "te": { "text": "చెల్లింపు 30 రోజుల్లో..." }
  }
}
```

---

## API Request

### Language Selection Fields

```typescript
interface ChatRequest {
  query: string;                          // User's question
  doc_ids: string[];                      // Document IDs
  
  // Language settings
  query_language?: string;                // Language of query (default: "en")
  response_language?: string;             // PRIMARY response language (default: "en")
  additional_languages?: string[];        // Extra language translations
  
  // Old format (still supported for backward compatibility)
  response_languages?: string[];          // [DEPRECATED] Use response_language + additional_languages
  
  // Other fields
  search_method?: string;
  keyword_weight?: number;
  require_human_verification?: boolean;
}
```

### Supported Languages

```
en: English
hi: हिंदी (Hindi)
te: తెలుగు (Telugu)
ta: தமிழ் (Tamil)
ka: ಕನ್ನಡ (Kannada)
ml: മലയാളം (Malayalam)
mr: मराठी (Marathi)
gu: ગુજરાતી (Gujarati)
bn: বাংলা (Bengali)
pa: ਪੰਜਾਬੀ (Punjabi)
```

---

## Frontend Components

### 1. Language Selector Dropdown

```jsx
import React, { useState } from 'react';

const LANGUAGE_OPTIONS = [
  { code: 'en', label: 'English' },
  { code: 'hi', label: 'हिंदी (Hindi)' },
  { code: 'te', label: 'తెలుగు (Telugu)' },
  { code: 'ta', label: 'தமிழ் (Tamil)' },
  { code: 'ka', label: 'ಕನ್ನಡ (Kannada)' },
  { code: 'ml', label: 'മലയാളം (Malayalam)' },
  { code: 'mr', label: 'मराठी (Marathi)' },
  { code: 'gu', label: 'ગુજરાતી (Gujarati)' },
  { code: 'bn', label: 'বাংলা (Bengali)' },
  { code: 'pa', label: 'ਪੰਜਾਬੀ (Punjabi)' },
];

function LanguageSelector({ value, onChange }) {
  return (
    <select
      className="language-selector"
      value={value}
      onChange={(e) => onChange(e.target.value)}
    >
      {LANGUAGE_OPTIONS.map(option => (
        <option key={option.code} value={option.code}>
          {option.label}
        </option>
      ))}
    </select>
  );
}

export default LanguageSelector;
```

### 2. Chat Interface with Language Support

```jsx
import React, { useState } from 'react';
import LanguageSelector from './LanguageSelector';

function ChatInterface({ selectedDocIds }) {
  const [query, setQuery] = useState('');
  const [responseLanguage, setResponseLanguage] = useState('en');
  const [additionalLanguages, setAdditionalLanguages] = useState([]);
  const [response, setResponse] = useState(null);
  const [loading, setLoading] = useState(false);

  async function handleSubmit() {
    setLoading(true);
    try {
      const res = await fetch('/api/analysis/chat', {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('token')}`,
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          query,
          doc_ids: selectedDocIds,
          response_language: responseLanguage,      // Primary language
          additional_languages: additionalLanguages,
          search_method: 'hybrid',
        }),
      });

      const data = await res.json();
      setResponse(data);
    } catch (error) {
      console.error('Error:', error);
    } finally {
      setLoading(false);
    }
  }

  const toggleAdditionalLanguage = (lang) => {
    if (additionalLanguages.includes(lang)) {
      setAdditionalLanguages(additionalLanguages.filter(l => l !== lang));
    } else {
      setAdditionalLanguages([...additionalLanguages, lang]);
    }
  };

  return (
    <div className="chat-interface">
      {/* Language Selection */}
      <div className="language-settings">
        <div className="setting-group">
          <label>Response Language:</label>
          <LanguageSelector
            value={responseLanguage}
            onChange={setResponseLanguage}
          />
        </div>

        {/* Additional Languages Checkboxes */}
        <div className="additional-languages">
          <label>Also provide in:</label>
          <div className="checkbox-group">
            {LANGUAGE_OPTIONS
              .filter(opt => opt.code !== responseLanguage && opt.code !== 'en')
              .map(option => (
                <label key={option.code} className="checkbox">
                  <input
                    type="checkbox"
                    checked={additionalLanguages.includes(option.code)}
                    onChange={() => toggleAdditionalLanguage(option.code)}
                  />
                  {option.label}
                </label>
              ))}
          </div>
        </div>
      </div>

      {/* Query Input */}
      <div className="query-input">
        <textarea
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Ask a question about the documents..."
        />
        <button
          onClick={handleSubmit}
          disabled={loading || !query.trim()}
        >
          {loading ? 'Analyzing...' : 'Analyze'}
        </button>
      </div>

      {/* Response Display */}
      {response && <ChatResponse response={response} />}
    </div>
  );
}

export default ChatInterface;
```

### 3. Response Display Component

```jsx
import React from 'react';

function ChatResponse({ response }) {
  const LANGUAGE_NAMES = {
    en: 'English',
    hi: 'हिंदी (Hindi)',
    te: 'తెలుగు (Telugu)',
    ta: 'தமிழ் (Tamil)',
    ka: 'ಕನ್ನಡ (Kannada)',
    ml: 'മലയാളം (Malayalam)',
    mr: 'मराठी (Marathi)',
    gu: 'ગુજરાતી (Gujarati)',
    bn: 'বাংলা (Bengali)',
    pa: 'ਪੰਜਾਬੀ (Punjabi)',
  };

  return (
    <div className="response-container">
      {/* Language Badge */}
      <div className="language-badge">
        <span className="globe">🌍</span>
        Response in: <strong>{LANGUAGE_NAMES[response.detected_language]}</strong>
      </div>

      {/* Main Answer */}
      <div className="answer-section">
        <div className="answer-text">
          {response.answer}  {/* Now in selected language! */}
        </div>

        {/* Metrics (Context Window, Tokens, etc.) */}
        {response.context_window_status && (
          <div className="metrics">
            <ContextWindowBadge status={response.context_window_status} />
          </div>
        )}
      </div>

      {/* Citations */}
      {response.citations && response.citations.length > 0 && (
        <div className="citations-section">
          <h4>Sources:</h4>
          <div className="citations-list">
            {response.citations.map((citation, idx) => (
              <div key={idx} className="citation-item">
                <strong>{citation.doc_name}</strong>
                {citation.page_number && <span> - Page {citation.page_number}</span>}
                <p className="clause-text">{citation.clause_text}</p>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Additional Translations */}
      {response.translations && Object.keys(response.translations).length > 0 && (
        <TranslationsPanel translations={response.translations} />
      )}
    </div>
  );
}

export default ChatResponse;
```

### 4. Translations Panel Component

```jsx
import React, { useState } from 'react';

function TranslationsPanel({ translations }) {
  const [expandedLang, setExpandedLang] = useState(null);

  const LANGUAGE_NAMES = {
    en: 'English',
    hi: 'हिंदी',
    te: 'తెలుగు',
    ta: 'தமிழ்',
    ka: 'ಕನ್ನಡ',
    ml: 'മലയാളം',
    mr: 'मराठी',
    gu: 'ગુજરાતી',
    bn: 'বাংলা',
    pa: 'ਪੰਜਾਬੀ',
  };

  return (
    <div className="translations-panel">
      <details className="translations-details">
        <summary>
          📖 View in {Object.keys(translations).length} other language(s)
        </summary>

        <div className="translations-grid">
          {Object.entries(translations).map(([langCode, translation]) => (
            <div
              key={langCode}
              className="translation-card"
              onClick={() => setExpandedLang(
                expandedLang === langCode ? null : langCode
              )}
            >
              <div className="translation-header">
                <strong>{translation.language}</strong>
                <span className="toggle-icon">
                  {expandedLang === langCode ? '▼' : '▶'}
                </span>
              </div>

              {expandedLang === langCode && (
                <div className="translation-content">
                  <p>{translation.text}</p>
                  {translation.error && (
                    <div className="error-message">
                      ⚠️ Translation may be incomplete: {translation.error}
                    </div>
                  )}
                </div>
              )}
            </div>
          ))}
        </div>
      </details>
    </div>
  );
}

export default TranslationsPanel;
```

---

## Usage Examples

### Example 1: Get Response in Hindi

```javascript
const response = await fetch('/api/analysis/chat', {
  method: 'POST',
  headers: { 'Authorization': `Bearer ${token}` },
  body: JSON.stringify({
    query: 'What are the payment terms?',
    doc_ids: ['doc1', 'doc2'],
    response_language: 'hi',  // Primary language
  })
});

const result = await response.json();
console.log(result.answer);  // भुगतान शर्तें 30 दिनों के भीतर हैं...
console.log(result.detected_language);  // "hi"
```

### Example 2: Multiple Languages

```javascript
const response = await fetch('/api/analysis/chat', {
  method: 'POST',
  headers: { 'Authorization': `Bearer ${token}` },
  body: JSON.stringify({
    query: 'What are the payment terms?',
    doc_ids: ['doc1', 'doc2'],
    response_language: 'hi',
    additional_languages: ['te', 'ta'],  // Also provide Telugu and Tamil
  })
});

const result = await response.json();
console.log(result.answer);  // Hindi
console.log(result.translations.te.text);  // Telugu
console.log(result.translations.ta.text);  // Tamil
```

### Example 3: Backward Compatibility

```javascript
// Old format still works
const response = await fetch('/api/analysis/chat', {
  method: 'POST',
  headers: { 'Authorization': `Bearer ${token}` },
  body: JSON.stringify({
    query: 'What are the payment terms?',
    doc_ids: ['doc1', 'doc2'],
    response_languages: ['hi', 'te', 'ta'],  // Auto-converted
  })
});

// Auto-converts to: response_language="hi", additional_languages=["te", "ta"]
```

---

## CSS Styling

### Language Selector

```css
.language-selector {
  padding: 8px 12px;
  font-size: 14px;
  border: 1px solid #ddd;
  border-radius: 4px;
  background-color: #fff;
  cursor: pointer;
}

.language-selector:hover {
  border-color: #999;
}

.language-settings {
  margin-bottom: 20px;
  padding: 12px;
  background-color: #f5f5f5;
  border-radius: 4px;
}

.setting-group {
  margin-bottom: 12px;
}

.setting-group label {
  display: block;
  font-weight: 600;
  margin-bottom: 6px;
  color: #333;
}

.additional-languages {
  margin-top: 12px;
}

.checkbox-group {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(150px, 1fr));
  gap: 8px;
  margin-top: 8px;
}

.checkbox {
  display: flex;
  align-items: center;
  cursor: pointer;
}

.checkbox input {
  margin-right: 6px;
}
```

### Language Badge

```css
.language-badge {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  background-color: #E8F5E9;
  color: #2E7D32;
  padding: 8px 12px;
  border-radius: 4px;
  margin-bottom: 12px;
  font-size: 14px;
}

.language-badge .globe {
  font-size: 18px;
}
```

### Translations Panel

```css
.translations-panel {
  margin-top: 20px;
  border-top: 2px solid #e0e0e0;
  padding-top: 16px;
}

.translations-details summary {
  cursor: pointer;
  font-weight: 600;
  color: #1976D2;
  padding: 8px;
  border-radius: 4px;
}

.translations-details summary:hover {
  background-color: #f5f5f5;
}

.translations-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
  gap: 12px;
  margin-top: 12px;
}

.translation-card {
  padding: 12px;
  border: 1px solid #ddd;
  border-radius: 4px;
  cursor: pointer;
  transition: all 0.2s;
}

.translation-card:hover {
  background-color: #f9f9f9;
  border-color: #1976D2;
}

.translation-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-weight: 600;
}

.toggle-icon {
  font-size: 12px;
  color: #999;
}

.translation-content {
  margin-top: 12px;
  padding-top: 12px;
  border-top: 1px solid #eee;
}

.translation-content p {
  margin: 0;
  line-height: 1.6;
  color: #333;
}

.error-message {
  background-color: #FFF3CD;
  color: #856404;
  padding: 8px;
  border-radius: 3px;
  margin-top: 8px;
  font-size: 12px;
}
```

---

## Error Handling

```jsx
function ChatResponse({ response }) {
  if (response.error) {
    return (
      <div className="error-container">
        <h3>❌ Error</h3>
        <p>{response.error}</p>
      </div>
    );
  }

  // Handle partial translation failure
  if (response.translations) {
    Object.entries(response.translations).forEach(([lang, trans]) => {
      if (trans.error) {
        console.warn(`Translation to ${lang} failed: ${trans.error}`);
      }
    });
  }

  return (
    // ... render response
  );
}
```

---

## Best Practices

1. **Set Default Language Based on User Preference**
   ```javascript
   const userLanguage = localStorage.getItem('preferredLanguage') || 'en';
   setResponseLanguage(userLanguage);
   ```

2. **Limit Additional Languages for Performance**
   ```javascript
   // Only request extra translations if user explicitly asks
   const MAX_ADDITIONAL_LANGUAGES = 3;
   ```

3. **Cache User Language Selection**
   ```javascript
   localStorage.setItem('preferredLanguage', selectedLanguage);
   ```

4. **Show Loading State During Translation**
   ```jsx
   {loading && <div className="spinner">Translating...</div>}
   ```

5. **Detect User's System Language**
   ```javascript
   const getBrowserLanguage = () => {
     const lang = navigator.language || navigator.userLanguage;
     return lang.split('-')[0];  // Get language code
   };
   ```

---

## Summary

✅ **Users can now:**
- Get answers in their preferred language
- Request additional translations
- See language information clearly

✅ **Implementation is:**
- Simple and intuitive
- Backward compatible
- Performance optimized
- Error resilient

The response now automatically adapts to your language preference! 🌍
