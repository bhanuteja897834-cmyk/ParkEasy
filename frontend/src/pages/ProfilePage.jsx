import { useState } from "react";
import { KeyRound, ShieldCheck, UserRound } from "lucide-react";
import api from "../lib/api";
import { useAuth } from "../context/useAuth";

export default function ProfilePage() {
  const { user, isDemo } = useAuth();
  const [form, setForm] = useState({
    current_password: "",
    new_password: "",
    confirm_password: "",
  });
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  function updateField(event) {
    setForm((current) => ({
      ...current,
      [event.target.name]: event.target.value,
    }));
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    setSuccess("");

    if (form.new_password !== form.confirm_password) {
      setError("New password and confirmation do not match.");
      return;
    }
    if (form.current_password === form.new_password) {
      setError("Choose a password different from your current password.");
      return;
    }

    setBusy(true);
    try {
      const { data } = await api.post("/auth/change-password", {
        current_password: form.current_password,
        new_password: form.new_password,
      });
      setSuccess(data.message || "Password updated successfully.");
      setForm({
        current_password: "",
        new_password: "",
        confirm_password: "",
      });
    } catch (err) {
      const detail = err?.response?.data?.detail;
      setError(typeof detail === "string" ? detail : "Password update failed.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="mx-auto max-w-4xl px-5 py-12 lg:px-8">
      <div className="mb-8">
        <p className="eyebrow">Account settings</p>
        <h1 className="mt-4 text-3xl font-bold text-white">My Profile</h1>
        <p className="mt-2 text-slate-400">
          View your account details and manage your password.
        </p>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <section className="rounded-2xl border border-white/10 bg-slate-900/70 p-6">
          <div className="mb-6 flex items-center gap-3">
            <span className="flex h-11 w-11 items-center justify-center rounded-xl bg-cyan-400/10 text-cyan-300">
              <UserRound size={22} />
            </span>
            <h2 className="text-lg font-semibold text-white">Profile details</h2>
          </div>
          <dl className="space-y-5">
            <div>
              <dt className="text-sm text-slate-400">Full name</dt>
              <dd className="mt-1 font-semibold text-white">{user?.name || "—"}</dd>
            </div>
            <div>
              <dt className="text-sm text-slate-400">Email address</dt>
              <dd className="mt-1 break-all font-semibold text-white">{user?.email || "—"}</dd>
            </div>
            <div>
              <dt className="text-sm text-slate-400">Account type</dt>
              <dd className="mt-1 flex items-center gap-2 font-semibold capitalize text-white">
                <ShieldCheck size={17} className="text-cyan-300" />
                {user?.role === "admin" ? "Administrator" : "User"}
              </dd>
            </div>
            <div>
              <dt className="text-sm text-slate-400">Member since</dt>
              <dd className="mt-1 font-semibold text-white">
                {user?.created_at ? new Date(user.created_at).toLocaleDateString() : "—"}
              </dd>
            </div>
          </dl>
        </section>

        {isDemo ? (
          <section className="rounded-2xl border border-white/10 bg-slate-900/70 p-6">
            <div className="flex items-center gap-3">
              <ShieldCheck size={22} className="text-cyan-300" />
              <h2 className="text-lg font-semibold text-white">Demo account protection</h2>
            </div>
            <p className="mt-4 text-sm leading-6 text-slate-400">
              Password changes are disabled for Demo User and Demo Admin accounts.
              Your demo credentials are managed by ParkEasy.
            </p>
          </section>
        ) : (
          <section className="rounded-2xl border border-white/10 bg-slate-900/70 p-6">
          <div className="mb-6 flex items-center gap-3">
            <span className="flex h-11 w-11 items-center justify-center rounded-xl bg-cyan-400/10 text-cyan-300">
              <KeyRound size={22} />
            </span>
            <h2 className="text-lg font-semibold text-white">Change password</h2>
          </div>

          {error && <div role="alert" className="form-error">{error}</div>}
          {success && <div role="status" className="form-success">{success}</div>}

          <form onSubmit={handleSubmit} className="space-y-4">
            {[
              ["current_password", "Current password", "current-password"],
              ["new_password", "New password", "new-password"],
              ["confirm_password", "Confirm new password", "new-password"],
            ].map(([name, label, autoComplete]) => (
              <label className="form-label" key={name}>
                {label}
                <input
                  className="mt-2 w-full rounded-xl border border-white/10 bg-slate-950 px-4 py-3 text-white outline-none focus:border-cyan-400"
                  name={name}
                  type="password"
                  autoComplete={autoComplete}
                  value={form[name]}
                  onChange={updateField}
                  minLength={8}
                  maxLength={128}
                  required
                />
              </label>
            ))}
            <button type="submit" className="btn-primary w-full justify-center" disabled={busy}>
              {busy ? "Updating..." : "Update password"}
            </button>
          </form>
        </section>
        )}
      </div>
    </section>
  );
}
