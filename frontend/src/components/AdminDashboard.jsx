import { useEffect, useState } from "react";
import {
  Activity, Building2, CalendarDays, CarFront, CheckCircle2,
  CircleParking, MapPin, Pencil, Plus, RefreshCw, Save, Trash2, X, Users,
} from "lucide-react";
import api from "../lib/api";
import AdminBookings from "./AdminBookings";
import AdminAnalytics from "./AdminAnalytics";

const lotDefaults = { name: "", address: "", hourly_rate: "30" };
const slotDefaults = { slot_number: "", slot_type: "standard" };
const inputClass =
  "mt-2 w-full rounded-xl border border-white/10 bg-slate-950 px-4 py-3 text-sm text-white outline-none focus:border-cyan-400";

function errorText(error) {
  const detail = error.response?.data?.detail;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) return detail.map((item) => item.msg).join(", ");
  return error.message || "Something went wrong.";
}

function money(value) {
  return Number(value || 0).toLocaleString("en-IN", {
    style: "currency", currency: "INR", minimumFractionDigits: 2,
  });
}

function Stat({ icon: Icon, label, value, detail }) {
  return (
    <article className="rounded-2xl border border-white/10 bg-white/[0.03] p-5">
      <div className="flex items-center justify-between">
        <p className="text-sm text-slate-400">{label}</p>
        <span className="rounded-xl bg-cyan-400/10 p-2.5 text-cyan-400">
          <Icon size={20} />
        </span>
      </div>
      <p className="mt-5 text-3xl font-bold text-white">{value ?? "—"}</p>
      <p className="mt-1 text-xs text-slate-500">{detail}</p>
    </article>
  );
}

export default function AdminDashboard() {
  const [tab, setTab] = useState("overview");
  const [stats, setStats] = useState(null);
  const [lots, setLots] = useState([]);
  const [slots, setSlots] = useState([]);
  const [lotId, setLotId] = useState("");
  const [loading, setLoading] = useState(true);
  const [slotsLoading, setSlotsLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [lotForm, setLotForm] = useState(null);
  const [slotForm, setSlotForm] = useState(null);

  useEffect(() => {
    let active = true;
    Promise.allSettled([
      api.get("/admin/dashboard"),
      api.get("/parking-lots?skip=0&limit=100"),
    ]).then(([statsResult, lotsResult]) => {
      if (!active) return;

      if (statsResult.status === "fulfilled") {
        setStats(statsResult.value.data);
      } else {
        setError(errorText(statsResult.reason));
      }

      if (lotsResult.status === "fulfilled") {
        const data = Array.isArray(lotsResult.value.data)
          ? lotsResult.value.data : [];
        setLots(data);
        if (data.length) setLotId(String(data[0].id));
        else setSlotsLoading(false);
      } else {
        setError(errorText(lotsResult.reason));
        setSlotsLoading(false);
      }
      setLoading(false);
    });

    return () => { active = false; };
  }, []);

  useEffect(() => {
    if (!lotId) return undefined;
    let active = true;

    api.get(`/parking-slots/by-lot/${lotId}?skip=0&limit=100`)
      .then((response) => {
        if (active) setSlots(Array.isArray(response.data) ? response.data : []);
      })
      .catch((requestError) => {
        if (active) setError(errorText(requestError));
      })
      .finally(() => {
        if (active) setSlotsLoading(false);
      });

    return () => { active = false; };
  }, [lotId]);

  async function refreshData() {
    const [statsResponse, lotsResponse] = await Promise.all([
      api.get("/admin/dashboard"),
      api.get("/parking-lots?skip=0&limit=100"),
    ]);
    setStats(statsResponse.data);
    const data = Array.isArray(lotsResponse.data) ? lotsResponse.data : [];
    setLots(data);
    return data;
  }

  async function refresh() {
    setRefreshing(true);
    setError("");
    try {
      const data = await refreshData();
      if (!data.some((lot) => String(lot.id) === lotId)) {
        setSlotsLoading(Boolean(data.length));
        setLotId(data.length ? String(data[0].id) : "");
        if (!data.length) setSlots([]);
      }
    } catch (requestError) {
      setError(errorText(requestError));
    } finally {
      setRefreshing(false);
    }
  }

  async function saveLot(event) {
    event.preventDefault();
    const payload = {
      name: lotForm.name.trim(),
      address: lotForm.address.trim(),
      hourly_rate: lotForm.hourly_rate,
    };
    const rate = Number(payload.hourly_rate);

    if (payload.name.length < 2 || payload.address.length < 5 ||
        !Number.isFinite(rate) || rate < 0) {
      setError("Enter a valid name, address and non-negative hourly rate.");
      return;
    }

    setSaving(true);
    setError("");
    setNotice("");
    try {
      const response = lotForm.id
        ? await api.patch(`/parking-lots/${lotForm.id}`, payload)
        : await api.post("/parking-lots", payload);

      await refreshData();
      setLotForm(null);
      if (!lotForm.id && response.data?.id) {
        setSlotsLoading(true);
        setLotId(String(response.data.id));
      }
      setNotice(lotForm.id ? "Parking lot updated." : "Parking lot created.");
    } catch (requestError) {
      setError(errorText(requestError));
    } finally {
      setSaving(false);
    }
  }

  async function deleteLot(lot) {
    if (!window.confirm(`Delete "${lot.name}"? Existing history is protected.`)) return;
    setSaving(true);
    setError("");
    setNotice("");
    try {
      await api.delete(`/parking-lots/${lot.id}`);
      const data = await refreshData();
      if (String(lot.id) === lotId) {
        setSlots([]);
        setSlotsLoading(Boolean(data.length));
        setLotId(data.length ? String(data[0].id) : "");
      }
      setNotice("Parking lot deleted.");
    } catch (requestError) {
      setError(errorText(requestError));
    } finally {
      setSaving(false);
    }
  }

  async function saveSlot(event) {
    event.preventDefault();
    if (!lotId || !slotForm.slot_number.trim()) {
      setError("Select a lot and enter a slot number.");
      return;
    }

    setSaving(true);
    setError("");
    setNotice("");
    try {
      const payload = {
        slot_number: slotForm.slot_number.trim(),
        slot_type: slotForm.slot_type,
      };

      if (slotForm.id) {
        await api.patch(`/parking-slots/${slotForm.id}`, payload);
      } else {
        await api.post("/parking-slots", { ...payload, lot_id: Number(lotId) });
      }

      const response = await api.get(
        `/parking-slots/by-lot/${lotId}?skip=0&limit=100`,
      );
      setSlots(Array.isArray(response.data) ? response.data : []);
      await refreshData();
      setSlotForm(null);
      setNotice(slotForm.id ? "Parking slot updated." : "Parking slot created.");
    } catch (requestError) {
      setError(errorText(requestError));
    } finally {
      setSaving(false);
    }
  }

  async function deleteSlot(slot) {
    if (!window.confirm(`Delete slot "${slot.slot_number}"? Existing history is protected.`)) return;
    setSaving(true);
    setError("");
    setNotice("");
    try {
      await api.delete(`/parking-slots/${slot.id}`);
      const response = await api.get(
        `/parking-slots/by-lot/${lotId}?skip=0&limit=100`,
      );
      setSlots(Array.isArray(response.data) ? response.data : []);
      await refreshData();
      setNotice("Parking slot deleted.");
    } catch (requestError) {
      setError(errorText(requestError));
    } finally {
      setSaving(false);
    }
  }

  const currentLot = lots.find((lot) => String(lot.id) === lotId);
  const occupancy = Math.min(100, Math.max(0, Number(stats?.occupancy_percentage || 0)));
  const tabs = [
    ["overview", "Overview", Activity],
    ["lots", "Parking lots", Building2],
    ["slots", "Parking slots", CircleParking],
    ["analytics", "Analytics", Activity],
    ["bookings", "Bookings", CalendarDays],
  ];

  if (loading) {
    return (
      <div className="mx-auto max-w-7xl px-5 py-24 text-center text-slate-400">
        <RefreshCw className="mx-auto animate-spin text-cyan-400" size={30} />
        <p className="mt-4">Loading administration workspace...</p>
      </div>
    );
  }

  return (
    <section className="mx-auto max-w-7xl px-5 py-10 lg:px-8">
      <div className="rounded-3xl border border-white/10 bg-gradient-to-br from-cyan-400/10 via-slate-900 to-slate-900 p-7 sm:p-10">
        <div className="flex flex-wrap items-start justify-between gap-5">
          <div>
            <p className="eyebrow">ParkEasy Administration</p>
            <h1 className="mt-4 text-3xl font-bold text-white sm:text-4xl">
              Admin workspace
            </h1>
            <p className="mt-3 max-w-2xl text-sm leading-7 text-slate-400">
              Monitor platform activity and manage parking locations and spaces.
            </p>
          </div>
          <button
            type="button"
            onClick={refresh}
            disabled={refreshing || saving}
            className="inline-flex items-center gap-2 rounded-xl border border-white/10 px-4 py-3 text-sm text-slate-200 hover:border-cyan-400/40 disabled:opacity-50"
          >
            <RefreshCw size={17} className={refreshing ? "animate-spin" : ""} />
            Refresh data
          </button>
        </div>
      </div>

      {error && (
        <div className="mt-5 flex items-center justify-between gap-3 rounded-xl border border-red-400/20 bg-red-400/10 p-4 text-sm text-red-300">
          {error}
          <button type="button" onClick={() => setError("")} aria-label="Dismiss error">
            <X size={17} />
          </button>
        </div>
      )}
      {notice && (
        <div className="mt-5 flex items-center justify-between gap-3 rounded-xl border border-emerald-400/20 bg-emerald-400/10 p-4 text-sm text-emerald-300">
          <span className="flex items-center gap-2"><CheckCircle2 size={18} />{notice}</span>
          <button type="button" onClick={() => setNotice("")} aria-label="Dismiss message">
            <X size={17} />
          </button>
        </div>
      )}

      <nav className="mt-8 flex gap-2 overflow-x-auto border-b border-white/10">
        {tabs.map(([id, label, Icon]) => (
          <button
            key={id}
            type="button"
            onClick={() => setTab(id)}
            className={`inline-flex shrink-0 items-center gap-2 border-b-2 px-4 py-3 text-sm font-semibold ${
              tab === id ? "border-cyan-400 text-cyan-300" : "border-transparent text-slate-400 hover:text-white"
            }`}
          >
            <Icon size={17} />{label}
          </button>
        ))}
      </nav>

      {tab === "overview" && (
        <div className="mt-7">
          <p className="eyebrow">Live platform metrics</p>
          <h2 className="mt-2 text-2xl font-bold text-white">Platform overview</h2>
          <div className="mt-6 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <Stat icon={Users} label="Registered users" value={stats?.total_users} detail="Total accounts" />
            <Stat icon={Building2} label="Parking lots" value={stats?.total_parking_lots} detail="Registered locations" />
            <Stat icon={CircleParking} label="Parking slots" value={stats?.total_parking_slots} detail="Managed spaces" />
            <Stat icon={CalendarDays} label="Total bookings" value={stats?.total_bookings} detail="All booking records" />
          </div>
          <div className="mt-5 grid gap-4 lg:grid-cols-3">
            <article className="rounded-2xl border border-white/10 bg-white/[0.03] p-6 lg:col-span-2">
              <div className="flex items-center justify-between gap-3">
                <div>
                  <h3 className="font-semibold text-white">Current occupancy</h3>
                  <p className="mt-1 text-sm text-slate-400">Based on bookings active now.</p>
                </div>
                <span className="text-2xl font-bold text-cyan-300">{occupancy.toFixed(2)}%</span>
              </div>
              <div className="mt-6 h-3 overflow-hidden rounded-full bg-slate-800">
                <div className="h-full rounded-full bg-cyan-400" style={{ width: `${occupancy}%` }} />
              </div>
              <div className="mt-4 grid grid-cols-2 gap-4">
                <div><p className="text-2xl font-bold text-white">{stats?.occupied_slots ?? "—"}</p><p className="text-xs text-slate-400">Occupied slots</p></div>
                <div><p className="text-2xl font-bold text-white">{stats?.available_slots ?? "—"}</p><p className="text-xs text-slate-400">Available slots</p></div>
              </div>
            </article>
            <article className="rounded-2xl border border-white/10 bg-white/[0.03] p-6">
              <h3 className="font-semibold text-white">Booking summary</h3>
              <div className="mt-5 space-y-4">
                {[
                  ["Confirmed", stats?.confirmed_bookings, "text-emerald-300"],
                  ["Completed", stats?.completed_bookings, "text-slate-300"],
                  ["Cancelled", stats?.cancelled_bookings, "text-red-300"],
                  ["Waiting list", stats?.waiting_list_entries, "text-amber-300"],
                ].map(([label, value, color]) => (
                  <div key={label} className="flex justify-between">
                    <span className="text-sm text-slate-400">{label}</span>
                    <span className={`font-bold ${color}`}>{value ?? "—"}</span>
                  </div>
                ))}
              </div>
            </article>
          </div>
          <div className="mt-8 flex flex-wrap items-center justify-between gap-3">
            <div><h3 className="text-xl font-bold text-white">Parking locations</h3><p className="mt-1 text-sm text-slate-400">{lots.length} registered locations</p></div>
            <button type="button" onClick={() => { setLotForm({ ...lotDefaults }); setTab("lots"); }} className="inline-flex items-center gap-2 rounded-xl bg-cyan-400 px-4 py-3 text-sm font-bold text-slate-950 hover:bg-cyan-300"><Plus size={17} />Add parking lot</button>
          </div>
          <div className="mt-5 grid gap-4 md:grid-cols-2">
            {lots.slice(0, 4).map((lot) => (
              <article key={lot.id} className="rounded-2xl border border-white/10 bg-white/[0.03] p-5">
                <div className="flex items-center justify-between gap-3"><h4 className="font-semibold text-white">{lot.name}</h4><span className="text-sm font-semibold text-cyan-300">{money(lot.hourly_rate)}/hr</span></div>
                <p className="mt-3 flex gap-2 text-sm text-slate-400"><MapPin size={16} />{lot.address}</p>
              </article>
            ))}
            {lots.length === 0 && <p className="text-sm text-slate-400">No parking lots registered yet.</p>}
          </div>
        </div>
      )}

      {tab === "lots" && (
        <div className="mt-7">
          <div className="flex flex-wrap items-end justify-between gap-4">
            <div><p className="eyebrow">Location management</p><h2 className="mt-2 text-2xl font-bold text-white">Manage parking lots</h2><p className="mt-1 text-sm text-slate-400">Create, edit and manage registered locations.</p></div>
            <button type="button" onClick={() => setLotForm({ ...lotDefaults })} className="inline-flex items-center gap-2 rounded-xl bg-cyan-400 px-4 py-3 text-sm font-bold text-slate-950 hover:bg-cyan-300"><Plus size={17} />Add lot</button>
          </div>

          {lotForm && (
            <form onSubmit={saveLot} className="mt-6 rounded-2xl border border-cyan-400/20 bg-cyan-400/[0.04] p-5">
              <div className="flex justify-between"><h3 className="font-semibold text-white">{lotForm.id ? "Edit parking lot" : "Create parking lot"}</h3><button type="button" onClick={() => setLotForm(null)} aria-label="Close form"><X size={18} /></button></div>
              <div className="mt-4 grid gap-4 md:grid-cols-2">
                <label className="text-sm text-slate-300">Lot name<input className={inputClass} minLength={2} maxLength={150} required value={lotForm.name} onChange={(e) => setLotForm({ ...lotForm, name: e.target.value })} /></label>
                <label className="text-sm text-slate-300">Hourly rate (₹)<input className={inputClass} type="number" min="0" step="0.01" required value={lotForm.hourly_rate} onChange={(e) => setLotForm({ ...lotForm, hourly_rate: e.target.value })} /></label>
                <label className="text-sm text-slate-300 md:col-span-2">Full address<input className={inputClass} minLength={5} required value={lotForm.address} onChange={(e) => setLotForm({ ...lotForm, address: e.target.value })} /></label>
              </div>
              <div className="mt-5 flex gap-3">
                <button disabled={saving} className="inline-flex items-center gap-2 rounded-xl bg-cyan-400 px-5 py-3 text-sm font-bold text-slate-950 disabled:opacity-50"><Save size={16} />{saving ? "Saving..." : "Save lot"}</button>
                <button type="button" onClick={() => setLotForm(null)} className="rounded-xl border border-white/10 px-5 py-3 text-sm text-slate-300">Cancel</button>
              </div>
            </form>
          )}

          <div className="mt-6 grid gap-4">
            {lots.map((lot) => (
              <article key={lot.id} className="rounded-2xl border border-white/10 bg-white/[0.03] p-5">
                <div className="flex flex-wrap items-start justify-between gap-4">
                  <div className="flex gap-3"><span className="rounded-xl bg-cyan-400/10 p-3 text-cyan-400"><Building2 size={22} /></span><div><h3 className="font-semibold text-white">{lot.name}</h3><p className="mt-1 text-xs text-slate-500">Lot #{lot.id}</p><p className="mt-3 flex gap-2 text-sm text-slate-400"><MapPin size={16} />{lot.address}</p><p className="mt-2 text-sm font-semibold text-cyan-300">{money(lot.hourly_rate)} per hour</p></div></div>
                  <div className="flex gap-2">
                    <button type="button" disabled={saving} onClick={() => setLotForm({ id: lot.id, name: lot.name, address: lot.address, hourly_rate: String(lot.hourly_rate) })} className="inline-flex items-center gap-2 rounded-lg border border-white/10 px-3 py-2 text-sm text-slate-300 hover:text-cyan-300"><Pencil size={15} />Edit</button>
                    <button type="button" disabled={saving} onClick={() => deleteLot(lot)} className="inline-flex items-center gap-2 rounded-lg border border-red-400/20 px-3 py-2 text-sm text-red-300 hover:bg-red-400/10"><Trash2 size={15} />Delete</button>
                  </div>
                </div>
              </article>
            ))}
            {lots.length === 0 && <p className="rounded-2xl border border-dashed border-white/10 p-8 text-center text-sm text-slate-400">No parking lots yet. Add your first location.</p>}
          </div>
        </div>
      )}

      {tab === "slots" && (
        <div className="mt-7">
          <div className="flex flex-wrap items-end justify-between gap-4">
            <div><p className="eyebrow">Space management</p><h2 className="mt-2 text-2xl font-bold text-white">Manage parking slots</h2><p className="mt-1 text-sm text-slate-400">Manage the spaces within each parking lot.</p></div>
            <button type="button" disabled={!lotId} onClick={() => setSlotForm({ ...slotDefaults })} className="inline-flex items-center gap-2 rounded-xl bg-cyan-400 px-4 py-3 text-sm font-bold text-slate-950 hover:bg-cyan-300 disabled:opacity-50"><Plus size={17} />Add slot</button>
          </div>

          <label className="mt-6 block text-sm text-slate-300">Select parking lot
            <select className={inputClass} value={lotId} disabled={!lots.length} onChange={(e) => { setSlotsLoading(true); setSlots([]); setSlotForm(null); setLotId(e.target.value); }}>
              {lots.map((lot) => <option key={lot.id} value={lot.id}>{lot.name} (#{lot.id})</option>)}
            </select>
          </label>

          {currentLot && <p className="mt-3 text-sm text-slate-400">{currentLot.address}</p>}

          {slotForm && (
            <form onSubmit={saveSlot} className="mt-5 rounded-2xl border border-cyan-400/20 bg-cyan-400/[0.04] p-5">
              <div className="flex justify-between"><h3 className="font-semibold text-white">{slotForm.id ? "Edit slot" : "Add parking slot"}</h3><button type="button" onClick={() => setSlotForm(null)} aria-label="Close form"><X size={18} /></button></div>
              <div className="mt-4 grid gap-4 sm:grid-cols-2">
                <label className="text-sm text-slate-300">Slot number<input className={inputClass} maxLength={20} required value={slotForm.slot_number} onChange={(e) => setSlotForm({ ...slotForm, slot_number: e.target.value })} /></label>
                <label className="text-sm text-slate-300">Slot type<select className={inputClass} value={slotForm.slot_type} onChange={(e) => setSlotForm({ ...slotForm, slot_type: e.target.value })}><option value="standard">Standard</option><option value="compact">Compact</option><option value="accessible">Accessible</option><option value="electric">Electric</option></select></label>
              </div>
              <div className="mt-5 flex gap-3"><button disabled={saving} className="inline-flex items-center gap-2 rounded-xl bg-cyan-400 px-5 py-3 text-sm font-bold text-slate-950 disabled:opacity-50"><Save size={16} />{saving ? "Saving..." : "Save slot"}</button><button type="button" onClick={() => setSlotForm(null)} className="rounded-xl border border-white/10 px-5 py-3 text-sm text-slate-300">Cancel</button></div>
            </form>
          )}

          <div className="mt-7 flex items-center justify-between gap-3"><h3 className="font-semibold text-white">{currentLot?.name || "Slot inventory"}</h3><span className="text-sm text-slate-400">{slots.length} slots</span></div>
          {slotsLoading ? <p className="mt-5 rounded-2xl border border-white/10 p-8 text-center text-sm text-slate-400">Loading slots...</p> : (
            <div className="mt-5 grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
              {slots.map((slot) => (
                <article key={slot.id} className="rounded-2xl border border-white/10 bg-white/[0.03] p-5">
                  <div className="flex items-center justify-between"><div><h4 className="text-lg font-bold text-white">{slot.slot_number}</h4><p className="mt-1 text-xs capitalize text-slate-400">{slot.slot_type}</p><p className="mt-2 text-xs text-slate-600">Slot ID: {slot.id}</p></div><CarFront className="text-cyan-400" size={23} /></div>
                  <div className="mt-5 flex gap-2 border-t border-white/10 pt-4">
                    <button type="button" disabled={saving} onClick={() => setSlotForm({ id: slot.id, slot_number: slot.slot_number, slot_type: slot.slot_type })} className="inline-flex flex-1 items-center justify-center gap-2 rounded-lg border border-white/10 px-3 py-2 text-sm text-slate-300 hover:text-cyan-300"><Pencil size={14} />Edit</button>
                    <button type="button" disabled={saving} onClick={() => deleteSlot(slot)} className="inline-flex items-center justify-center gap-2 rounded-lg border border-red-400/20 px-3 py-2 text-sm text-red-300 hover:bg-red-400/10"><Trash2 size={14} />Delete</button>
                  </div>
                </article>
              ))}
              {!slots.length && <p className="rounded-2xl border border-dashed border-white/10 p-8 text-center text-sm text-slate-400">No slots in this parking lot yet.</p>}
            </div>
          )}
        </div>
      )}

      {tab === "analytics" && <AdminAnalytics lots={lots} />}

      {tab === "bookings" && <AdminBookings lots={lots} />}

      <div className="mt-10 flex items-center gap-3 rounded-2xl border border-white/10 bg-white/[0.03] p-5">
        <span className="rounded-xl bg-cyan-400/10 p-3 text-cyan-400"><Activity size={22} /></span>
        <div><p className="font-semibold text-white">ParkEasy control center</p><p className="mt-1 text-sm text-slate-400">Administrator operations preserve existing booking and waiting-list history.</p></div>
      </div>
    </section>
  );
}
