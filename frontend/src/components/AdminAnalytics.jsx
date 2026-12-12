import { useState } from "react";
import {
  Activity,
  BarChart3,
  Clock3,
  RefreshCw,
  TrendingUp,
} from "lucide-react";
import api from "../lib/api";

function getCurrentHour() {
  const date = new Date();
  date.setMinutes(0, 0, 0);

  const pad = (value) => String(value).padStart(2, "0");

  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}T${pad(date.getHours())}:00`;
}

function formatHour(value) {
  return new Date(value).toLocaleTimeString("en-IN", {
    hour: "2-digit",
    minute: "2-digit",
  });
}

function errorMessage(error) {
  const detail = error.response?.data?.detail;

  if (typeof detail === "string") return detail;
  return "Unable to load analytics. Please try again.";
}

export default function AdminAnalytics({ lots }) {
  const [lotId, setLotId] = useState(
    lots.length ? String(lots[0].id) : "",
  );
  const [startTime, setStartTime] = useState(getCurrentHour);
  const [hourlyData, setHourlyData] = useState([]);
  const [peakData, setPeakData] = useState([]);
  const [totalOccupiedHours, setTotalOccupiedHours] = useState(null);
  const [loading, setLoading] = useState(false);
  const [loaded, setLoaded] = useState(false);
  const [error, setError] = useState("");

  const maxOccupancy = Math.max(
    1,
    ...hourlyData.map((item) => item.occupied_slots || 0),
  );

  async function loadAnalytics(event) {
    event.preventDefault();

    if (!lotId) {
      setError("Select a parking lot first.");
      return;
    }

    const start = new Date(startTime);

    if (
      Number.isNaN(start.getTime()) ||
      start.getMinutes() !== 0 ||
      start.getSeconds() !== 0 ||
      start.getMilliseconds() !== 0
    ) {
      setError("Select a valid start time aligned to a full hour.");
      return;
    }

    setLoading(true);
    setError("");
    setLoaded(false);

        const offsetMinutes = -start.getTimezoneOffset();
    const offsetSign = offsetMinutes >= 0 ? "+" : "-";
    const absoluteOffset = Math.abs(offsetMinutes);
    const pad = (value) => String(value).padStart(2, "0");

    const startISO =
      `${start.getFullYear()}-${pad(start.getMonth() + 1)}-${pad(start.getDate())}` +
      `T${pad(start.getHours())}:${pad(start.getMinutes())}:00` +
      `${offsetSign}${pad(Math.floor(absoluteOffset / 60))}:${pad(absoluteOffset % 60)}`;

    const occupancyParams = new URLSearchParams({
      start_time: startISO,
      start_hour: "0",
      end_hour: "24",
    });

    const peakParams = new URLSearchParams({
      start_time: startISO,
      limit: "10",
      algorithm: "merge",
    });

    try {
      const [occupancyResponse, peakResponse] = await Promise.all([
        api.get(
          `/analytics/parking-lots/${lotId}/occupancy?${occupancyParams}`,
        ),
        api.get(
          `/analytics/parking-lots/${lotId}/peak-hours?${peakParams}`,
        ),
      ]);

      const hourly = Array.isArray(
        occupancyResponse.data.hourly_occupancy,
      )
        ? occupancyResponse.data.hourly_occupancy
        : [];

      const peaks = Array.isArray(
        peakResponse.data.ranked_peak_hours,
      )
        ? peakResponse.data.ranked_peak_hours
        : [];

      setHourlyData(hourly);
      setPeakData(peaks);
      setTotalOccupiedHours(
        occupancyResponse.data.total_occupied_slot_hours ?? 0,
      );
      setLoaded(true);
    } catch (requestError) {
      setError(errorMessage(requestError));
      setHourlyData([]);
      setPeakData([]);
      setTotalOccupiedHours(null);
    } finally {
      setLoading(false);
    }
  }

  return (
    <section className="mt-7">
      <div>
        <p className="eyebrow">Reservation analytics</p>
        <h2 className="mt-2 text-2xl font-bold text-white">
          Occupancy and peak hours
        </h2>
        <p className="mt-1 max-w-2xl text-sm leading-6 text-slate-400">
          Analyse reservation-based parking occupancy over a 24-hour
          period and identify the busiest hours.
        </p>
      </div>

      <form
        onSubmit={loadAnalytics}
        className="mt-6 grid gap-4 rounded-2xl border border-white/10 bg-white/[0.03] p-5 md:grid-cols-3"
      >
        <label className="text-sm font-medium text-slate-300">
          Parking lot
          <select
            className="mt-2 w-full rounded-xl border border-white/10 bg-slate-950 px-4 py-3 text-sm text-white outline-none focus:border-cyan-400"
            value={lotId}
            onChange={(event) => setLotId(event.target.value)}
            disabled={!lots.length || loading}
            required
          >
            {lots.map((lot) => (
              <option key={lot.id} value={lot.id}>
                {lot.name}
              </option>
            ))}
          </select>
        </label>

        <label className="text-sm font-medium text-slate-300">
          Start date and hour
          <input
            type="datetime-local"
            step="3600"
            className="mt-2 w-full rounded-xl border border-white/10 bg-slate-950 px-4 py-3 text-sm text-white outline-none focus:border-cyan-400"
            value={startTime}
            onChange={(event) => setStartTime(event.target.value)}
            required
          />
        </label>

        <div className="flex items-end">
          <button
            type="submit"
            disabled={!lots.length || loading}
            className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-cyan-400 px-5 py-3 text-sm font-bold text-slate-950 transition hover:bg-cyan-300 disabled:opacity-50"
          >
            <RefreshCw
              size={17}
              className={loading ? "animate-spin" : ""}
            />
            {loading ? "Analysing..." : "Load analytics"}
          </button>
        </div>
      </form>

      {error && (
        <div className="mt-5 rounded-xl border border-red-400/20 bg-red-400/10 p-4 text-sm text-red-300">
          {error}
        </div>
      )}

      {!lots.length && (
        <div className="mt-5 rounded-xl border border-dashed border-white/10 p-8 text-center text-sm text-slate-400">
          Create a parking lot before viewing analytics.
        </div>
      )}

      {!loaded && !loading && !error && lots.length > 0 && (
        <div className="mt-6 rounded-2xl border border-dashed border-white/10 p-10 text-center">
          <BarChart3 className="mx-auto text-cyan-400" size={32} />
          <h3 className="mt-4 font-semibold text-white">
            Ready to analyse your parking data
          </h3>
          <p className="mt-2 text-sm text-slate-400">
            Select a location and a full-hour start time, then load
            the 24-hour reservation report.
          </p>
        </div>
      )}

      {loaded && (
        <>
          <div className="mt-6 grid gap-4 sm:grid-cols-3">
            <article className="rounded-2xl border border-white/10 bg-white/[0.03] p-5">
              <Activity className="text-cyan-400" size={22} />
              <p className="mt-4 text-2xl font-bold text-white">
                {hourlyData.length}
              </p>
              <p className="mt-1 text-sm text-slate-400">
                Hourly intervals
              </p>
            </article>

            <article className="rounded-2xl border border-white/10 bg-white/[0.03] p-5">
              <Clock3 className="text-cyan-400" size={22} />
              <p className="mt-4 text-2xl font-bold text-white">
                {totalOccupiedHours}
              </p>
              <p className="mt-1 text-sm text-slate-400">
                Occupied slot-hours
              </p>
            </article>

            <article className="rounded-2xl border border-white/10 bg-white/[0.03] p-5">
              <TrendingUp className="text-cyan-400" size={22} />
              <p className="mt-4 text-2xl font-bold text-white">
                {peakData.length}
              </p>
              <p className="mt-1 text-sm text-slate-400">
                Ranked peak-hour results
              </p>
            </article>
          </div>

          <article className="mt-5 rounded-2xl border border-white/10 bg-white/[0.03] p-5 sm:p-6">
            <h3 className="font-semibold text-white">
              Hourly occupancy
            </h3>
            <p className="mt-1 text-sm text-slate-400">
              Number of distinct reserved slots in each hourly interval.
            </p>

            {hourlyData.length === 0 ? (
              <p className="mt-8 text-center text-sm text-slate-400">
                No hourly occupancy data returned.
              </p>
            ) : (
              <>
                <div
                  className="mt-8 grid h-48 items-end gap-1"
                  style={{
                    gridTemplateColumns: `repeat(${hourlyData.length}, minmax(0, 1fr))`,
                  }}
                >
                  {hourlyData.map((item) => {
                    const count = Number(item.occupied_slots || 0);
                    const height = count
                      ? Math.max(5, (count / maxOccupancy) * 100)
                      : 2;

                    return (
                      <div
                        key={item.hour_index}
                        className="flex h-full flex-col items-center justify-end"
                        title={`${formatHour(item.start_time)} – ${count} occupied slots`}
                      >
                        <span className="mb-1 text-[10px] text-slate-400">
                          {count || ""}
                        </span>
                        <div
                          className="w-full rounded-t-sm bg-cyan-400 transition-all"
                          style={{ height: `${height}%` }}
                        />
                      </div>
                    );
                  })}
                </div>

                <div className="mt-3 flex justify-between border-t border-white/10 pt-3 text-[11px] text-slate-500">
                  <span>{formatHour(hourlyData[0].start_time)}</span>
                  <span>
                    {formatHour(
                      hourlyData[hourlyData.length - 1].end_time,
                    )}
                  </span>
                </div>
              </>
            )}
          </article>

          <article className="mt-5 rounded-2xl border border-white/10 bg-white/[0.03] p-5 sm:p-6">
            <h3 className="font-semibold text-white">
              Peak-hour ranking
            </h3>
            <p className="mt-1 text-sm text-slate-400">
              Highest reservation occupancy first, with earlier hours
              breaking ties.
            </p>

            {peakData.length === 0 ? (
              <p className="mt-8 text-center text-sm text-slate-400">
                No peak-hour results returned.
              </p>
            ) : (
              <div className="mt-5 space-y-3">
                {peakData.map((item, index) => (
                  <div
                    key={item.hour_index}
                    className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-white/10 bg-slate-950/50 p-4"
                  >
                    <div className="flex items-center gap-3">
                      <span className="flex h-9 w-9 items-center justify-center rounded-lg bg-cyan-400/10 text-sm font-bold text-cyan-300">
                        {index + 1}
                      </span>
                      <div>
                        <p className="text-sm font-semibold text-white">
                          {formatHour(item.start_time)}
                        </p>
                        <p className="text-xs text-slate-500">
                          Hour {item.hour_index}
                        </p>
                      </div>
                    </div>
                    <span className="text-sm font-bold text-cyan-300">
                      {item.occupied_slots} occupied slots
                    </span>
                  </div>
                ))}
              </div>
            )}
          </article>

          <p className="mt-4 text-xs leading-5 text-slate-500">
            These metrics are derived from confirmed reservation records,
            not live parking sensors or physical vehicle detection.
          </p>
        </>
      )}
    </section>
  );
}
