import { useRef, useState, type FormEvent, type ReactNode } from "react";
import { Link, Navigate, useLocation, useSearchParams } from "react-router-dom";
import { Wordmark } from "../../components/layout/AppLayout";
import { Button, ErrorNotice, Field, Notice, Select } from "../../components/common/ui";
import { useAuth } from "../../context/AuthContext";
import { api } from "../../services/api";

function AuthFrame({ title, intro, children }: { title: string; intro: string; children: ReactNode }) {
  return (
    <div className="grid min-h-dvh lg:grid-cols-[1fr_1.1fr]">
      <aside className="relative hidden overflow-hidden bg-leaf-deep p-10 text-white lg:flex lg:flex-col lg:justify-between">
        <Link to="/" aria-label="AgroMind home" className="self-start rounded-ctl [&_span]:text-white"><Wordmark /></Link>
        <div className="max-w-md">
          <p className="font-display text-4xl leading-tight font-extrabold" style={{ fontStretch: "85%" }}>
            Soil, rain and seed, read together.
          </p>
          <p className="mt-4 text-white/80">
            Planting windows from ten years of local rainfall, water needs from tomorrow's forecast, and one score
            that shows its reasons.
          </p>
        </div>
        {/* soil profile motif */}
        <div aria-hidden className="space-y-1.5">
          {[92, 78, 64, 85, 70].map((w, i) => (
            <div key={i} className="h-3 rounded-full" style={{ width: `${w}%`, background: ["#e2a817", "#8fb996", "#c9a66b", "#6f9bb3", "#a7c4a0"][i] }} />
          ))}
        </div>
      </aside>
      <main className="flex items-center justify-center px-4 py-10">
        <div className="w-full max-w-md">
          <Link to="/" aria-label="AgroMind home" className="mb-8 inline-block rounded-ctl lg:hidden"><Wordmark /></Link>
          <h1>{title}</h1>
          <p className="mt-2 mb-6 text-ink-soft">{intro}</p>
          {children}
        </div>
      </main>
    </div>
  );
}

export function LoginPage() {
  const { login, user } = useAuth();
  const loc = useLocation();
  const from = (loc.state as { from?: string } | null)?.from ?? "/";
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  // Once signed in (now or already), go where the user was heading.
  if (user) return <Navigate to={from} replace />;

  async function submit(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await login(email, password);
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <AuthFrame title="Sign in" intro="Welcome back. Sign in to see your farms and advice.">
      <form onSubmit={submit} className="space-y-4" noValidate>
        <ErrorNotice error={error} />
        <Field label="Email" type="email" autoComplete="email" required value={email} onChange={(e) => setEmail(e.target.value)} />
        <Field label="Password" type="password" autoComplete="current-password" required value={password} onChange={(e) => setPassword(e.target.value)} />
        <Button type="submit" busy={busy} className="w-full">Sign in</Button>
      </form>
      <div className="mt-6 flex flex-wrap justify-between gap-2">
        <Link to="/register" className="font-bold text-leaf-deep underline underline-offset-2">Create an account</Link>
        <Link to="/forgot-password" className="text-leaf-deep underline underline-offset-2">Forgot password?</Link>
      </div>
    </AuthFrame>
  );
}

export function RegisterPage() {
  const { register, user } = useAuth();
  const target = useRef("/");
  const [f, setF] = useState({ name: "", email: "", password: "", phone: "", user_type: "smallholder" });
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  if (user) return <Navigate to={target.current} replace />;
  const pwWeak = f.password.length > 0 && (f.password.length < 8 || /^[a-z]+$/i.test(f.password) || /^\d+$/.test(f.password));

  async function submit(e: FormEvent) {
    e.preventDefault();
    if (pwWeak) return;
    setBusy(true);
    setError(null);
    try {
      target.current = "/farms/new"; // new accounts continue to "Add a farm"
      await register({ ...f, phone: f.phone || undefined });
    } catch (err) {
      target.current = "/";
      setError((err as Error).message);
    } finally {
      setBusy(false);
    }
  }
  const set = (k: keyof typeof f) => (e: { target: { value: string } }) => setF({ ...f, [k]: e.target.value });
  return (
    <AuthFrame title="Create your account" intro="Free to use. Next, you'll add your first farm.">
      <form onSubmit={submit} className="space-y-4">
        <ErrorNotice error={error} />
        <Field label="Full name" autoComplete="name" required minLength={2} value={f.name} onChange={set("name")} />
        <Field label="Email" type="email" autoComplete="email" required value={f.email} onChange={set("email")} />
        <Field label="Password" type="password" autoComplete="new-password" required value={f.password} onChange={set("password")}
          hint="At least 8 characters, mixing letters with numbers or symbols."
          error={pwWeak ? "Use at least 8 characters with letters and numbers or symbols." : undefined} />
        <Field label="Phone" type="tel" autoComplete="tel" value={f.phone} onChange={set("phone")} hint="Optional" />
        <Select label="I am a" value={f.user_type} onChange={set("user_type")}>
          <option value="smallholder">Smallholder farmer</option>
          <option value="commercial">Commercial farmer</option>
          <option value="extension_officer">Extension officer</option>
          <option value="researcher">Researcher or student</option>
          <option value="other">Other</option>
        </Select>
        <p className="text-sm text-ink-soft">
          Your farm records are private to your account. Photos you upload are stored only to show your history and are
          not used to train models without your consent.
        </p>
        <Button type="submit" busy={busy} className="w-full">Create account</Button>
      </form>
      <p className="mt-6">Already registered? <Link to="/login" className="font-bold text-leaf-deep underline underline-offset-2">Sign in</Link></p>
    </AuthFrame>
  );
}

export function ForgotPasswordPage() {
  const [email, setEmail] = useState("");
  const [sent, setSent] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  async function submit(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const r = await api<{ message: string }>("/auth/password-reset/request", { method: "POST", json: { email } });
      setSent(r.message);
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <AuthFrame title="Reset your password" intro="Enter your email and we'll send a reset link.">
      {sent ? <Notice tone="success" title={sent} /> : (
        <form onSubmit={submit} className="space-y-4">
          <ErrorNotice error={error} />
          <Field label="Email" type="email" required value={email} onChange={(e) => setEmail(e.target.value)} />
          <Button type="submit" busy={busy} className="w-full">Send reset link</Button>
        </form>
      )}
      <p className="mt-6"><Link to="/login" className="font-bold text-leaf-deep underline underline-offset-2">Back to sign in</Link></p>
    </AuthFrame>
  );
}

export function ResetPasswordPage() {
  const [params] = useSearchParams();
  const [pw, setPw] = useState("");
  const [done, setDone] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const token = params.get("token") ?? "";
  async function submit(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const r = await api<{ message: string }>("/auth/password-reset/confirm", { method: "POST", json: { token, new_password: pw } });
      setDone(r.message);
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <AuthFrame title="Choose a new password" intro="Reset links expire after 30 minutes.">
      {!token && <Notice tone="danger" title="This link is missing its reset code. Request a new link." />}
      {done ? <Notice tone="success" title={done} /> : token && (
        <form onSubmit={submit} className="space-y-4">
          <ErrorNotice error={error} />
          <Field label="New password" type="password" autoComplete="new-password" required minLength={8} value={pw} onChange={(e) => setPw(e.target.value)} />
          <Button type="submit" busy={busy} className="w-full">Save new password</Button>
        </form>
      )}
      <p className="mt-6"><Link to="/login" className="font-bold text-leaf-deep underline underline-offset-2">Back to sign in</Link></p>
    </AuthFrame>
  );
}
