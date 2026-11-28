"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { ArrowLeft, Check, Map } from "lucide-react";
import { RoadmapItem, getRoadmap, updateRoadmap } from "@/lib/api";

export default function RoadmapPage() {
    const [items, setItems] = useState<RoadmapItem[]>([]);
    useEffect(() => { const id = new URLSearchParams(window.location.search).get("analysis"); if (id) getRoadmap(id).then(setItems).catch(() => setItems([])); }, []);
    async function update(item: RoadmapItem) { const next = item.status === "Not started" ? "In progress" : "Completed"; const previous = items; setItems(items.map((current) => current.id === item.id ? { ...current, status: next } : current)); try { await updateRoadmap(item.id, next); } catch { setItems(previous); } }
    return <main className="min-h-screen bg-[var(--background)] px-6 py-8"><div className="mx-auto max-w-4xl"><Link href="/" className="flex items-center gap-2 text-sm text-[var(--muted)]"><ArrowLeft size={16} /> Back to analyzer</Link><div className="mt-14 flex items-end justify-between"><div><p className="text-xs font-bold uppercase tracking-[.15em] text-[var(--muted)]">Your action plan</p><h1 className="mt-2 text-4xl font-bold tracking-tight">Learning roadmap</h1></div><Map className="text-[#809d3d]" size={30} /></div><div className="mt-8 space-y-3">{items.map((item) => <div key={item.id} className="flex items-center justify-between rounded-2xl border border-[var(--line)] bg-white p-5"><div><div className="flex items-center gap-2"><span className="font-bold">{item.skill}</span><span className="rounded-full bg-[#fff0cf] px-2 py-1 text-[10px] font-bold uppercase">{item.priority}</span></div><p className="mt-2 text-sm text-[var(--muted)]">{item.reason} · {item.estimated_time}</p></div><button onClick={() => update(item)} className="flex items-center gap-2 rounded-xl border border-[var(--line)] px-3 py-2 text-xs font-bold">{item.status === "Completed" && <Check size={14} className="text-[#709f2c]" />}{item.status}</button></div>)}</div></div></main>;
}
