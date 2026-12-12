import { useState } from "react";
import { Link, NavLink, Outlet, useNavigate } from "react-router-dom";
import {
  CarFront,
  LayoutDashboard,
  LogOut,
  UserRound,
  ShieldCheck,
  Menu,
  X,
} from "lucide-react";
import { useAuth } from "../context/useAuth";

const navClass = ({ isActive }) =>
  `rounded-full px-4 py-2 text-sm font-medium transition ${
    isActive
      ? "bg-white/10 text-white"
      : "text-slate-300 hover:bg-white/5 hover:text-white"
  }`;

export default function SiteLayout() {
  const [menuOpen, setMenuOpen] = useState(false);
  const [demoBusyRole, setDemoBusyRole] = useState("");
  const { user, isAuthenticated, isAdmin, logout, loginDemo } = useAuth();
  const demoEnabled = import.meta.env.VITE_DEMO_MODE === "true";
  const navigate = useNavigate();

  async function handleDemoLogin(role) {
    if (!demoEnabled || demoBusyRole) return;

    setDemoBusyRole(role);
    try {
      const data = await loginDemo(role);
      setMenuOpen(false);
      navigate(data.user.role === "admin" ? "/admin" : "/dashboard", {
        replace: true,
      });
    } catch (error) {
      const detail = error?.response?.data?.detail;
      window.alert(
        typeof detail === "string" ? detail : "Demo access is unavailable.",
      );
    } finally {
      setDemoBusyRole("");
    }
  }

  function handleLogout() {
    const confirmed = window.confirm("Are you sure you want to log out?");
    if (!confirmed) return;

    logout();
    setMenuOpen(false);
    navigate("/", { replace: true });
  }

  const dashboardPath = isAdmin ? "/admin" : "/dashboard";

  return (
    <div className="min-h-screen bg-slate-950 text-white">
      <header className="sticky top-0 z-50 border-b border-white/10 bg-slate-950/90 backdrop-blur-xl">
        <div className="mx-auto flex h-[76px] max-w-7xl items-center justify-between px-5 lg:px-8">
          <Link to="/" className="flex items-center gap-3" onClick={() => setMenuOpen(false)}>
            <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-cyan-400 text-slate-950 shadow-lg shadow-cyan-500/20">
              <CarFront size={23} strokeWidth={2.5} />
            </span>
            <span className="text-xl font-bold tracking-tight">
              Park<span className="text-cyan-400">Easy</span>
            </span>
          </Link>

          <nav className="hidden items-center gap-2 md:flex">
            {!isAuthenticated && <NavLink to="/" end className={navClass}>Home</NavLink>}
            <NavLink to="/parking" className={navClass}>Find parking</NavLink>
            {!isAuthenticated && (
              <>
<button
                  type="button"
                  onClick={() => handleDemoLogin("user")}
                  disabled={!demoEnabled || Boolean(demoBusyRole)}
                  title={!demoEnabled ? "Demo environment is not configured" : "Switch to demo user"}
                  className="rounded-full border border-cyan-400/20 px-3 py-2 text-xs font-semibold text-cyan-200 transition hover:bg-cyan-400/10 disabled:cursor-not-allowed disabled:opacity-40"
                >
                  <UserRound size={14} className="mr-1 inline" />
                  {demoBusyRole === "user" ? "Opening..." : "Demo User"}
                </button>
                <button
                  type="button"
                  onClick={() => handleDemoLogin("admin")}
                  disabled={!demoEnabled || Boolean(demoBusyRole)}
                  title={!demoEnabled ? "Demo environment is not configured" : "Switch to demo admin"}
                  className="rounded-full border border-cyan-400/20 px-3 py-2 text-xs font-semibold text-cyan-200 transition hover:bg-cyan-400/10 disabled:cursor-not-allowed disabled:opacity-40"
                >
                  <ShieldCheck size={14} className="mr-1 inline" />
                  {demoBusyRole === "admin" ? "Opening..." : "Demo Admin"}
                </button>
              </>
            )}
            {!isAuthenticated && (
              <a href="/#features" className="rounded-full px-4 py-2 text-sm font-medium text-slate-300 transition hover:bg-white/5 hover:text-white">
                Features
              </a>
            )}
          </nav>

          <div className="hidden items-center gap-3 md:flex">
            {isAuthenticated ? (
              <>
                <span className="max-w-36 truncate text-sm text-slate-400">
                  Hi, {user?.name?.split(" ")[0]}
                </span>
                <Link to={dashboardPath} className="btn-secondary">
                  <LayoutDashboard size={16} />
                  Dashboard
                </Link>
                <Link to="/profile" className="btn-secondary">
                  <UserRound size={16} />
                  Profile
                </Link>
                <button onClick={handleLogout} className="icon-button" aria-label="Log out" title="Log out">
                  <LogOut size={18} />
                </button>
              </>
            ) : (
              <>
                <Link to="/login" className="btn-primary">
                  User Login
                </Link>
                <Link to="/admin/login" className="btn-primary">
                  Admin Login
                </Link>
                <Link to="/register" className="btn-primary">
                  Get started
                </Link>
              </>
            )}
          </div>

          <button
            className="icon-button md:hidden"
            onClick={() => setMenuOpen((open) => !open)}
            aria-label={menuOpen ? "Close menu" : "Open menu"}
          >
            {menuOpen ? <X size={21} /> : <Menu size={21} />}
          </button>
        </div>

        {menuOpen && (
          <div className="border-t border-white/10 bg-slate-950 px-5 py-5 md:hidden">
            <div className="flex flex-col gap-3">
              {!isAuthenticated && (
                <>
                  <Link to="/" onClick={() => setMenuOpen(false)} className="mobile-link">Home</Link>
                  <a href="/#features" onClick={() => setMenuOpen(false)} className="mobile-link">Features</a>
                </>
              )}
              <Link to="/parking" onClick={() => setMenuOpen(false)} className="mobile-link">Find parking</Link>
              {!isAuthenticated && (
                <>
<button
                    type="button"
                    onClick={() => handleDemoLogin("user")}
                    disabled={!demoEnabled || Boolean(demoBusyRole)}
                    className="mobile-link text-left disabled:opacity-40"
                  >
                    Demo User
                  </button>
                  <button
                    type="button"
                    onClick={() => handleDemoLogin("admin")}
                    disabled={!demoEnabled || Boolean(demoBusyRole)}
                    className="mobile-link text-left disabled:opacity-40"
                  >
                    Demo Admin
                  </button>
                </>
              )}
              {isAuthenticated ? (
                <>

                  <Link to={dashboardPath} onClick={() => setMenuOpen(false)} className="mobile-link">Dashboard</Link>
                  <Link to="/profile" onClick={() => setMenuOpen(false)} className="mobile-link">Profile</Link>
                  <button onClick={handleLogout} className="mobile-link text-left">Log out</button>
                </>
              ) : (
                <>
                  <Link to="/login" onClick={() => setMenuOpen(false)} className="mobile-link">User Login</Link>
                  <Link to="/admin/login" onClick={() => setMenuOpen(false)} className="mobile-link">Admin Login</Link>
                  <Link to="/register" onClick={() => setMenuOpen(false)} className="btn-primary justify-center">Get started</Link>
                </>
              )}
            </div>
          </div>
        )}
      </header>

      <main>
        <Outlet />
      </main>

      <footer className="border-t border-white/10">
        <div className="mx-auto flex max-w-7xl flex-col gap-3 px-5 py-7 text-sm text-slate-500 sm:flex-row sm:items-center sm:justify-between lg:px-8">
          <p>Â© {new Date().getFullYear()} ParkEasy. Find your space. Enjoy the ride.</p>
          <p>Smart parking, made simple.</p>
        </div>
      </footer>
    </div>
  );
}


