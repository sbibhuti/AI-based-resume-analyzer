"use client";

import { useEffect, useRef, useState } from "react";
import { ArrowUpRight, Check, FileText, LoaderCircle, LockKeyhole, Sparkles, Target, Upload, X } from "lucide-react";
import { Analysis, Skill, User, currentUser, createJob, getAnalysis, getAnalysisJob, login, logout, queueAnalysis, register, uploadResume } from "@/lib/api";

const stages = ["Uploading resume", "Extracting content", "Understanding experience", "Matching skills", "Building recommendations"];

export default function Home() {
    const inputRef = useRef<HTMLInputElement>(null);
    const [file, setFile] = useState<File | null>(null);
    const [job, setJob] = useState("");
    const [title, setTitle] = useState("Senior Frontend Engineer");
    const [company, setCompany] = useState("Target company");
    const [analysis, setAnalysis] = useState<Analysis | null>(null);
    const [busy, setBusy] = useState(false);
    const [stage, setStage] = useState(0);
    const [error, setError] = useState("");
    const [user, setUser] = useState<User | null>(null);
    const [authOpen, setAuthOpen] = useState(false);
    const [authMode, setAuthMode] = useState<"login" | "register">("login");
    const [email, setEmail] = useState("");
    const [name, setName] = useState("");
    const [password, setPassword] = useState("");

    useEffect(() => {
        currentUser().then(setUser).catch(() => setUser(null));
        const analysisId = new URLSearchParams(window.location.search).get("analysis");
        if (analysisId) getAnalysis(analysisId).then(setAnalysis).catch(() => setError("That analysis could not be loaded."));
    }, []);

    async function authenticate() {
        try {
            const nextUser = authMode === "login" ? await login({ email, password }) : await register({ email, name, password });
            setUser(nextUser); setAuthOpen(false); setPassword(""); setError("");
        } catch (caught) { setError(caught instanceof Error ? caught.message : "Authentication failed."); }
    }
    async function signOut() { await logout(); setUser(null); }

    function chooseFile(next: File | undefined) {
        if (!next) return;
        if (!/[.]((pdf)|(docx))$/i.test(next.name)) return setError("Please choose a PDF or DOCX file.");
        if (next.size > 5_000_000) return setError("Your resume must be smaller than 5 MB.");
        setError(""); setFile(next);
    }
    async function analyze() {
        if (!file || job.trim().length < 40) return setError("Add a resume and a job description of at least 40 characters.");
        setBusy(true); setError(""); setAnalysis(null);
        try {
            setStage(0); const resume = await uploadResume(file);
            setStage(1); await new Promise((resolve) => setTimeout(resolve, 300));
            const createdJob = await createJob({ title, company, description: job });
            setStage(2); await new Promise((resolve) => setTimeout(resolve, 300));
            setStage(3); const queued = await queueAnalysis(resume.id, createdJob.id);
            for (let attempt = 0; attempt < 30; attempt += 1) {
                const status = await getAnalysisJob(queued.id);
                if (status.status === "completed" && status.analysis_id) {
                    setStage(4); setAnalysis(await getAnalysis(status.analysis_id)); break;
                }
                if (status.status === "failed") throw new Error(status.error ?? "Analysis failed.");
                await new Promise((resolve) => setTimeout(resolve, 300));
            }
        } catch (caught) { setError(caught instanceof Error ? caught.message : "Analysis failed. Try again."); }
        finally { setBusy(false); }
    }
    return (
        <main className="min-h-screen grain">
            <nav className="mx-auto flex max-w-7xl items-center justify-between px-6 py-6 lg:px-10">
                <div className="flex items-center gap-3"><div className="flex h-9 w-9 items-center justify-center rounded-xl bg-[var(--ink)] text-[var(--lime)]"><Sparkles size={18} /></div><span className="text-lg font-bold tracking-tight">careerforge</span></div>
                <div className="hide-mobile flex items-center gap-8 text-sm font-medium text-[var(--muted)]"><a href="#how">How it works</a>{user ? <button onClick={signOut} className="rounded-full border border-[var(--line)] px-4 py-2.5">{user.name} · Sign out</button> : <button onClick={() => setAuthOpen(true)} className="flex items-center gap-2 rounded-full bg-[var(--ink)] px-4 py-2.5 text-white">Sign in <ArrowUpRight size={15} /></button>}</div>
            </nav>
            {authOpen && <div className="fixed inset-0 z-10 flex items-start justify-center bg-[var(--ink)]/20 px-6 pt-24" onClick={() => setAuthOpen(false)}><div className="w-full max-w-sm rounded-2xl border border-[var(--line)] bg-white p-6 shadow-2xl" onClick={(event) => event.stopPropagation()}><div className="flex items-center justify-between"><h2 className="text-xl font-bold">{authMode === "login" ? "Welcome back" : "Create your account"}</h2><button onClick={() => setAuthOpen(false)}><X size={18} /></button></div>{authMode === "register" && <input value={name} onChange={(event) => setName(event.target.value)} placeholder="Full name" className="mt-5 w-full rounded-xl border border-[var(--line)] px-3 py-3 text-sm outline-none" />}<input value={email} onChange={(event) => setEmail(event.target.value)} placeholder="Email address" type="email" className="mt-3 w-full rounded-xl border border-[var(--line)] px-3 py-3 text-sm outline-none" /><input value={password} onChange={(event) => setPassword(event.target.value)} placeholder="Password (8+ characters)" type="password" className="mt-3 w-full rounded-xl border border-[var(--line)] px-3 py-3 text-sm outline-none" /><button onClick={authenticate} className="mt-4 w-full rounded-xl bg-[var(--ink)] py-3 text-sm font-bold text-white">{authMode === "login" ? "Sign in" : "Create account"}</button><button onClick={() => setAuthMode(authMode === "login" ? "register" : "login")} className="mt-4 w-full text-xs text-[var(--muted)]">{authMode === "login" ? "Need an account? Create one" : "Already have an account? Sign in"}</button></div></div>}
            <section className="mx-auto grid max-w-7xl gap-12 px-6 pb-16 pt-12 lg:grid-cols-[1.05fr_.95fr] lg:px-10 lg:pt-20">
                <div className="rise self-center"><div className="mb-6 inline-flex items-center gap-2 rounded-full border border-[var(--line)] bg-white/60 px-3 py-1.5 text-xs font-semibold uppercase tracking-[.14em] text-[var(--muted)]"><span className="h-2 w-2 rounded-full bg-[var(--coral)]" /> Career clarity, quantified</div><h1 className="max-w-xl text-5xl font-bold leading-[.98] tracking-[-.06em] sm:text-7xl">Know what stands between <span className="text-[var(--coral)]">you</span> and your next job.</h1><p className="mt-7 max-w-lg text-lg leading-8 text-[var(--muted)]">Turn a resume and a job description into an honest match score, a focused skill plan, and interview practice that feels like you.</p><p className="mt-8 text-sm text-[var(--muted)]">Built for candidates who want signal, not guesswork.</p></div>
                <div className="rise delay-1 rounded-[28px] border border-[var(--line)] bg-white p-5 shadow-[0_20px_60px_rgba(32,38,34,.08)] sm:p-7">
                    <div className="mb-7 flex items-start justify-between"><div><p className="text-xs font-bold uppercase tracking-[.15em] text-[var(--muted)]">Start an analysis</p><h2 className="mt-2 text-2xl font-bold tracking-tight">Your next move starts here.</h2></div><div className="rounded-xl bg-[#eef5df] p-3 text-[#66862e]"><Target size={20} /></div></div>
                    <div onDragOver={(event) => event.preventDefault()} onDrop={(event) => { event.preventDefault(); chooseFile(event.dataTransfer.files[0]); }} onClick={() => inputRef.current?.click()} className="cursor-pointer rounded-2xl border border-dashed border-[#b7c0b8] bg-[#fafbf8] p-7 text-center transition hover:border-[var(--ink)] hover:bg-[#f4f8ed]"><input ref={inputRef} type="file" accept=".pdf,.docx" hidden onChange={(event) => chooseFile(event.target.files?.[0])} />{file ? <div className="flex items-center justify-center gap-3 text-left"><div className="rounded-lg bg-[var(--blue)] p-2"><FileText size={18} /></div><div><p className="max-w-[220px] truncate text-sm font-semibold">{file.name}</p><p className="text-xs text-[var(--muted)]">Ready to analyze · {(file.size / 1024).toFixed(0)} KB</p></div><button onClick={(event) => { event.stopPropagation(); setFile(null); }} className="ml-auto text-[var(--muted)]"><X size={16} /></button></div> : <><div className="mx-auto mb-3 flex h-11 w-11 items-center justify-center rounded-full bg-[var(--ink)] text-white"><Upload size={19} /></div><p className="text-sm font-semibold">Drop your resume here</p><p className="mt-1 text-xs text-[var(--muted)]">PDF or DOCX · up to 5 MB</p></>}</div>
                    <div className="mt-5 grid gap-3 sm:grid-cols-2"><label className="text-xs font-bold uppercase tracking-[.1em] text-[var(--muted)]">Role<input value={title} onChange={(event) => setTitle(event.target.value)} className="mt-2 w-full rounded-xl border border-[var(--line)] px-3 py-3 text-sm font-normal normal-case tracking-normal outline-none focus:border-[var(--ink)]" /></label><label className="text-xs font-bold uppercase tracking-[.1em] text-[var(--muted)]">Company<input value={company} onChange={(event) => setCompany(event.target.value)} className="mt-2 w-full rounded-xl border border-[var(--line)] px-3 py-3 text-sm font-normal normal-case tracking-normal outline-none focus:border-[var(--ink)]" /></label></div>
                    <label className="mt-4 block text-xs font-bold uppercase tracking-[.1em] text-[var(--muted)]">Job description<textarea value={job} onChange={(event) => setJob(event.target.value)} placeholder="Paste the role requirements here..." rows={4} className="mt-2 w-full resize-none rounded-xl border border-[var(--line)] px-3 py-3 text-sm font-normal normal-case tracking-normal outline-none focus:border-[var(--ink)]" /></label>
                    {error && <p className="mt-3 text-sm font-medium text-[var(--coral)]">{error}</p>}
                    {busy && <div className="mt-5 space-y-2 rounded-xl bg-[#f5f7ef] p-4">{stages.map((item, index) => <div key={item} className={`flex items-center gap-3 text-xs ${index <= stage ? "font-semibold text-[var(--ink)]" : "text-[var(--muted)]"}`}>{index < stage ? <Check size={14} className="text-[#709f2c]" /> : index === stage ? <LoaderCircle size={14} className="animate-spin" /> : <span className="h-3.5 w-3.5 rounded-full border border-[var(--line)]" />}{item}</div>)}</div>}
                    <button onClick={analyze} disabled={busy} className="mt-5 flex w-full items-center justify-center gap-2 rounded-xl bg-[var(--ink)] py-3.5 text-sm font-bold text-white transition hover:bg-[#35403a] disabled:opacity-70">{busy ? "Analyzing your fit..." : "Analyze my fit"}<ArrowUpRight size={17} /></button><div className="mt-4 flex items-center justify-center gap-2 text-xs text-[var(--muted)]"><LockKeyhole size={13} /> Your documents stay private and secure</div>
                </div>
            </section>
            {analysis ? <Results analysis={analysis} /> : <HowItWorks />}
        </main>
    );
}

function Results({ analysis }: { analysis: Analysis }) {
    const groups: { label: string; items: Skill[]; tone: string }[] = [
        { label: "Strong matches", items: analysis.strong_matches, tone: "bg-[#eaf4d5] text-[#65852d]" },
        { label: "Partial matches", items: analysis.partial_matches, tone: "bg-[#fff0cf] text-[#9b6e19]" },
        { label: "Missing skills", items: analysis.missing_skills, tone: "bg-[#ffe2dc] text-[#b54f3d]" },
    ];
    const scores = [["Skills", analysis.skills_score], ["Experience", analysis.experience_score], ["Keywords", analysis.keyword_score], ["Education", analysis.education_score]];
    return (
        <section id="insight" className="mx-auto max-w-7xl px-6 pb-20 lg:px-10">
            <div className="mb-6">
                <p className="text-xs font-bold uppercase tracking-[.15em] text-[var(--muted)]">
                    Your analysis
                </p>
                <h2 className="mt-2 text-3xl font-bold tracking-tight">
                    A clearer path forward.
                </h2>
            </div>

            <div className="grid gap-4 lg:grid-cols-[1.1fr_.9fr]">
                {/* Overall Match & Sub-scores */}
                <div className="rounded-2xl bg-[var(--ink)] p-6 text-white sm:p-8">
                    <p className="text-sm text-[#b5c0b8]">Overall match</p>
                    <p className="mt-2 text-7xl font-bold tracking-[-.06em]">
                        {analysis.overall_score}
                        <span className="text-3xl text-[var(--lime)]">%</span>
                    </p>

                    <div className="mt-8 grid grid-cols-2 gap-4 sm:grid-cols-4">
                        {scores.map(([label, score]) => (
                            <div key={label as string}>
                                <div className="mb-2 flex justify-between text-xs text-[#b5c0b8]">
                                    <span>{label}</span>
                                    <span className="text-white">{score}</span>
                                </div>
                                <div className="h-1.5 rounded-full bg-white/10">
                                    <div
                                        className="meter h-full rounded-full"
                                        style={{ width: `${score}%` }}
                                    />
                                </div>
                            </div>
                        ))}
                    </div>

                    <p className="mt-7 border-t border-white/10 pt-5 text-xs leading-5 text-[#b5c0b8]">
                        Skills 45% · Experience 25% · Keywords 15% · Education 15%
                    </p>
                </div>

                {/* Groups List */}
                <div className="grid gap-4 sm:grid-cols-3 lg:grid-cols-1">
                    {groups.map((group) => (
                        <div key={group.label} className={`rounded-2xl p-5 ${group.tone}`}>
                            <div className="flex items-center justify-between text-sm font-bold">
                                <span>{group.label}</span>
                                <span className="text-2xl">{group.items.length}</span>
                            </div>
                            <div className="mt-3 flex flex-wrap gap-1.5">
                                {group.items.slice(0, 4).map((item) => (
                                    <span
                                        key={item.name}
                                        className="rounded-md bg-white/65 px-2 py-1 text-xs font-medium"
                                    >
                                        {item.name}
                                    </span>
                                ))}
                            </div>
                        </div>
                    ))}
                </div>
            </div>

            {/* Roadmap & Strengths */}
            <div className="mt-4 grid gap-4 lg:grid-cols-2">
                {/* Recommended Roadmap */}
                <div className="rounded-2xl border border-[var(--line)] bg-white p-6">
                    <h3 className="font-bold">Recommended roadmap</h3>
                    {analysis.roadmap.map((item) => (
                        <div
                            key={item.skill}
                            className="mt-5 flex items-center justify-between border-b border-[var(--line)] pb-4 last:border-0"
                        >
                            <div>
                                <p className="text-sm font-semibold">{item.skill}</p>
                                <p className="mt-1 text-xs text-[var(--muted)]">{item.reason}</p>
                            </div>
                            <span className="rounded-full bg-[#f2f5ed] px-2.5 py-1 text-xs font-bold text-[#66862e]">
                                {item.estimated_time}
                            </span>
                        </div>
                    ))}
                </div>

                {/* Strengths */}
                <div className="rounded-2xl border border-[var(--line)] bg-white p-6">
                    <h3 className="font-bold">What’s working</h3>
                    {analysis.strengths.map((strength) => (
                        <div
                            key={strength}
                            className="mt-5 flex gap-3 border-b border-[var(--line)] pb-4 text-sm last:border-0"
                        >
                            <span className="flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-[#eaf4d5] text-[#66862e]">
                                <Check size={13} />
                            </span>
                            {strength}
                        </div>
                    ))}
                </div>
            </div>
        </section>
    );
}

function HowItWorks() {
    return (
        <section id="how" className="border-t border-[var(--line)]">
            <div className="mx-auto grid max-w-7xl gap-8 px-6 py-16 sm:grid-cols-3 lg:px-10">
                <div>
                    <span className="text-4xl font-bold text-[var(--coral)]">01</span>
                    <h3 className="mt-4 font-bold">Bring your context</h3>
                    <p className="mt-2 text-sm leading-6 text-[var(--muted)]">
                        Your resume and the role you actually want. That&apos;s enough to begin.
                    </p>
                </div>

                <div>
                    <span className="text-4xl font-bold text-[#6c93c4]">02</span>
                    <h3 className="mt-4 font-bold">See the signal</h3>
                    <p className="mt-2 text-sm leading-6 text-[var(--muted)]">
                        Every score is broken down so you know what earned it.
                    </p>
                </div>

                <div>
                    <span className="text-4xl font-bold text-[#809d3d]">03</span>
                    <h3 className="mt-4 font-bold">Close the gaps</h3>
                    <p className="mt-2 text-sm leading-6 text-[var(--muted)]">
                        Turn missing skills into a prioritized plan you can act on.
                    </p>
                </div>
            </div>
        </section>
    );
}
