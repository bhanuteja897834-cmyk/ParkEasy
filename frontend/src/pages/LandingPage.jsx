 import {
  ArrowRight,
  CheckCircle2,
  Clock3,
  MapPin,
  Navigation,
  ParkingSquare,
  ShieldCheck,
  Zap,
} from "lucide-react";
import { Link } from "react-router-dom";

const features = [
  {
    icon: MapPin,
    title: "Discover nearby parking",
    description: "Browse parking locations and find the right space for your destination.",
  },
  {
    icon: Clock3,
    title: "Reserve in advance",
    description: "Choose your time window and secure a parking slot before you arrive.",
  },
  {
    icon: ShieldCheck,
    title: "Reliable reservations",
    description: "Protected booking windows help prevent double reservations.",
  },
  {
    icon: Navigation,
    title: "Navigate with ease",
    description: "Explore indoor parking routes and reach your selected parking area.",
  },
];

const demoSlots = [
  { name: "A-01", type: "Standard", status: "Available" },
  { name: "A-02", type: "Electric", status: "Available" },
  { name: "A-03", type: "Compact", status: "Reserved" },
  { name: "A-04", type: "Standard", status: "Available" },
];

export default function LandingPage() {
  return (
    <>
      <section className="relative isolate overflow-hidden">
        <div className="hero-glow hero-glow-one" />
        <div className="hero-glow hero-glow-two" />

        <div className="relative mx-auto grid max-w-7xl items-center gap-14 px-5 py-20 sm:py-24 lg:grid-cols-[1.05fr_0.95fr] lg:px-8 lg:py-28">
          <div className="max-w-2xl">
            <div className="eyebrow">
              <span className="h-2 w-2 rounded-full bg-cyan-400" />
              Smarter parking starts here
            </div>

            <h1 className="mt-7 text-5xl font-bold leading-[1.08] tracking-tight text-white sm:text-6xl lg:text-[4.35rem]">
              Your parking.
              <br />
              <span className="text-gradient">Your time.</span>
              <br />
              Your way.
            </h1>

            <p className="mt-7 max-w-xl text-base leading-8 text-slate-400 sm:text-lg">
              Find the right parking space, reserve it in advance, and arrive
              with confidence. Less searching, more moving.
            </p>

            <div className="mt-9 flex flex-col gap-3 sm:flex-row">
              <Link to="/register" className="btn-primary px-7 py-3.5 text-base">
                Find your parking
                <ArrowRight size={18} />
              </Link>
              <Link to="/login" className="btn-secondary justify-center px-7 py-3.5 text-base">
                I already have an account
              </Link>
            </div>

            <div className="mt-10 flex flex-wrap gap-x-7 gap-y-3 text-sm text-slate-400">
              <span className="flex items-center gap-2">
                <CheckCircle2 size={16} className="text-cyan-400" />
                Easy reservations
              </span>
              <span className="flex items-center gap-2">
                <CheckCircle2 size={16} className="text-cyan-400" />
                Clear availability
              </span>
              <span className="flex items-center gap-2">
                <CheckCircle2 size={16} className="text-cyan-400" />
                Simple navigation
              </span>
            </div>
          </div>

          <div className="relative mx-auto w-full max-w-xl">
            <div className="absolute -inset-5 rounded-[2rem] bg-cyan-500/10 blur-3xl" />
            <div className="relative overflow-hidden rounded-3xl border border-white/10 bg-slate-900/90 p-5 shadow-2xl shadow-black/40 sm:p-7">
              <div className="flex items-center justify-between gap-3">
                <div>
                  <p className="text-xs font-semibold uppercase tracking-[0.18em] text-cyan-400">
                    Live parking preview
                  </p>
                  <h2 className="mt-2 text-xl font-bold text-white">Central Parking</h2>
                  <p className="mt-1 flex items-center gap-1.5 text-sm text-slate-400">
                    <MapPin size={14} />
                    Dhanbad, Jharkhand
                  </p>
                </div>
                <span className="flex h-11 w-11 items-center justify-center rounded-2xl bg-cyan-400/10 text-cyan-400">
                  <ParkingSquare size={23} />
                </span>
              </div>

              <div className="mt-7 rounded-2xl border border-white/10 bg-slate-950 p-4">
                <div className="mb-4 flex items-center justify-between">
                  <span className="text-sm font-semibold text-slate-200">Parking floor A</span>
                  <span className="text-xs text-slate-500">Slot overview</span>
                </div>
                <div className="grid grid-cols-2 gap-3">
                  {demoSlots.map((slot) => (
                    <div
                      key={slot.name}
                      className={`rounded-xl border p-4 ${
                        slot.status === "Available"
                          ? "border-cyan-400/20 bg-cyan-400/[0.07]"
                          : "border-slate-700 bg-slate-800/60"
                      }`}
                    >
                      <div className="flex items-center justify-between">
                        <span className="text-base font-bold text-white">{slot.name}</span>
                        <span className={`h-2.5 w-2.5 rounded-full ${
                          slot.status === "Available" ? "bg-emerald-400" : "bg-slate-500"
                        }`} />
                      </div>
                      <p className="mt-2 text-xs text-slate-400">{slot.type}</p>
                      <p className={`mt-3 text-xs font-semibold ${
                        slot.status === "Available" ? "text-emerald-400" : "text-slate-500"
                      }`}>
                        {slot.status}
                      </p>
                    </div>
                  ))}
                </div>
                <div className="mt-4 flex items-center justify-between border-t border-white/10 pt-4">
                  <span className="text-xs text-slate-400">Illustrative slot layout</span>
                  <span className="flex items-center gap-1.5 text-xs font-semibold text-cyan-400">
                    <Zap size={13} />
                    Smart booking
                  </span>
                </div>
              </div>

              <div className="mt-4 grid grid-cols-2 gap-3">
                <div className="rounded-2xl border border-white/10 bg-white/[0.03] p-4">
                  <p className="text-xs text-slate-400">Reservation</p>
                  <p className="mt-1 text-lg font-bold text-white">Simple</p>
                </div>
                <div className="rounded-2xl border border-white/10 bg-white/[0.03] p-4">
                  <p className="text-xs text-slate-400">Arrival</p>
                  <p className="mt-1 text-lg font-bold text-white">Stress-free</p>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      <section id="features" className="border-t border-white/10 bg-slate-900/40">
        <div className="mx-auto max-w-7xl px-5 py-20 lg:px-8">
          <div className="mx-auto max-w-2xl text-center">
            <p className="eyebrow justify-center">Everything in one place</p>
            <h2 className="mt-5 text-3xl font-bold tracking-tight text-white sm:text-4xl">
              Parking should be the easy part.
            </h2>
            <p className="mt-4 leading-7 text-slate-400">
              From discovering a location to reaching your reserved space,
              ParkEasy brings the essential parking experience together.
            </p>
          </div>

          <div className="mt-12 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {features.map(({ icon: Icon, title, description }) => (
              <article key={title} className="feature-card">
                <span className="flex h-11 w-11 items-center justify-center rounded-xl bg-cyan-400/10 text-cyan-400">
                  <Icon size={21} />
                </span>
                <h3 className="mt-5 text-lg font-semibold text-white">{title}</h3>
                <p className="mt-2 text-sm leading-6 text-slate-400">{description}</p>
              </article>
            ))}
          </div>
        </div>
      </section>

      <section className="mx-auto max-w-7xl px-5 py-20 lg:px-8">
        <div className="flex flex-col items-start justify-between gap-8 rounded-3xl border border-cyan-400/15 bg-gradient-to-br from-cyan-400/10 via-slate-900 to-slate-900 p-8 sm:p-12 lg:flex-row lg:items-center">
          <div className="max-w-2xl">
            <p className="text-sm font-semibold uppercase tracking-[0.18em] text-cyan-400">
              Ready when you are
            </p>
            <h2 className="mt-4 text-3xl font-bold text-white sm:text-4xl">
              Make your next parking experience easier.
            </h2>
            <p className="mt-4 leading-7 text-slate-400">
              Create your account and get started with ParkEasy.
            </p>
          </div>
          <Link to="/register" className="btn-primary shrink-0 px-7 py-3.5">
            Create an account
            <ArrowRight size={18} />
          </Link>
        </div>
      </section>
    </>
  );
}
