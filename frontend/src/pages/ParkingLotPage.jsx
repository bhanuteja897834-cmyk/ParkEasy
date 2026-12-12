import { useEffect, useState } from "react";
import {
  ArrowLeft,
  ArrowRight,
  CalendarClock,
  CarFront,
  CheckCircle2,
  Clock3,
  LoaderCircle,
  MapPin,
  ParkingSquare,
  ShieldCheck,
} from "lucide-react";
import { Link, useNavigate, useParams } from "react-router-dom";
import api from "../lib/api";
import { useAuth } from "../context/useAuth";

function toLocalInput(date) {
  const pad = (value) => String(value).padStart(2, "0");

  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}T${pad(date.getHours())}:${pad(date.getMinutes())}`;
}

function getInitialWindow() {
  const start = new Date();
  start.setMinutes(Math.ceil(start.getMinutes() / 30) * 30, 0, 0);
  start.setHours(start.getHours() + 1);

  const end = new Date(start);
  end.setHours(end.getHours() + 2);

  return {
    start: toLocalInput(start),
    end: toLocalInput(end),
  };
}

function formatRate(rate) {
  const value = Number(rate);

  if (!Number.isFinite(value)) return "—";

  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: 2,
  }).format(value);
}

function getErrorMessage(error) {
  const detail = error?.response?.data?.detail;

  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) return detail.map((item) => item.msg).join(", ");

  return "Something went wrong. Please try again.";
}

function slotTypeLabel(type) {
  return {
    standard: "Standard",
    compact: "Compact",
    accessible: "Accessible",
    electric: "Electric",
  }[type] || type;
}

export default function ParkingLotPage() {
  const { lotId } = useParams();
  const navigate = useNavigate();
  const { isAuthenticated, loading: authLoading } = useAuth();

  const [lot, setLot] = useState(null);
  const [inventory, setInventory] = useState([]);
  const [timeWindow, setTimeWindow] = useState(getInitialWindow);
  const [availableSlots, setAvailableSlots] = useState([]);
  const [availabilityWindow, setAvailabilityWindow] = useState(null);

  const [loading, setLoading] = useState(true);
  const [searching, setSearching] = useState(false);
  const [bookingSlotId, setBookingSlotId] = useState(null);

  const [error, setError] = useState("");
  const [bookingMessage, setBookingMessage] = useState("");
  const [bookingDetails, setBookingDetails] = useState(null);
  const [availabilityChecked, setAvailabilityChecked] = useState(false);

  useEffect(() => {
    let active = true;

    Promise.all([
      api.get(`/parking-lots/${lotId}`),
      api.get(`/parking-slots/by-lot/${lotId}`, {
        params: { skip: 0, limit: 100 },
      }),
    ])
      .then(([lotResponse, slotsResponse]) => {
        if (!active) return;

        setLot(lotResponse.data);
        setInventory(Array.isArray(slotsResponse.data) ? slotsResponse.data : []);
      })
      .catch((err) => {
        if (!active) return;
        setError(getErrorMessage(err));
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, [lotId]);

  function updateTimeWindow(field, value) {
    setTimeWindow((current) => ({
      ...current,
      [field]: value,
    }));
    setAvailabilityChecked(false);
    setAvailableSlots([]);
    setAvailabilityWindow(null);
    setBookingMessage("");
    setBookingDetails(null);
    setError("");
  }
  async function checkAvailability(event) {
    event.preventDefault();
    setError("");
    setBookingMessage("");
    setBookingDetails(null);
    setAvailabilityChecked(false);

    const start = new Date(timeWindow.start);
    const end = new Date(timeWindow.end);
    const now = new Date();

    if (Number.isNaN(start.getTime()) || Number.isNaN(end.getTime())) {
      setError("Please select valid arrival and departure times.");
      return;
    }

    if (start <= now) {
      setError("Arrival time must be in the future.");
      return;
    }

    if (end <= start) {
      setError("Departure time must be after arrival time.");
      return;
    }

    setSearching(true);

    try {
      const startISO = start.toISOString();
      const endISO = end.toISOString();

      const response = await api.get("/recommendations/parking-slots", {
        params: {
          start_time: startISO,
          end_time: endISO,
          limit: 50,
          lot_id: Number(lotId),
        },
      });

      setAvailableSlots(Array.isArray(response.data) ? response.data : []);
      setAvailabilityWindow({
        start_time: startISO,
        end_time: endISO,
      });
      setAvailabilityChecked(true);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setSearching(false);
    }
  }

  async function reserveSlot(slot) {
    setBookingMessage("");
    setError("");

    if (authLoading) {
      setBookingMessage("Checking your account. Please try again shortly.");
      return;
    }

    if (!isAuthenticated) {
      navigate("/login", {
        state: {
          from: {
            pathname: `/parking/${lotId}`,
          },
        },
      });
      return;
    }

    if (!availabilityWindow) {
      setError("Check availability again before reserving a slot.");
      return;
    }

    setBookingSlotId(slot.slot_id);

    try {
      const response = await api.post("/bookings", {
        slot_id: slot.slot_id,
        start_time: availabilityWindow.start_time,
        end_time: availabilityWindow.end_time,
      });

      setBookingDetails(response.data);
      setBookingMessage(
        `Booking confirmed! Your reservation ID is #${response.data.id}.`,
      );
      setAvailableSlots((current) =>
        current.filter((item) => item.slot_id !== slot.slot_id),
      );
    } catch (err) {
      if (err?.response?.status === 401) {
        navigate("/login", {
          state: {
            from: {
              pathname: `/parking/${lotId}`,
            },
          },
        });
        return;
      }

      setError(getErrorMessage(err));
    } finally {
      setBookingSlotId(null);
    }
  }

  const inventoryByType = inventory.reduce((counts, slot) => {
    counts[slot.slot_type] = (counts[slot.slot_type] || 0) + 1;
    return counts;
  }, {});

  if (loading) {
    return (
      <section className="mx-auto flex min-h-[65vh] max-w-7xl items-center justify-center px-5">
        <div className="flex items-center gap-3 text-slate-400">
          <LoaderCircle className="animate-spin text-cyan-400" size={22} />
          Loading parking lot...
        </div>
      </section>
    );
  }

  if (error && !lot) {
    return (
      <section className="mx-auto min-h-[65vh] max-w-7xl px-5 py-16">
        <Link to="/parking" className="mb-8 inline-flex items-center gap-2 text-sm text-cyan-400">
          <ArrowLeft size={16} /> Back to parking
        </Link>
        <div role="alert" className="rounded-2xl border border-rose-400/20 bg-rose-400/5 p-6 text-rose-300">
          {error}
        </div>
      </section>
    );
  }

  if (!lot) return null;

  return (
    <section className="mx-auto min-h-[75vh] max-w-7xl px-5 py-10 lg:px-8">
      <Link
        to="/parking"
        className="inline-flex items-center gap-2 text-sm font-semibold text-slate-400 transition hover:text-cyan-400"
      >
        <ArrowLeft size={16} /> Back to parking locations
      </Link>

      <div className="mt-7 grid gap-7 lg:grid-cols-[1.05fr_0.95fr]">
        <div>
          <div className="rounded-3xl border border-white/10 bg-gradient-to-br from-cyan-400/10 via-slate-900 to-slate-900 p-7 sm:p-9">
            <p className="eyebrow">PARKING LOCATION</p>
            <h1 className="mt-5 text-3xl font-bold tracking-tight text-white sm:text-4xl">
              {lot.name}
            </h1>
            <p className="mt-4 flex items-start gap-2 text-sm leading-7 text-slate-400">
              <MapPin size={18} className="mt-1 shrink-0 text-cyan-400" />
              {lot.address}
            </p>

            <div className="mt-7 flex flex-wrap gap-3">
              <div className="rounded-xl border border-white/10 bg-slate-950/60 px-4 py-3">
                <p className="text-xs text-slate-500">Hourly rate</p>
                <p className="mt-1 text-xl font-bold text-white">
                  {formatRate(lot.hourly_rate)}
                  <span className="ml-1 text-xs font-medium text-slate-400">/ hour</span>
                </p>
              </div>
              <div className="rounded-xl border border-white/10 bg-slate-950/60 px-4 py-3">
                <p className="text-xs text-slate-500">Registered spaces</p>
                <p className="mt-1 text-xl font-bold text-white">
                  {inventory.length}
                </p>
              </div>
            </div>
          </div>

          <div className="mt-5 rounded-2xl border border-white/10 bg-slate-900/60 p-6">
            <div className="flex items-center gap-3">
              <ParkingSquare className="text-cyan-400" size={21} />
              <h2 className="font-semibold text-white">Parking inventory</h2>
            </div>

            {inventory.length === 0 ? (
              <p className="mt-4 text-sm leading-6 text-slate-400">
                No parking spaces have been configured for this location yet.
              </p>
            ) : (
              <div className="mt-5 grid grid-cols-2 gap-3 sm:grid-cols-4">
                {Object.entries(inventoryByType).map(([type, count]) => (
                  <div key={type} className="rounded-xl border border-white/10 bg-slate-950/60 p-3">
                    <p className="text-xl font-bold text-white">{count}</p>
                    <p className="mt-1 text-xs text-slate-400">{slotTypeLabel(type)}</p>
                  </div>
                ))}
              </div>
            )}

            <p className="mt-4 text-xs leading-5 text-slate-500">
              These are registered spaces, not live availability. Availability
              is checked for your selected time window.
            </p>
          </div>
        </div>

        <div className="rounded-3xl border border-white/10 bg-slate-900/70 p-6 sm:p-8">
          <div className="flex items-center gap-3">
            <CalendarClock size={22} className="text-cyan-400" />
            <div>
              <p className="text-xs font-semibold uppercase tracking-[0.15em] text-cyan-400">
                CHECK AVAILABILITY
              </p>
              <h2 className="mt-1 text-xl font-bold text-white">
                When do you need parking?
              </h2>
            </div>
          </div>

          <form onSubmit={checkAvailability} className="mt-7 space-y-5">
            <label className="form-label">
              Arrival time
              <span className="input-wrap mt-2">
                <Clock3 size={18} />
                <input
                  type="datetime-local"
                  value={timeWindow.start}
                  min={toLocalInput(new Date())}
                  onChange={(event) => updateTimeWindow("start", event.target.value)}
                  required
                />
              </span>
            </label>

            <label className="form-label">
              Departure time
              <span className="input-wrap mt-2">
                <Clock3 size={18} />
                <input
                  type="datetime-local"
                  value={timeWindow.end}
                  min={timeWindow.start}
                  onChange={(event) => updateTimeWindow("end", event.target.value)}
                  required
                />
              </span>
            </label>

            <button
              type="submit"
              disabled={searching}
              className="btn-primary w-full justify-center py-3.5 disabled:cursor-not-allowed disabled:opacity-60"
            >
              {searching ? (
                <>
                  <LoaderCircle size={17} className="animate-spin" />
                  Checking spaces...
                </>
              ) : (
                <>
                  Find available spaces <ArrowRight size={17} />
                </>
              )}
            </button>
          </form>

          {error && (
            <div role="alert" className="form-error mt-5 p-3">
              {error}
            </div>
          )}

          {bookingMessage && (
            <div role="status" className="form-success mt-5 p-3">
              {bookingMessage}
            </div>
          )}

          {bookingDetails && (
            <div className="mt-4 rounded-xl border border-emerald-400/20 bg-emerald-400/5 p-4">
              <div className="flex items-center gap-2 text-emerald-300">
                <CheckCircle2 size={18} />
                <span className="font-semibold">Reservation confirmed</span>
              </div>
              <p className="mt-2 text-sm text-slate-300">
                Booking #{bookingDetails.id} · Slot ID {bookingDetails.slot_id}
              </p>
              <Link
                to="/dashboard"
                className="mt-3 inline-flex items-center gap-2 text-sm font-semibold text-cyan-400 hover:text-cyan-300"
              >
                Go to dashboard <ArrowRight size={15} />
              </Link>
            </div>
          )}

          {availabilityChecked && (
            <div className="mt-7 border-t border-white/10 pt-6">
              <div className="flex items-center justify-between gap-3">
                <h3 className="font-semibold text-white">Available spaces</h3>
                <span className="rounded-full bg-cyan-400/10 px-3 py-1 text-xs font-semibold text-cyan-300">
                  {availableSlots.length} found
                </span>
              </div>

              {availableSlots.length === 0 ? (
                <div className="mt-4 rounded-xl border border-white/10 bg-slate-950/50 p-5 text-center">
                  <CarFront className="mx-auto text-slate-500" size={28} />
                  <p className="mt-3 text-sm font-semibold text-white">
                    No spaces available for this time
                  </p>
                  <p className="mt-1 text-xs leading-5 text-slate-400">
                    Try a different arrival or departure time.
                  </p>
                </div>
              ) : (
                <div className="mt-4 space-y-3">
                  {availableSlots.map((slot) => (
                    <div
                      key={slot.slot_id}
                      className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-white/10 bg-slate-950/50 p-4"
                    >
                      <div>
                        <div className="flex items-center gap-2">
                          <span className="text-lg font-bold text-white">
                            {slot.slot_number}
                          </span>
                          <span className="rounded-full bg-emerald-400/10 px-2.5 py-1 text-[10px] font-semibold text-emerald-300">
                            Available
                          </span>
                        </div>
                        <p className="mt-1 text-xs text-slate-400">
                          {slotTypeLabel(slot.slot_type)}
                        </p>
                        <p className="mt-2 text-sm font-semibold text-cyan-300">
                          {formatRate(slot.hourly_rate)} / hour
                        </p>
                      </div>

                      <button
                        type="button"
                        onClick={() => reserveSlot(slot)}
                        disabled={bookingSlotId !== null}
                        className="btn-primary shrink-0 disabled:cursor-not-allowed disabled:opacity-60"
                      >
                        {bookingSlotId === slot.slot_id ? "Reserving..." : "Reserve"}
                      </button>
                    </div>
                  ))}
                </div>
              )}

              <p className="mt-4 flex items-start gap-2 text-xs leading-5 text-slate-500">
                <ShieldCheck size={15} className="mt-0.5 shrink-0 text-cyan-400" />
                Spaces are checked against confirmed bookings for your selected
                time window. The server verifies availability again when you reserve.
              </p>
            </div>
          )}
        </div>
      </div>
    </section>
  );
}
