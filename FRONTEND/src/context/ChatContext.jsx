import { createContext, useContext, useReducer, useCallback } from 'react';
import { analysisService } from '../services/analysisService';

const ChatContext = createContext(null);

const initialState = {
  messages: [],
  sessionId: null,
  sessions: [],
  sessionsLoaded: false,
  isTyping: false,
};

function chatReducer(state, action) {
  switch (action.type) {
    case 'ADD_USER_MESSAGE':
      return { ...state, messages: [...state.messages, { role: 'user', content: action.payload }] };
    case 'ADD_ASSISTANT_MESSAGE':
      return {
        ...state,
        messages: [...state.messages, {
          role: 'assistant',
          content: action.payload.answer,
          citations: action.payload.citations,
          translations: action.payload.translations,
          verification_id: action.payload.verification_id,
          token_info: action.payload.token_info,
        }],
        sessionId: action.payload.sessionId,
        isTyping: false,
      };
    case 'SET_TYPING':
      return { ...state, isTyping: action.payload };
    case 'SET_SESSIONS':
      return { ...state, sessions: action.payload, sessionsLoaded: true };
    case 'LOAD_SESSION':
      return { ...state, messages: action.payload.messages, sessionId: action.payload.sessionId };
    case 'RESET':
      return { ...state, messages: [], sessionId: null, isTyping: false };
    default:
      return state;
  }
}

export function ChatProvider({ children }) {
  const [state, dispatch] = useReducer(chatReducer, initialState);

  const sendMessage = useCallback(async (query, docIds, options = {}) => {
    dispatch({ type: 'ADD_USER_MESSAGE', payload: query });
    dispatch({ type: 'SET_TYPING', payload: true });

    try {
      const res = await analysisService.chat(query, docIds, options, state.sessionId);
      dispatch({
        type: 'ADD_ASSISTANT_MESSAGE',
        payload: {
          answer: res.answer,
          citations: res.citations,
          sessionId: res.session_id,
          translations: res.translations,
          verification_id: res.verification_id,
          token_info: res.token_info,
        },
      });
      // Refresh session list after new message
      fetchSessions();
      return res;
    } catch (err) {
      dispatch({ type: 'SET_TYPING', payload: false });
      dispatch({
        type: 'ADD_ASSISTANT_MESSAGE',
        payload: {
          answer: 'Sorry, an error occurred while processing your question. Please try again.',
          citations: [],
          sessionId: state.sessionId,
        },
      });
      throw err;
    }
  }, [state.sessionId]);

  const fetchSessions = useCallback(async () => {
    try {
      const sessions = await analysisService.listSessions();
      dispatch({ type: 'SET_SESSIONS', payload: sessions });
    } catch {
      // ignore
    }
  }, []);

  const loadSession = useCallback(async (sessionId) => {
    try {
      const session = await analysisService.getSession(sessionId);
      dispatch({
        type: 'LOAD_SESSION',
        payload: { messages: session.messages, sessionId: session.id },
      });
      return session;
    } catch {
      // ignore
    }
  }, []);

  const resetChat = useCallback(() => {
    dispatch({ type: 'RESET' });
  }, []);

  return (
    <ChatContext.Provider value={{ ...state, sendMessage, loadSession, resetChat, fetchSessions }}>
      {children}
    </ChatContext.Provider>
  );
}

export function useChat() {
  const context = useContext(ChatContext);
  if (!context) throw new Error('useChat must be used within ChatProvider');
  return context;
}
