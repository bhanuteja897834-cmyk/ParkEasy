import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  ArrowRight,
  CalendarDays,
  CarFront,
  Clock3,
  MapPin,
  RefreshCw,
  XCircle,
  CheckCircle2,
  CircleParking,
} from "lucide-react";
import { useAuth } from "../context/useAuth";
import api from "../lib/api";
import AdminDashboard from "../components/AdminDashboard";

function getErrorMessage(error) {
  const detail = error.response?.data?.detail;
  return typeof detail === "string"
    ? detail
    : "Something went wrong. Please try again.";
}

function formatDate(value) {
  if (!value) return "Not available";

  return new Date(value).toLocaleString("en-IN", {
    dateStyle: "medium",
    timeStyle: "short",
  });
}

function StatusBadge({ status }) {
  const styles = {
    confirmed: "border-emerald-400/20 bg-emerald-400/10 text-emerald-300",
    completed: "border-slate-400/20 bg-slate-400/10 text-slate-300",
    cancelled: "border-red-400/20 bg-red-400/10 text-red-300",
    waiting: "border-amber-400/20 bg-amber-400/10 text-amber-300",
    notified: "border-cyan-400/20 bg-cyan-400/10 text-cyan-300",
    expired: "border-slate-400/20 bg-slate-400/10 text-slate-400",
  };

  return (
    <span
      className={`inline-flex rounded-full border px-3 py-1 text-xs font-semibold capitalize ${
        styles[status] || styles.completed
      }`}
    >
      {status}
    </span>
  );
}

function EmptyState({ icon: Icon, title, description, action }) {
  return (
    <div className="rounded-2xl border border-dashed border-white/10 bg-white/[0.02] px-5 py-12 text-center">
      <span className="mx-auto flex h-14 w-14 items-center justify-center rounded-2xl bg-cyan-400/10 text-cyan-400">
        <Icon size={26} />
      </span>
      <h3 className="mt-5 font-semibold text-white">{title}</h3>
      <p className="mx-auto mt-2 max-w-md text-sm leading-6 text-slate-400">
        {description}
      </p>
      {action}
    </div>
  );
}

export default function DashboardPage({ adminView = false }) {
  const { user } = useAuth();

  const [activeTab, setActiveTab] = useState("bookings");
  const [bookings, setBookings] = useState([]);
  const [waitingEntries, setWaitingEntries] = useState([]);
  const [loading, setLoading] = useState(true);
  const [bookingsError, setBookingsError] = useState("");
  const [waitingError, setWaitingError] = useState("");
  const [actionError, setActionError] = useState("");
  const [busyAction, setBusyAction] = useState("");

  const loadDashboardData = useCallback(async () => {
    if (adminView) return;

    const [bookingResult, waitingResult] = await Promise.allSettled([
      api.get("/bookings/me"),
      api.get("/waiting-list/me"),
    ]);

    if (bookingResult.status === "fulfilled") {
      setBookings(
        Array.isArray(bookingResult.value.data)
          ? bookingResult.value.data
          : [],
      );
      setBookingsError("");
    } else {
      setBookingsError(getErrorMessage(bookingResult.reason));
    }

    if (waitingResult.status === "fulfilled") {
      setWaitingEntries(
        Array.isArray(waitingResult.value.data)
          ? waitingResult.value.data
          : [],
      );
      setWaitingError("");
    } else {
      setWaitingError(getErrorMessage(waitingResult.reason));
    }

    setLoading(false);
  }, [adminView]);

  useEffect(() => {
    if (adminView) return undefined;

    let active = true;

    Promise.allSettled([
      api.get("/bookings/me"),
      api.get("/waiting-list/me"),
    ]).then(([bookingResult, waitingResult]) => {
      if (!active) return;

      if (bookingResult.status === "fulfilled") {
        setBookings(
          Array.isArray(bookingResult.value.data)
            ? bookingResult.value.data
            : [],
        );
        setBookingsError("");
      } else {
        setBookingsError(getErrorMessage(bookingResult.reason));
      }

      if (waitingResult.status === "fulfilled") {
        setWaitingEntries(
          Array.isArray(waitingResult.value.data)
            ? waitingResult.value.data
            : [],
        );
        setWaitingError("");
      } else {
        setWaitingError(getErrorMessage(waitingResult.reason));
      }

      setLoading(false);
    });

    return () => {
      active = false;
    };
  }, [adminView]);

  async function handleCancelBooking(booking) {
    const confirmed = window.confirm(
      `Cancel booking #${booking.id} for slot #${booking.slot_id}?`,
    );

    if (!confirmed) return;

    setBusyAction(`booking-${booking.id}`);
    setActionError("");

    try {
      await api.post(`/bookings/${booking.id}/cancel`);
      await loadDashboardData();
    } catch (error) {
      setActionError(getErrorMessage(error));
    } finally {
      setBusyAction("");
    }
  }

  async function handleCancelWaitingEntry(entry) {
    const confirmed = window.confirm(
      `Cancel waiting-list request #${entry.id}?`,
    );

    if (!confirmed) return;

    setBusyAction(`waiting-${entry.id}`);
    setActionError("");

    try {
      await api.post(`/waiting-list/${entry.id}/cancel`);
      await loadDashboardData();
    } catch (error) {
      setActionError(getErrorMessage(error));
    } finally {
      setBusyAction("");
    }
  }

  if (adminView) return <AdminDashboard />;

  const confirmedCount = bookings.filter(
    (booking) => booking.status === "confirmed",
  ).length;

  const waitingCount = waitingEntries.filter(
    (entry) => entry.status === "waiting",
  ).length;

  return (
    <section className="mx-auto max-w-7xl px-5 py-12 lg:px-8">
      <div className="rounded-3xl border border-white/10 bg-gradient-to-br from-cyan-400/10 via-slate-900 to-slate-900 p-8 sm:p-10">
        <p className="eyebrow">Your ParkEasy space</p>

        <h1 className="mt-4 text-3xl font-bold text-white sm:text-4xl">
          Welcome
          {user?.name ? `, ${user.name.split(" ")[0]}` : ""}.
        </h1>

        <p className="mt-3 max-w-2xl leading-7 text-slate-400">
          Manage your parking reservations, track waiting-list requests, and
          keep your journeys organised.
        </p>

        <Link
          to="/parking"
          className="mt-6 inline-flex items-center gap-2 rounded-xl bg-cyan-400 px-5 py-3 text-sm font-bold text-slate-950 transition hover:bg-cyan-300"
        >
          Find parking <ArrowRight size={17} />
        </Link>
      </div>

      <div className="mt-7 grid gap-4 sm:grid-cols-3">
        <div className="rounded-2xl border border-white/10 bg-white/[0.03] p-5">
          <CalendarDays className="text-cyan-400" size={22} />
          <p className="mt-4 text-2xl font-bold text-white">
            {loading ? "—" : bookings.length}
          </p>
          <p className="mt-1 text-sm text-slate-400">Total bookings</p>
        </div>

        <div className="rounded-2xl border border-white/10 bg-white/[0.03] p-5">
          <CheckCircle2 className="text-emerald-400" size={22} />
          <p className="mt-4 text-2xl font-bold text-white">
            {loading ? "—" : confirmedCount}
          </p>
          <p className="mt-1 text-sm text-slate-400">Confirmed bookings</p>
        </div>

        <div className="rounded-2xl border border-white/10 bg-white/[0.03] p-5">
          <Clock3 className="text-amber-400" size={22} />
          <p className="mt-4 text-2xl font-bold text-white">
            {loading ? "—" : waitingCount}
          </p>
          <p className="mt-1 text-sm text-slate-400">Active waiting requests</p>
        </div>
      </div>

      <div className="mt-10 flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-white">Your activity</h2>
          <p className="mt-1 text-sm text-slate-400">
            View and manage your parking activity.
          </p>
        </div>

        <button
          type="button"
          onClick={() => { setLoading(true); loadDashboardData(); }}
          disabled={loading}
          className="inline-flex items-center gap-2 rounded-xl border border-white/10 px-4 py-2.5 text-sm font-semibold text-slate-300 transition hover:border-cyan-400/40 hover:text-cyan-300 disabled:opacity-50"
        >
          <RefreshCw size={16} className={loading ? "animate-spin" : ""} />
          Refresh
        </button>
      </div>

      <div className="mt-5 flex gap-2 border-b border-white/10">
        <button
          type="button"
          onClick={() => setActiveTab("bookings")}
          className={`border-b-2 px-4 py-3 text-sm font-semibold transition ${
            activeTab === "bookings"
              ? "border-cyan-400 text-cyan-300"
              : "border-transparent text-slate-400 hover:text-white"
          }`}
        >
          <span className="inline-flex items-center gap-2">
            <CalendarDays size={17} /> My Bookings
          </span>
        </button>

        <button
          type="button"
          onClick={() => setActiveTab("waiting")}
          className={`border-b-2 px-4 py-3 text-sm font-semibold transition ${
            activeTab === "waiting"
              ? "border-cyan-400 text-cyan-300"
              : "border-transparent text-slate-400 hover:text-white"
          }`}
        >
          <span className="inline-flex items-center gap-2">
            <Clock3 size={17} /> Waiting List
          </span>
        </button>
      </div>

      {actionError && (
        <div className="mt-5 rounded-xl border border-red-400/20 bg-red-400/10 p-4 text-sm text-red-300">
          {actionError}
        </div>
      )}

      {loading ? (
        <div className="mt-6 rounded-2xl border border-white/10 bg-white/[0.02] p-10 text-center text-sm text-slate-400">
          <RefreshCw className="mx-auto mb-3 animate-spin text-cyan-400" size={23} />
          Loading your activity...
        </div>
      ) : activeTab === "bookings" ? (
        <div className="mt-6">
          {bookingsError ? (
            <div className="rounded-xl border border-red-400/20 bg-red-400/10 p-5 text-sm text-red-300">
              {bookingsError}
            </div>
          ) : bookings.length === 0 ? (
            <EmptyState
              icon={CarFront}
              title="No bookings yet"
              description="You haven't made a parking reservation. Explore available parking spaces to get started."
              action={
                <Link
                  to="/parking"
                  className="mt-5 inline-flex items-center gap-2 text-sm font-semibold text-cyan-300 hover:text-cyan-200"
                >
                  Explore parking <ArrowRight size={16} />
                </Link>
              }
            />
          ) : (
            <div className="grid gap-4">
              {bookings.map((booking) => (
                <article
                  key={booking.id}
                  className="rounded-2xl border border-white/10 bg-white/[0.03] p-5 sm:p-6"
                >
                  <div className="flex flex-wrap items-start justify-between gap-4">
                    <div className="flex items-center gap-3">
                      <span className="flex h-12 w-12 items-center justify-center rounded-xl bg-cyan-400/10 text-cyan-400">
                        <CircleParking size={24} />
                      </span>
                      <div>
                        <h3 className="font-semibold text-white">
                          Booking #{booking.id}
                        </h3>
                        <p className="mt-1 text-sm text-slate-400">
                          Parking slot #{booking.slot_id}
                        </p>
                      </div>
                    </div>

                    <StatusBadge status={booking.status} />
                  </div>

                  <div className="mt-5 grid gap-4 border-t border-white/10 pt-5 sm:grid-cols-2">
                    <div>
                      <p className="text-xs text-slate-500">Arrival</p>
                      <p className="mt-1 text-sm font-medium text-slate-200">
                        {formatDate(booking.start_time)}
                      </p>
                    </div>
                    <div>
                      <p className="text-xs text-slate-500">Departure</p>
                      <p className="mt-1 text-sm font-medium text-slate-200">
                        {formatDate(booking.end_time)}
                      </p>
                    </div>
                  </div>

                  {booking.status === "confirmed" && (
                    <div className="mt-5 flex justify-end">
                      <button
                        type="button"
                        onClick={() => handleCancelBooking(booking)}
                        disabled={busyAction === `booking-${booking.id}`}
                        className="inline-flex items-center gap-2 rounded-xl border border-red-400/20 px-4 py-2.5 text-sm font-semibold text-red-300 transition hover:bg-red-400/10 disabled:opacity-50"
                      >
                        <XCircle size={16} />
                        {busyAction === `booking-${booking.id}`
                          ? "Cancelling..."
                          : "Cancel booking"}
                      </button>
                    </div>
                  )}
                </article>
              ))}
            </div>
          )}
        </div>
      ) : (
        <div className="mt-6">
          {waitingError ? (
            <div className="rounded-xl border border-red-400/20 bg-red-400/10 p-5 text-sm text-red-300">
              {waitingError}
            </div>
          ) : waitingEntries.length === 0 ? (
            <EmptyState
              icon={Clock3}
              title="Your waiting list is empty"
              description="When a parking slot is already booked, you can join its waiting list and track your request here."
              action={
                <Link
                  to="/parking"
                  className="mt-5 inline-flex items-center gap-2 text-sm font-semibold text-cyan-300 hover:text-cyan-200"
                >
                  Find parking <ArrowRight size={16} />
                </Link>
              }
            />
          ) : (
            <div className="grid gap-4">
              {waitingEntries.map((entry) => (
                <article
                  key={entry.id}
                  className="rounded-2xl border border-white/10 bg-white/[0.03] p-5 sm:p-6"
                >
                  <div className="flex flex-wrap items-start justify-between gap-4">
                    <div className="flex items-center gap-3">
                      <span className="flex h-12 w-12 items-center justify-center rounded-xl bg-amber-400/10 text-amber-300">
                        <Clock3 size={23} />
                      </span>
                      <div>
                        <h3 className="font-semibold text-white">
                          Request #{entry.id}
                        </h3>
                        <p className="mt-1 text-sm text-slate-400">
                          Parking slot #{entry.slot_id}
                        </p>
                      </div>
                    </div>

                    <StatusBadge status={entry.status} />
                  </div>

                  <div className="mt-5 grid gap-4 border-t border-white/10 pt-5 sm:grid-cols-2">
                    <div>
                      <p className="text-xs text-slate-500">Requested arrival</p>
                      <p className="mt-1 text-sm font-medium text-slate-200">
                        {formatDate(entry.start_time)}
                      </p>
                    </div>
                    <div>
                      <p className="text-xs text-slate-500">Requested departure</p>
                      <p className="mt-1 text-sm font-medium text-slate-200">
                        {formatDate(entry.end_time)}
                      </p>
                    </div>
                  </div>

                  {entry.status === "notified" && (
                    <p className="mt-4 rounded-xl border border-cyan-400/20 bg-cyan-400/10 p-3 text-sm text-cyan-200">
                      Your waiting-list request was promoted to a booking.
                      Check the My Bookings tab for its confirmation.
                    </p>
                  )}

                  {entry.status === "waiting" && (
                    <div className="mt-5 flex justify-end">
                      <button
                        type="button"
                        onClick={() => handleCancelWaitingEntry(entry)}
                        disabled={busyAction === `waiting-${entry.id}`}
                        className="inline-flex items-center gap-2 rounded-xl border border-red-400/20 px-4 py-2.5 text-sm font-semibold text-red-300 transition hover:bg-red-400/10 disabled:opacity-50"
                      >
                        <XCircle size={16} />
                        {busyAction === `waiting-${entry.id}`
                          ? "Cancelling..."
                          : "Leave waiting list"}
                      </button>
                    </div>
                  )}
                </article>
              ))}
            </div>
          )}
        </div>
      )}

      <div className="mt-9 flex items-center gap-3 rounded-2xl border border-white/10 bg-white/[0.03] p-5">
        <span className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-cyan-400/10 text-cyan-400">
          <MapPin size={22} />
        </span>
        <div>
          <p className="font-semibold text-white">Your ParkEasy account</p>
          <p className="mt-1 text-sm text-slate-400">
            Signed in as {user?.email || "Loading profile..."}
          </p>
        </div>
      </div>
    </section>
  );
}
