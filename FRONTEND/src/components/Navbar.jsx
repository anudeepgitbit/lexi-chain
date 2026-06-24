import { Link, useNavigate, useLocation } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { HiOutlineHome, HiOutlineCloudUpload, HiOutlineChatAlt2, HiOutlineScale, HiOutlineDocumentDuplicate, HiOutlineClipboardList } from 'react-icons/hi';
import { HiArrowRightOnRectangle } from 'react-icons/hi2';

const navLinks = [
  { to: '/dashboard', label: 'Dashboard', icon: HiOutlineHome },
  { to: '/upload', label: 'Upload', icon: HiOutlineCloudUpload },
  { to: '/analysis', label: 'Analysis', icon: HiOutlineChatAlt2 },
  { to: '/comparison', label: 'Compare', icon: HiOutlineDocumentDuplicate },
  { to: '/report', label: 'Report', icon: HiOutlineClipboardList },
];

export default function Navbar() {
  const { isAuthenticated, user, logout } = useAuth();
  const navigate = useNavigate();
  const { pathname } = useLocation();

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  return (
    <nav className="sticky top-0 z-50 bg-white/80 backdrop-blur-xl border-b border-[#d2d2d7]/60">
      <div className="max-w-7xl mx-auto px-6">
        <div className="flex items-center justify-between h-12">
          {/* Logo */}
          <Link to="/" className="flex items-center gap-2 group">
            <HiOutlineScale className="w-5 h-5 text-[#0071e3] group-hover:scale-110 transition-transform" />
            <span className="text-sm font-semibold tracking-tight text-[#1d1d1f]">LexiChain</span>
          </Link>

          {/* Center nav */}
          {isAuthenticated && (
            <div className="hidden md:flex items-center gap-0.5">
              {navLinks.map(({ to, label }) => (
                <Link
                  key={to}
                  to={to}
                  className={`px-3 py-1.5 rounded-full text-xs font-medium transition-all duration-200 ${
                    pathname === to
                      ? 'bg-[#1d1d1f] text-white'
                      : 'text-[#6e6e73] hover:text-[#1d1d1f] hover:bg-black/[0.04]'
                  }`}
                >
                  {label}
                </Link>
              ))}
            </div>
          )}

          {/* Right side */}
          <div className="flex items-center gap-3">
            {isAuthenticated ? (
              <>
                <span className="hidden sm:block text-xs text-[#6e6e73]">
                  {user?.full_name}
                </span>
                <button
                  onClick={handleLogout}
                  className="flex items-center gap-1.5 text-xs text-[#6e6e73] hover:text-[#ff3b30] transition-colors"
                >
                  <HiArrowRightOnRectangle className="w-4 h-4" />
                  <span className="hidden sm:inline">Sign Out</span>
                </button>
              </>
            ) : (
              <Link to="/login" className="btn-primary text-xs py-1.5 px-4">
                Sign In
              </Link>
            )}
          </div>
        </div>
      </div>
    </nav>
  );
}
