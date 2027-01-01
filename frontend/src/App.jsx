import { useState } from 'react'
import {
  ShieldCheck, ScanSearch, Activity, Link2, AlertTriangle,
  CheckCircle2, XCircle, LockKeyhole, MessageSquareText,
  Zap, ShieldAlert, RotateCcw
} from 'lucide-react'

const API_URL = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000'

const samples = [
  {
    name: 'Fake SBI KYC',
    text: 'Dear customer your SBI account will be blocked today. Update KYC: http://sbi-kyc-update.xyz/login'
  },
  {
    name: 'Fake UPI refund',
    text: 'Your UPI refund is pending. Scan this QR code and enter your UPI PIN to receive Rs 2500.'
  },
  {
    name: 'Normal message',
    text: 'Hi, I sent Rs 500 to my friend using UPI. Please check when you get time.'
  }
]

function App() {
  const [message, setMessage] = useState('')
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const analyzeMessage = async () => {
    if (!message.trim()) {
      setError('Please paste a message before analyzing.')
      setResult(null)
      return
    }

    setLoading(true)
    setError('')
    setResult(null)

    try {
      const response = await fetch(`${API_URL}/predict`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text: message.trim() })
      })

      if (!response.ok) {
        const detail = await response.json().catch(() => ({}))
        throw new Error(detail.detail || `API request failed (${response.status})`)
      }

      setResult(await response.json())
    } catch (err) {
      setError(
        err.message.includes('fetch')
          ? 'Cannot connect to ScamShield API. Make sure the FastAPI server is running.'
          : err.message
      )
    } finally {
      setLoading(false)
    }
  }

  const loadSample = (sample) => {
    setMessage(sample.text)
    setResult(null)
    setError('')
  }

  const reset = () => {
    setMessage('')
    setResult(null)
    setError('')
  }

  const verdict = result?.label
  const verdictStyle = verdict === 'SCAM'
    ? 'border-red-200 bg-red-50 text-red-700'
    : verdict === 'SUSPICIOUS'
      ? 'border-amber-200 bg-amber-50 text-amber-700'
      : 'border-emerald-200 bg-emerald-50 text-emerald-700'

  return (
    <div className="min-h-screen bg-[#f5f7fb] text-slate-800">
      <aside className="fixed inset-y-0 left-0 z-20 hidden w-64 flex-col bg-[#101c32] text-white lg:flex">
        <div className="flex items-center gap-3 border-b border-white/10 px-6 py-6">
          <div className="rounded-xl bg-teal-400/15 p-2.5 text-teal-300">
            <ShieldCheck size={25} />
          </div>
          <div>
            <div className="text-lg font-bold tracking-tight">ScamShield</div>
            <div className="text-xs text-slate-400">MESSAGE SECURITY</div>
          </div>
        </div>

        <div className="px-4 py-7">
          <p className="mb-3 px-3 text-[10px] font-bold tracking-[0.18em] text-slate-500">
            WORKSPACE
          </p>
          <div className="flex items-center gap-3 rounded-xl bg-teal-400/10 px-3 py-3 text-sm font-semibold text-teal-300">
            <ScanSearch size={18} />
            Message scanner
          </div>
          <div className="mt-2 flex items-center gap-3 rounded-xl px-3 py-3 text-sm text-slate-400">
            <Activity size={18} />
            Detection overview
          </div>
        </div>

        <div className="mt-auto border-t border-white/10 p-5">
          <div className="flex items-center gap-3 rounded-xl bg-white/5 p-3">
            <div className="rounded-lg bg-teal-400/15 p-2 text-teal-300">
              <LockKeyhole size={18} />
            </div>
            <div>
              <p className="text-xs font-semibold">Privacy first</p>
              <p className="mt-1 text-[11px] text-slate-400">Analyze messages securely</p>
            </div>
          </div>
          <p className="mt-5 text-center text-[10px] text-slate-500">
            SCAMSHIELD • INDIA
          </p>
        </div>
      </aside>

      <main className="lg:ml-64">
        <header className="flex h-[76px] items-center justify-between border-b border-slate-200 bg-white px-5 sm:px-9">
          <div className="flex items-center gap-3">
            <div className="rounded-lg bg-teal-50 p-2 text-teal-700 lg:hidden">
              <ShieldCheck size={22} />
            </div>
            <div>
              <p className="text-sm font-bold text-slate-800">Message scanner</p>
              <p className="text-xs text-slate-500">India-focused scam detection</p>
            </div>
          </div>
          <div className="flex items-center gap-2 rounded-full border border-emerald-200 bg-emerald-50 px-3 py-1.5 text-xs font-semibold text-emerald-700">
            <span className="h-2 w-2 rounded-full bg-emerald-500" />
            Scam protection workspace
          </div>
        </header>

        <div className="mx-auto max-w-6xl px-5 py-9 sm:px-9 lg:py-12">
          <div className="mb-9">
            <div className="mb-3 inline-flex items-center gap-2 rounded-full border border-teal-100 bg-teal-50 px-3 py-1.5 text-xs font-semibold text-teal-800">
              <Zap size={14} />
              AI-POWERED MESSAGE ANALYSIS
            </div>
            <h1 className="text-3xl font-bold tracking-tight text-slate-900 sm:text-4xl">
              Stay one step ahead of scams.
            </h1>
            <p className="mt-3 max-w-2xl text-sm leading-6 text-slate-500 sm:text-base">
              Check suspicious SMS, UPI requests and links before you take action.
              ScamShield combines machine learning with URL and scam-pattern analysis.
            </p>
          </div>

          <div className="grid gap-6 xl:grid-cols-[1.15fr_0.85fr]">
            <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:p-7">
              <div className="mb-5 flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <div className="rounded-xl bg-teal-50 p-2.5 text-teal-700">
                    <MessageSquareText size={21} />
                  </div>
                  <div>
                    <h2 className="font-bold text-slate-900">Analyze a message</h2>
                    <p className="mt-0.5 text-xs text-slate-500">Paste the complete SMS or message</p>
                  </div>
                </div>
                <button onClick={reset} className="flex items-center gap-1.5 text-xs font-medium text-slate-400 hover:text-slate-700">
                  <RotateCcw size={13} /> Clear
                </button>
              </div>

              <textarea
                value={message}
                onChange={(e) => {
                  setMessage(e.target.value)
                  setError('')
                  setResult(null)
                }}
                maxLength={1000}
                placeholder="Example: Your bank account will be blocked. Update your KYC immediately..."
                className="min-h-48 w-full resize-y rounded-xl border border-slate-200 bg-slate-50 p-4 text-sm leading-6 text-slate-800 outline-none transition placeholder:text-slate-400 focus:border-teal-500 focus:bg-white focus:ring-4 focus:ring-teal-500/10"
              />

              <div className="mt-2 flex justify-between text-xs text-slate-400">
                <span>Do not include real OTPs or passwords.</span>
                <span>{message.length}/1000</span>
              </div>

              {error && (
                <div className="mt-4 flex gap-2 rounded-xl border border-red-200 bg-red-50 p-3 text-sm text-red-700">
                  <AlertTriangle size={18} className="shrink-0" />
                  {error}
                </div>
              )}

              <button
                onClick={analyzeMessage}
                disabled={loading || !message.trim()}
                className="mt-6 flex w-full items-center justify-center gap-2 rounded-xl bg-[#102d45] px-5 py-3.5 text-sm font-semibold text-white shadow-sm transition hover:bg-teal-800 disabled:cursor-not-allowed disabled:opacity-50"
              >
                {loading ? (
                  <>
                    <span className="h-4 w-4 animate-spin rounded-full border-2 border-white/30 border-t-white" />
                    Analyzing message...
                  </>
                ) : (
                  <>
                    <ScanSearch size={18} />
                    Analyze message
                  </>
                )}
              </button>

              <div className="mt-7 border-t border-slate-100 pt-5">
                <p className="mb-3 text-xs font-bold uppercase tracking-wider text-slate-400">
                  Try a sample message
                </p>
                <div className="flex flex-wrap gap-2">
                  {samples.map((sample) => (
                    <button
                      key={sample.name}
                      onClick={() => loadSample(sample)}
                      className="rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs font-medium text-slate-600 transition hover:border-teal-300 hover:bg-teal-50 hover:text-teal-800"
                    >
                      {sample.name}
                    </button>
                  ))}
                </div>
              </div>
            </section>

            <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:p-7">
              <div className="mb-6 flex items-center gap-3">
                <div className="rounded-xl bg-indigo-50 p-2.5 text-indigo-600">
                  <Activity size={21} />
                </div>
                <div>
                  <h2 className="font-bold text-slate-900">Analysis results</h2>
                  <p className="mt-0.5 text-xs text-slate-500">Your detection report appears here</p>
                </div>
              </div>

              {!result && !loading && (
                <div className="flex min-h-[340px] flex-col items-center justify-center rounded-xl border border-dashed border-slate-200 bg-slate-50/70 px-6 text-center">
                  <div className="mb-4 rounded-2xl bg-white p-4 text-slate-300 shadow-sm">
                    <ShieldCheck size={38} />
                  </div>
                  <h3 className="font-semibold text-slate-700">Waiting for a message</h3>
                  <p className="mt-2 max-w-xs text-sm leading-6 text-slate-400">
                    Paste a message and select Analyze to see its risk assessment.
                  </p>
                </div>
              )}

              {loading && (
                <div className="flex min-h-[340px] flex-col items-center justify-center text-center">
                  <div className="mb-4 animate-pulse rounded-2xl bg-teal-50 p-5 text-teal-600">
                    <ScanSearch size={38} />
                  </div>
                  <p className="font-semibold text-slate-700">Scanning message...</p>
                  <p className="mt-2 text-sm text-slate-400">Checking message patterns and URLs</p>
                </div>
              )}

              {result && (
                <div className="space-y-5">
                  <div className={`rounded-xl border p-4 ${verdictStyle}`}>
                    <div className="flex items-center gap-3">
                      {verdict === 'SCAM'
                        ? <XCircle size={27} />
                        : verdict === 'SUSPICIOUS'
                          ? <AlertTriangle size={27} />
                          : <CheckCircle2 size={27} />}
                      <div>
                        <p className="text-xs font-bold uppercase tracking-wider opacity-70">Detection verdict</p>
                        <p className="mt-0.5 text-xl font-extrabold">{verdict}</p>
                      </div>
                    </div>
                    <p className="mt-3 text-xs leading-5 opacity-80">
                      {verdict === 'SCAM'
                        ? 'This message matches scam indicators. Do not click links or share sensitive information.'
                        : verdict === 'SUSPICIOUS'
                          ? 'This message has suspicious characteristics. Verify it independently before acting.'
                          : 'No strong scam indicators were detected. Still verify unexpected requests.'}
                    </p>
                  </div>

                  <div className="grid grid-cols-2 gap-3">
                    <div className="rounded-xl border border-slate-100 bg-slate-50 p-4">
                      <p className="text-xs text-slate-500">Risk level</p>
                      <p className="mt-1 text-lg font-bold text-slate-900">{result.risk_level}</p>
                    </div>
                    <div className="rounded-xl border border-slate-100 bg-slate-50 p-4">
                      <p className="text-xs text-slate-500">URL risk</p>
                      <p className="mt-1 text-lg font-bold text-slate-900">{result.url_risk}/100</p>
                    </div>
                  </div>

                  <div>
                    <div className="mb-2 flex justify-between text-xs">
                      <span className="font-semibold text-slate-600">ML model score</span>
                      <span className="font-bold text-slate-800">{(result.ml_probability * 100).toFixed(1)}%</span>
                    </div>
                    <div className="h-2 overflow-hidden rounded-full bg-slate-100">
                      <div
                        className="h-full rounded-full bg-teal-500 transition-all"
                        style={{ width: `${result.ml_probability * 100}%` }}
                      />
                    </div>
                    <p className="mt-2 text-[11px] leading-5 text-slate-400">
                      Model score, not a calibrated probability that the message is a scam.
                    </p>
                  </div>

                  <div>
                    <h3 className="mb-3 flex items-center gap-2 text-sm font-bold text-slate-800">
                      <ShieldAlert size={17} className="text-amber-500" />
                      Red flags ({result.red_flags.length})
                    </h3>
                    {result.red_flags.length ? (
                      <ul className="space-y-2">
                        {result.red_flags.map((flag, index) => (
                          <li key={`${index}-${flag}`} className="flex gap-2 rounded-lg bg-amber-50 px-3 py-2.5 text-xs leading-5 text-amber-900">
                            <AlertTriangle size={14} className="mt-0.5 shrink-0 text-amber-600" />
                            {flag}
                          </li>
                        ))}
                      </ul>
                    ) : (
                      <p className="rounded-lg bg-emerald-50 p-3 text-xs text-emerald-800">
                        No specific red flags were identified.
                      </p>
                    )}
                  </div>

                  {result.urls.length > 0 && (
                    <div>
                      <h3 className="mb-3 flex items-center gap-2 text-sm font-bold text-slate-800">
                        <Link2 size={17} className="text-indigo-500" />
                        Links detected ({result.urls.length})
                      </h3>
                      <div className="space-y-3">
                        {result.urls.map((url, index) => (
                          <div key={`${url.url}-${index}`} className="rounded-xl border border-slate-200 p-3">
                            <p className="break-all text-xs font-semibold text-slate-800">{url.host}</p>
                            <div className="mt-2 flex flex-wrap gap-2 text-[11px]">
                              <span className="rounded-md bg-slate-100 px-2 py-1 text-slate-600">URL risk: {url.risk}/100</span>
                              {url.brand && <span className="rounded-md bg-amber-50 px-2 py-1 text-amber-800">Possible lookalike: {url.brand}</span>}
                            </div>
                            {url.reasons.map((reason, i) => (
                              <p key={i} className="mt-2 text-xs text-slate-500">• {reason}</p>
                            ))}
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              )}
            </section>
          </div>

          <div className="mt-7 flex flex-col gap-3 rounded-2xl border border-slate-200 bg-white p-5 sm:flex-row sm:items-center sm:justify-between sm:px-7">
            <div className="flex items-start gap-3">
              <div className="rounded-xl bg-amber-50 p-2 text-amber-600">
                <LockKeyhole size={19} />
              </div>
              <div>
                <p className="text-sm font-bold text-slate-800">Your safety comes first</p>
                <p className="mt-1 text-xs leading-5 text-slate-500">
                  Never share OTPs, UPI PINs or card details. Report cybercrime at cybercrime.gov.in or call 1930.
                </p>
              </div>
            </div>
            <span className="text-xs text-slate-400">ML + URL intelligence + scam-pattern rules</span>
          </div>

          <footer className="py-7 text-center text-xs text-slate-400">
            ScamShield · India-focused message scam detection · Always verify independently
          </footer>
        </div>
      </main>
    </div>
  )
}

export default App
