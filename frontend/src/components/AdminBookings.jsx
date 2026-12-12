import { useEffect, useState } from "react";
import {
  CalendarDays,
  CarFront,
  ChevronLeft,
  ChevronRight,
  RefreshCw,
  UserRound,
} from "lucide-react";
import api from "../lib/api";

const PAGE_SIZE = 10;

function formatDate(value) {
  if (!value) return "—";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "—";

  return date.toLocaleString("en-IN", {
    dateStyle: "medium",
    timeStyle: "short",
  });
}

function getError(error) {
  const detail = error.response?.data?.detail;
  return typeof detail === "string"
    ? detail
    : "Unable to load bookings. Please try again.";
}

function Status({ value }) {
  const styles = {
    confirmed: "bg-emerald-400/10 text-emerald-300 border-emerald-400/20",
    completed: "bg-slate-400/10 text-slate-300 border-slate-400/20",
    cancelled: "bg-red-400/10 text-red-300 border-red-400/20",
  };

  return (
    <span className={`inline-flex rounded-full border px-3 py-1 text-xs font-semibold capitalize ${styles[value] || styles.completed}`}>
      {value}
    </span>
  );
}

export default function AdminBookings({ lots }) {
  const [bookings, setBookings] = useState([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(0);
  const [status, setStatus] = useState("all");
  const [lotId, setLotId] = useState("all");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;

    const params = {
      skip: page * PAGE_SIZE,
      limit: PAGE_SIZE,
    };

    if (status !== "all") params.status = status;
    if (lotId !== "all") params.lot_id = Number(lotId);

    api.get("/admin/bookings", { params })
      .then((response) => {
        if (!active) return;
        setBookings(Array.isArray(response.data.items) ? response.data.items : []);
        setTotal(Number(response.data.total || 0));
        setError("");
      })
      .catch((requestError) => {
        if (active) {
          setError(getError(requestError));
          setBookings([]);
          setTotal(0);
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, [page, status, lotId]);

  function changeFilter(setter, value) {
    setLoading(true);
    setPage(0);
    setter(value);
  }

  function refreshBookings() {
    setLoading(true);
    setError("");

    // Changing the page forces a fresh request.
    setPage((current) => current);
    const params = {
      skip: page * PAGE_SIZE,
      limit: PAGE_SIZE,
    };

    if (status !== "all") params.status = status;
    if (lotId !== "all") params.lot_id = Number(lotId);

    api.get("/admin/bookings", { params })
      .then((response) => {
        setBookings(Array.isArray(response.data.items) ? response.data.items : []);
        setTotal(Number(response.data.total || 0));
      })
      .catch((requestError) => setError(getError(requestError)))
      .finally(() => setLoading(false));
  }

  const totalPages = Math.ceil(total / PAGE_SIZE);
  const firstRecord = total === 0 ? 0 : page * PAGE_SIZE + 1;
  const lastRecord = Math.min((page + 1) * PAGE_SIZE, total);

  return (
    <section className="mt-7">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="eyebrow">Reservation management</p>
          <h2 className="mt-2 text-2xl font-bold text-white">
            All bookings
          </h2>
          <p className="mt-1 text-sm text-slate-400">
            Review reservations made by customers across your parking locations.
          </p>
        </div>

        <button
          type="button"
          onClick={refreshBookings}
          disabled={loading}
          className="inline-flex items-center gap-2 rounded-xl border border-white/10 px-4 py-3 text-sm font-semibold text-slate-200 hover:border-cyan-400/40 disabled:opacity-50"
        >
          <RefreshCw size={16} className={loading ? "animate-spin" : ""} />
          Refresh
        </button>
      </div>

      <div className="mt-6 grid gap-4 rounded-2xl border border-white/10 bg-white/[0.03] p-5 sm:grid-cols-2">
        <label className="text-sm font-medium text-slate-300">
          Booking status
          <select
            className="mt-2 w-full rounded-xl border border-white/10 bg-slate-950 px-4 py-3 text-sm text-white outline-none focus:border-cyan-400"
            value={status}
            onChange={(event) => changeFilter(setStatus, event.target.value)}
          >
            <option value="all">All statuses</option>
            <option value="confirmed">Confirmed</option>
            <option value="completed">Completed</option>
            <option value="cancelled">Cancelled</option>
          </select>
        </label>

        <label className="text-sm font-medium text-slate-300">
          Parking location
          <select
            className="mt-2 w-full rounded-xl border border-white/10 bg-slate-950 px-4 py-3 text-sm text-white outline-none focus:border-cyan-400"
            value={lotId}
            onChange={(event) => changeFilter(setLotId, event.target.value)}
          >
            <option value="all">All parking lots</option>
            {lots.map((lot) => (
              <option key={lot.id} value={lot.id}>
                {lot.name}
              </option>
            ))}
          </select>
        </label>
      </div>

      {error && (
        <div className="mt-5 rounded-xl border border-red-400/20 bg-red-400/10 p-4 text-sm text-red-300">
          {error}
        </div>
      )}

      <div className="mt-6 flex flex-wrap items-center justify-between gap-2">
        <h3 className="font-semibold text-white">Reservation records</h3>
        <span className="text-sm text-slate-400">
          {loading ? "Loading..." : `${total} total bookings`}
        </span>
      </div>

      {loading ? (
        <div className="mt-5 flex items-center justify-center gap-3 rounded-2xl border border-white/10 p-12 text-sm text-slate-400">
          <RefreshCw className="animate-spin text-cyan-400" size={20} />
          Loading booking records...
        </div>
      ) : bookings.length === 0 ? (
        <div className="mt-5 rounded-2xl border border-dashed border-white/10 p-12 text-center">
          <CalendarDays className="mx-auto text-cyan-400" size={32} />
          <h3 className="mt-4 font-semibold text-white">No bookings found</h3>
          <p className="mt-2 text-sm text-slate-400">
            No reservations match the selected filters.
          </p>
        </div>
      ) : (
        <>
          <div className="mt-5 space-y-4">
            {bookings.map((booking) => (
              <article
                key={booking.id}
                className="rounded-2xl border border-white/10 bg-white/[0.03] p-5 sm:p-6"
              >
                <div className="flex flex-wrap items-start justify-between gap-4">
                  <div>
                    <div className="flex flex-wrap items-center gap-3">
                      <h4 className="text-lg font-bold text-white">
                        Booking #{booking.id}
                      </h4>
                      <Status value={booking.status} />
                    </div>
                    <p className="mt-2 text-xs text-slate-500">
                      Created {formatDate(booking.created_at)}
                    </p>
                  </div>
                  <span className="text-xs text-slate-500">
                    Customer ID: {booking.user_id}
                  </span>
                </div>

                <div className="mt-5 grid gap-5 border-t border-white/10 pt-5 md:grid-cols-2">
                  <div>
                    <p className="flex items-center gap-2 text-sm font-semibold text-slate-200">
                      <UserRound size={16} className="text-cyan-400" />
                      Customer details
                    </p>
                    <p className="mt-3 text-sm font-medium text-white">
                      {booking.customer_name}
                    </p>
                    <p className="mt-1 break-all text-sm text-slate-400">
                      {booking.customer_email}
                    </p>
                  </div>

                  <div>
                    <p className="flex items-center gap-2 text-sm font-semibold text-slate-200">
                      <CarFront size={17} className="text-cyan-400" />
                      Parking details
                    </p>
                    <p className="mt-3 text-sm font-medium text-white">
                      {booking.lot_name}
                    </p>
                    <p className="mt-1 text-sm text-slate-400">
                      {booking.slot_number} · {booking.slot_type}
                    </p>
                    <p className="mt-1 text-xs text-slate-500">
                      {booking.lot_address}
                    </p>
                  </div>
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
              </article>
            ))}
          </div>

          <div className="mt-6 flex flex-wrap items-center justify-between gap-4">
            <p className="text-sm text-slate-400">
              Showing {firstRecord}–{lastRecord} of {total}
            </p>

            <div className="flex items-center gap-3">
              <button
                type="button"
                disabled={page === 0 || loading}
                onClick={() => {
                  setLoading(true);
                  setPage((current) => Math.max(0, current - 1));
                }}
                className="inline-flex items-center gap-1 rounded-lg border border-white/10 px-3 py-2 text-sm text-slate-300 hover:text-cyan-300 disabled:opacity-40"
              >
                <ChevronLeft size={17} />
                Previous
              </button>

              <span className="text-sm text-slate-400">
                {page + 1} / {Math.max(1, totalPages)}
              </span>

              <button
                type="button"
                disabled={page + 1 >= totalPages || loading}
                onClick={() => {
                  setLoading(true);
                  setPage((current) => current + 1);
                }}
                className="inline-flex items-center gap-1 rounded-lg border border-white/10 px-3 py-2 text-sm text-slate-300 hover:text-cyan-300 disabled:opacity-40"
              >
                Next
                <ChevronRight size={17} />
              </button>
            </div>
          </div>
        </>
      )}
    </section>
  );
}
