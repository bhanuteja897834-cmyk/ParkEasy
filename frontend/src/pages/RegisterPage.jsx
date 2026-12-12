import { useState } from "react";
import {
  ArrowRight,
  Eye,
  EyeOff,
  LockKeyhole,
  Mail,
  UserRound,
} from "lucide-react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../context/useAuth";

function getErrorMessage(error) {
  const detail = error?.response?.data?.detail;

  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) return detail.map((item) => item.msg).join(", ");

  return "We couldn't create your account. Please check your details.";
}

export default function RegisterPage() {
  const [form, setForm] = useState({
    name: "",
    email: "",
    password: "",
  });
  const [showPassword, setShowPassword] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const { register } = useAuth();
  const navigate = useNavigate();

  function updateField(event) {
    setForm((current) => ({ ...current, [event.target.name]: event.target.value }));
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    setSuccess("");
    setBusy(true);

    try {
      await register(form);
      setSuccess("Your account has been created. You can now sign in.");
      setTimeout(() => navigate("/login", { replace: true }), 900);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="auth-section">
      <div className="auth-card">
        <div className="mb-8">
          <p className="eyebrow">Get started</p>
          <h1 className="mt-4 text-3xl font-bold text-white">Create your account</h1>
          <p className="mt-2 text-sm leading-6 text-slate-400">
            Join ParkEasy and make parking one less thing to worry about.
          </p>
        </div>

        {error && <div role="alert" className="form-error">{error}</div>}
        {success && <div role="status" className="form-success">{success}</div>}

        <form onSubmit={handleSubmit} className="space-y-5">
          <label className="form-label">
            Full name
            <span className="input-wrap">
              <UserRound size={18} />
              <input
                name="name"
                type="text"
                autoComplete="name"
                placeholder="Your name"
                value={form.name}
                onChange={updateField}
                required
                minLength={2}
                maxLength={100}
              />
            </span>
          </label>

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
                autoComplete="new-password"
                placeholder="At least 8 characters"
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
            {busy ? "Creating account..." : "Create account"}
            {!busy && <ArrowRight size={18} />}
          </button>
        </form>

        <p className="mt-7 text-center text-sm text-slate-400">
          Already have an account?{" "}
          <Link to="/login" className="font-semibold text-cyan-400 hover:text-cyan-300">
            Log in
          </Link>
        </p>
      </div>
    </section>
  );
}
