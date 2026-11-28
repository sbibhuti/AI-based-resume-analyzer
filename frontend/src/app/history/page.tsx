"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { ArrowLeft, ArrowUpRight, History as HistoryIcon, Sparkles } from "lucide-react";
import { AnalysisHistoryItem, getHistory } from "@/lib/api";

export default function HistoryPage() {
    const [items, setItems] = useState<AnalysisHistoryItem[]>([]);
    useEffect(() => { getHistory().then(setItems).catch(() => setItems([])); }, []);
    return <main className="min-h-screen bg-[var(--background)] px-6 py-8"><div className="mx-auto max-w-4xl"><Link href="/" className="flex items-center gap-2 text-sm text-[var(--muted)]"><ArrowLeft size={16} /> Back to analyzer</Link><div className="mt-14 flex items-end justify-between"><div><p className="text-xs font-bold uppercase tracking-[.15em] text-[var(--muted)]">Your workspace</p><h1 className="mt-2 text-4xl font-bold tracking-tight">Analysis history</h1></div><HistoryIcon className="text-[var(--coral)]" size={30} /></div><div className="mt-8 space-y-3">{items.length ? items.map((item) => <Link href={`/?analysis=${item.id}`} key={item.id} className="flex items-center justify-between rounded-2xl border border-[var(--line)] bg-white p-5 transition hover:border-[var(--ink)]"><div><p className="font-bold">{item.job_title}</p><p className="mt-1 text-sm text-[var(--muted)]">{item.company} · {item.resume_file_name}</p><p className="mt-3 text-xs text-[var(--muted)]">{new Date(item.created_at).toLocaleDateString()}</p></div><div className="flex items-center gap-4"><span className="text-3xl font-bold">{item.overall_score}<small className="text-base text-[var(--coral)]">%</small></span><ArrowUpRight size={17} /></div></Link>) : <div className="rounded-2xl border border-dashed border-[var(--line)] p-12 text-center text-sm text-[var(--muted)]"><Sparkles className="mx-auto mb-3 text-[var(--coral)]" />No analyses yet. Start with a resume and target role.</div>}</div></div></main>;
}
