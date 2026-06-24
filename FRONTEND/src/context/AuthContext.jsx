import { createContext, useContext, useReducer, useEffect } from 'react';
import { authService } from '../services/authService';

const AuthContext = createContext(null);

const initialState = {
  user: null,
  isAuthenticated: false,
  isLoading: true,
};

function authReducer(state, action) {
  switch (action.type) {
    case 'AUTH_LOADED':
      return { ...state, user: action.payload, isAuthenticated: true, isLoading: false };
    case 'AUTH_FAILED':
      return { ...state, user: null, isAuthenticated: false, isLoading: false };
    case 'LOGIN':
      return { ...state, user: action.payload, isAuthenticated: true, isLoading: false };
    case 'LOGOUT':
      return { ...state, user: null, isAuthenticated: false, isLoading: false };
    default:
      return state;
  }
}

export function AuthProvider({ children }) {
  const [state, dispatch] = useReducer(authReducer, initialState);

  useEffect(() => {
    const loadUser = async () => {
      const token = localStorage.getItem('access_token');
      if (!token) {
        dispatch({ type: 'AUTH_FAILED' });
        return;
      }
      try {
        const user = await authService.getMe();
        dispatch({ type: 'AUTH_LOADED', payload: user });
      } catch {
        dispatch({ type: 'AUTH_FAILED' });
      }
    };
    loadUser();
  }, []);

  const login = async (email, password) => {
    await authService.login(email, password);
    const user = await authService.getMe();
    dispatch({ type: 'LOGIN', payload: user });
    return user;
  };

  const register = async (email, password, fullName) => {
    await authService.register(email, password, fullName);
    return login(email, password);
  };

  const logout = () => {
    authService.logout();
    dispatch({ type: 'LOGOUT' });
  };

  return (
    <AuthContext.Provider value={{ ...state, login, register, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) throw new Error('useAuth must be used within AuthProvider');
  return context;
}
