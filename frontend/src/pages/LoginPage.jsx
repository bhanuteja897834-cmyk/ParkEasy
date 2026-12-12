import { useState } from "react";
import { ArrowLeft, ArrowRight, Eye, EyeOff, LockKeyhole, Mail } from "lucide-react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { useAuth } from "../context/useAuth";

function getErrorMessage(error) {
  const detail = error?.response?.data?.detail;
  return typeof detail === "string"
    ? detail
    : "We couldn't sign you in. Check your details and try again.";
}

export default function LoginPage() {
  const [form, setForm] = useState({ email: "", password: "" });
  const [showPassword, setShowPassword] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const { login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();

  function updateField(event) {
    setForm((current) => ({ ...current, [event.target.name]: event.target.value }));
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    setBusy(true);

    try {
      const data = await login(form);
      const destination =
        data.user.role === "admin" ? "/admin" : "/dashboard";
      navigate(location.state?.from?.pathname || destination, { replace: true });
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="auth-section">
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
          <p className="eyebrow">Welcome back</p>
          <h1 className="mt-4 text-3xl font-bold text-white">Log in to ParkEasy</h1>
          <p className="mt-2 text-sm leading-6 text-slate-400">
            Pick up where you left off. Your next parking space is waiting.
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
                autoComplete="email"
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

          <button type="submit" disabled={busy} className="btn-primary w-full justify-center py-3.5 disabled:cursor-not-allowed disabled:opacity-60">
            {busy ? "Signing in..." : "Sign in"}
            {!busy && <ArrowRight size={18} />}
          </button>
        </form>

        <p className="mt-7 text-center text-sm text-slate-400">
          New to ParkEasy?{" "}
          <Link to="/register" className="font-semibold text-cyan-400 hover:text-cyan-300">
            Create an account
          </Link>
        </p>
      </div>
    </section>
  );
}
