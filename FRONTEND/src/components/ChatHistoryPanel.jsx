import { useEffect, useMemo } from 'react';
import { useChat } from '../context/ChatContext';
import { HiOutlinePlus, HiOutlineChatAlt2, HiOutlineClock, HiOutlineDocumentText } from 'react-icons/hi';

export default function ChatHistoryPanel({ docIds = [] }) {
  const { sessions, sessionsLoaded, sessionId, fetchSessions, loadSession, resetChat } = useChat();

  useEffect(() => {
    if (!sessionsLoaded) fetchSessions();
  }, [sessionsLoaded, fetchSessions]);

  // Filter sessions to only those matching any of the selected documents
  const filteredSessions = useMemo(() => {
    if (!docIds.length) return [];
    return sessions.filter((s) =>
      s.doc_ids?.some((id) => docIds.includes(id))
    );
  }, [sessions, docIds]);

  const formatDate = (dateStr) => {
    const d = new Date(dateStr);
    const now = new Date();
    const diffMs = now - d;
    const diffMins = Math.floor(diffMs / 60000);
    if (diffMins < 1) return 'Just now';
    if (diffMins < 60) return `${diffMins}m ago`;
    const diffHrs = Math.floor(diffMins / 60);
    if (diffHrs < 24) return `${diffHrs}h ago`;
    const diffDays = Math.floor(diffHrs / 24);
    if (diffDays < 7) return `${diffDays}d ago`;
    return d.toLocaleDateString();
  };

  // No document selected — prompt user to pick one
  if (!docIds.length) {
    return (
      <div className="text-center py-10">
        <div className="w-10 h-10 mx-auto rounded-xl bg-[#f5f5f7] flex items-center justify-center mb-2">
          <HiOutlineDocumentText className="w-5 h-5 text-[#86868b]" />
        </div>
        <p className="text-xs font-medium text-[#6e6e73]">No document selected</p>
        <p className="text-[10px] text-[#86868b] mt-0.5">Select a document above to view its chat history</p>
      </div>
    );
  }

  return (
    <div className="space-y-3">
      {/* New Chat button */}
      <button
        onClick={resetChat}
        className="flex items-center gap-2 w-full px-3 py-2.5 text-xs font-medium text-[#0071e3] bg-[#0071e3]/5 hover:bg-[#0071e3]/10 rounded-apple transition-colors"
      >
        <HiOutlinePlus className="w-4 h-4" />
        New Chat
      </button>

      {/* Sessions list */}
      {!sessionsLoaded ? (
        <div className="text-center py-8">
          <div className="w-5 h-5 border-2 border-[#0071e3] border-t-transparent rounded-full animate-spin mx-auto" />
          <p className="text-xs text-[#86868b] mt-2">Loading chats...</p>
        </div>
      ) : filteredSessions.length === 0 ? (
        <div className="text-center py-8">
          <div className="w-10 h-10 mx-auto rounded-xl bg-[#f5f5f7] flex items-center justify-center mb-2">
            <HiOutlineChatAlt2 className="w-5 h-5 text-[#86868b]" />
          </div>
          <p className="text-xs font-medium text-[#6e6e73]">No chat history for this document</p>
          <p className="text-[10px] text-[#86868b] mt-0.5">Start a conversation to see it here</p>
        </div>
      ) : (
        <div className="space-y-1.5">
          {filteredSessions.map((s) => (
            <button
              key={s.id}
              onClick={() => loadSession(s.id)}
              className={`w-full text-left px-3 py-2.5 rounded-apple transition-all duration-200 group ${
                sessionId === s.id
                  ? 'bg-[#0071e3]/8 border border-[#0071e3]/20'
                  : 'hover:bg-[#f5f5f7] border border-transparent'
              }`}
            >
              <div className="flex items-start gap-2">
                <div className={`mt-0.5 w-6 h-6 rounded-lg flex items-center justify-center shrink-0 ${
                  sessionId === s.id ? 'bg-[#0071e3]/10' : 'bg-[#f5f5f7] group-hover:bg-[#e8e8ed]'
                }`}>
                  <HiOutlineChatAlt2 className={`w-3 h-3 ${
                    sessionId === s.id ? 'text-[#0071e3]' : 'text-[#86868b]'
                  }`} />
                </div>
                <div className="flex-1 min-w-0">
                  <p className={`text-xs font-medium truncate ${
                    sessionId === s.id ? 'text-[#0071e3]' : 'text-[#1d1d1f]'
                  }`}>
                    {s.title || 'Untitled Chat'}
                  </p>
                  <div className="flex items-center gap-1.5 mt-0.5">
                    <span className="text-[10px] text-[#86868b]">{s.message_count} msgs</span>
                    <span className="text-[10px] text-[#d2d2d7]">·</span>
                    <HiOutlineClock className="w-2.5 h-2.5 text-[#86868b]" />
                    <span className="text-[10px] text-[#86868b]">{formatDate(s.updated_at)}</span>
                  </div>
                </div>
              </div>
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
