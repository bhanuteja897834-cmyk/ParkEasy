import { useEffect, useMemo, useState } from "react";
import {
  ArrowUpRight,
  CarFront,
  MapPin,
  Search,
  SlidersHorizontal,
  RefreshCw,
  ParkingSquare,
} from "lucide-react";
import { Link } from "react-router-dom";
import api from "../lib/api";

function formatRate(rate) {
  const value = Number(rate);

  if (!Number.isFinite(value)) return "Rate unavailable";

  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: 2,
  }).format(value);
}

function getErrorMessage(error) {
  const detail = error?.response?.data?.detail;

  return typeof detail === "string"
    ? detail
    : "We couldn't load parking locations. Please try again.";
}

export default function ParkingPage() {
  const [lots, setLots] = useState([]);
  const [search, setSearch] = useState("");
  const [sortBy, setSortBy] = useState("name");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  async function loadLots() {
    setError("");
    setLoading(true);

    try {
      const response = await api.get("/parking-lots", {
        params: { skip: 0, limit: 100 },
      });

      setLots(Array.isArray(response.data) ? response.data : []);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    let active = true;

    api
      .get("/parking-lots", { params: { skip: 0, limit: 100 } })
      .then(({ data }) => {
        if (active) setLots(Array.isArray(data) ? data : []);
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
  }, []);

  const filteredLots = useMemo(() => {
    const query = search.trim().toLowerCase();

    const result = lots.filter((lot) => {
      return (
        !query ||
        lot.name?.toLowerCase().includes(query) ||
        lot.address?.toLowerCase().includes(query)
      );
    });

    return result.sort((a, b) => {
      if (sortBy === "price-low") {
        return Number(a.hourly_rate) - Number(b.hourly_rate);
      }

      if (sortBy === "price-high") {
        return Number(b.hourly_rate) - Number(a.hourly_rate);
      }

      return (a.name || "").localeCompare(b.name || "");
    });
  }, [lots, search, sortBy]);

  return (
    <section className="mx-auto min-h-[75vh] max-w-7xl px-5 py-12 lg:px-8">
      <div className="relative overflow-hidden rounded-3xl border border-white/10 bg-gradient-to-br from-cyan-400/10 via-slate-900 to-slate-900 p-7 sm:p-10">
        <div className="pointer-events-none absolute -right-12 -top-20 h-64 w-64 rounded-full bg-cyan-400/10 blur-3xl" />

        <div className="relative max-w-2xl">
          <p className="eyebrow">PARKING DIRECTORY</p>
          <h1 className="mt-5 text-4xl font-bold tracking-tight text-white sm:text-5xl">
            Find your <span className="text-gradient">parking space.</span>
          </h1>
          <p className="mt-4 max-w-xl text-sm leading-7 text-slate-400 sm:text-base">
            Explore parking locations, compare hourly rates and choose a
            location that works for your journey.
          </p>
        </div>

        <div className="relative mt-8 grid gap-3 sm:grid-cols-[1fr_auto]">
          <label className="flex min-h-14 items-center gap-3 rounded-xl border border-white/10 bg-slate-950/80 px-4">
            <Search size={19} className="shrink-0 text-cyan-400" />
            <input
              type="search"
              value={search}
              onChange={(event) => setSearch(event.target.value)}
              placeholder="Search by parking name or address..."
              className="w-full bg-transparent text-sm text-white outline-none placeholder:text-slate-500"
              aria-label="Search parking locations"
            />
          </label>

          <label className="flex min-h-14 items-center gap-3 rounded-xl border border-white/10 bg-slate-950/80 px-4">
            <SlidersHorizontal size={17} className="text-cyan-400" />
            <select
              value={sortBy}
              onChange={(event) => setSortBy(event.target.value)}
              className="min-w-36 bg-transparent text-sm text-slate-200 outline-none"
              aria-label="Sort parking locations"
            >
              <option value="name" className="bg-slate-900">Name</option>
              <option value="price-low" className="bg-slate-900">Price: low to high</option>
              <option value="price-high" className="bg-slate-900">Price: high to low</option>
            </select>
          </label>
        </div>
      </div>

      <div className="mt-10 flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="text-xs font-semibold uppercase tracking-[0.16em] text-cyan-400">
            AVAILABLE LOCATIONS
          </p>
          <h2 className="mt-2 text-2xl font-bold text-white">
            Explore parking lots
          </h2>
          {!loading && (
            <p className="mt-2 text-sm text-slate-400">
              {filteredLots.length} {filteredLots.length === 1 ? "location" : "locations"} found
            </p>
          )}
        </div>

        <button
          type="button"
          onClick={loadLots}
          disabled={loading}
          className="btn-secondary"
        >
          <RefreshCw size={15} className={loading ? "animate-spin" : ""} />
          Refresh
        </button>
      </div>

      {loading && (
        <div className="mt-7 grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {[1, 2, 3].map((item) => (
            <div
              key={item}
              className="h-64 animate-pulse rounded-2xl border border-white/10 bg-slate-900/70"
            />
          ))}
        </div>
      )}

      {!loading && error && (
        <div className="mt-7 rounded-2xl border border-rose-400/20 bg-rose-400/5 p-6">
          <p role="alert" className="text-sm text-rose-300">{error}</p>
          <button type="button" onClick={loadLots} className="btn-primary mt-4">
            Try again
          </button>
        </div>
      )}

      {!loading && !error && filteredLots.length === 0 && (
        <div className="mt-7 rounded-2xl border border-white/10 bg-slate-900/60 px-6 py-14 text-center">
          <span className="mx-auto flex h-14 w-14 items-center justify-center rounded-2xl bg-cyan-400/10 text-cyan-400">
            <ParkingSquare size={27} />
          </span>
          <h3 className="mt-5 text-lg font-semibold text-white">
            {lots.length === 0 ? "No parking locations yet" : "No matching locations"}
          </h3>
          <p className="mx-auto mt-2 max-w-md text-sm leading-6 text-slate-400">
            {lots.length === 0
              ? "Parking locations added to ParkEasy will appear here."
              : "Try another parking name or address."}
          </p>
          {search && (
            <button
              type="button"
              onClick={() => setSearch("")}
              className="mt-5 text-sm font-semibold text-cyan-400 hover:text-cyan-300"
            >
              Clear search
            </button>
          )}
        </div>
      )}

      {!loading && !error && filteredLots.length > 0 && (
        <div className="mt-7 grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {filteredLots.map((lot) => (
            <article
              key={lot.id}
              className="group flex flex-col overflow-hidden rounded-2xl border border-white/10 bg-slate-900/70 transition duration-200 hover:-translate-y-1 hover:border-cyan-400/30 hover:shadow-xl hover:shadow-cyan-950/20"
            >
              <div className="relative flex h-36 items-center justify-center overflow-hidden border-b border-white/10 bg-gradient-to-br from-cyan-400/10 via-slate-900 to-slate-950">
                <div className="absolute inset-0 opacity-30 [background-image:linear-gradient(rgba(148,163,184,.16)_1px,transparent_1px),linear-gradient(90deg,rgba(148,163,184,.16)_1px,transparent_1px)] [background-size:25px_25px]" />
                <span className="relative flex h-16 w-16 items-center justify-center rounded-2xl border border-cyan-300/20 bg-slate-950/80 text-cyan-400 shadow-lg shadow-black/20">
                  <CarFront size={33} />
                </span>
                <span className="absolute right-4 top-4 rounded-full border border-white/10 bg-slate-950/70 px-3 py-1 text-[10px] font-semibold uppercase tracking-wider text-slate-300">
                  Parking lot
                </span>
              </div>

              <div className="flex flex-1 flex-col p-5">
                <h3 className="text-lg font-bold text-white transition group-hover:text-cyan-300">
                  {lot.name}
                </h3>

                <p className="mt-3 flex items-start gap-2 text-sm leading-6 text-slate-400">
                  <MapPin size={16} className="mt-1 shrink-0 text-cyan-400" />
                  <span>{lot.address}</span>
                </p>

                <div className="mt-5 flex items-end justify-between gap-3 border-t border-white/10 pt-4">
                  <div>
                    <p className="text-xs text-slate-500">Hourly rate</p>
                    <p className="mt-1 text-xl font-bold text-white">
                      {formatRate(lot.hourly_rate)}
                      <span className="ml-1 text-xs font-medium text-slate-400">/ hour</span>
                    </p>
                  </div>

                  <Link
                    to={`/parking/${lot.id}`}
                    className="btn-primary shrink-0"
                  >
                    View slots <ArrowUpRight size={16} />
                  </Link>
                </div>
              </div>
            </article>
          ))}
        </div>
      )}
    </section>
  );
}
