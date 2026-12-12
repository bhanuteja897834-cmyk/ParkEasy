import { useState } from "react";
import {
  ArrowLeft,
  ArrowRight,
  Eye,
  EyeOff,
  LockKeyhole,
  Mail,
  ShieldCheck,
} from "lucide-react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { useAuth } from "../context/useAuth";

function getErrorMessage(error) {
  const detail = error?.response?.data?.detail;
  return typeof detail === "string"
    ? detail
    : error?.message || "We couldn't sign you in. Check your details and try again.";
}

export default function LoginPage({ requiredRole = "user" }) {
  const isAdminLogin = requiredRole === "admin";
  const [form, setForm] = useState({ email: "", password: "" });
  const [showPassword, setShowPassword] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const { login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();

  function updateField(event) {
    setForm((current) => ({
      ...current,
      [event.target.name]: event.target.value,
    }));
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    setBusy(true);

    try {
      await login(form, requiredRole);

      const destination =
        location.state?.from?.pathname ||
        (isAdminLogin ? "/admin" : "/dashboard");

      navigate(destination, { replace: true });
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className={`auth-section ${isAdminLogin ? "auth-section-admin" : "auth-section-user"}`}>
      <div className="auth-card">
        <div className="mb-6">
          <Link
            to="/"
            className="inline-flex items-center gap-2 rounded-xl border border-white/10 bg-white/[0.04] px-4 py-2.5 text-sm font-semibold text-slate-300 transition hover:border-cyan-400/40 hover:text-cyan-300"
          >
            <ArrowLeft size={16} />
            Back to Home
          </Link>
        </div>

        <div className="mb-8">
          <p className="eyebrow">
            {isAdminLogin ? "Administrator access" : "Welcome back"}
          </p>
          <h1 className="mt-4 text-3xl font-bold text-white">
            {isAdminLogin ? "Admin Sign In" : "User Sign In"}
          </h1>
          <p className="mt-2 text-sm leading-6 text-slate-400">
            {isAdminLogin
              ? "Sign in with your administrator credentials to manage ParkEasy."
              : "Sign in to discover parking spaces and manage your reservations."}
          </p>
        </div>

        {error && <div role="alert" className="form-error">{error}</div>}

        <form onSubmit={handleSubmit} className="space-y-5">
          <label className="form-label">
            Email address
            <span className="input-wrap">
              <Mail size={18} />
              <input
                name="email"
                type="email"
                autoComplete="username"
                placeholder="you@example.com"
                value={form.email}
                onChange={updateField}
                required
                minLength={5}
                maxLength={255}
              />
            </span>
          </label>

          <label className="form-label">
            Password
            <span className="input-wrap">
              <LockKeyhole size={18} />
              <input
                name="password"
                type={showPassword ? "text" : "password"}
                autoComplete="current-password"
                placeholder="Enter your password"
                value={form.password}
                onChange={updateField}
                required
                minLength={8}
                maxLength={128}
              />
              <button
                type="button"
                className="password-toggle"
                onClick={() => setShowPassword((visible) => !visible)}
                aria-label={showPassword ? "Hide password" : "Show password"}
              >
                {showPassword ? <EyeOff size={18} /> : <Eye size={18} />}
              </button>
            </span>
          </label>

          <button
            type="submit"
            disabled={busy}
            className="btn-primary w-full justify-center py-3.5 disabled:cursor-not-allowed disabled:opacity-60"
          >
            {busy
              ? "Signing in..."
              : isAdminLogin ? "Admin Sign In" : "Sign In"}
            {!busy && (
              isAdminLogin ? <ShieldCheck size={18} /> : <ArrowRight size={18} />
            )}
          </button>
        </form>

        <p className="mt-7 text-center text-sm text-slate-400">
          {isAdminLogin ? (
            <>
              Not an administrator?{" "}
              <Link to="/login" className="font-semibold text-cyan-400 hover:text-cyan-300">
                User Login
              </Link>
            </>
          ) : (
            <>
              New to ParkEasy?{" "}
              <Link to="/register" className="font-semibold text-cyan-400 hover:text-cyan-300">
                Create an account
              </Link>
              <span className="mt-3 block">
                Administrator?{" "}
                <Link to="/admin/login" className="font-semibold text-cyan-400 hover:text-cyan-300">
                  Admin Login
                </Link>
              </span>
            </>
          )}
        </p>
      </div>
    </section>
  );
}

